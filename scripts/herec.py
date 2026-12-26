"""Celou roli zahraje Gemini a nahrávka se rozstříhá na věty: herec.py <id> [postava | postava-g-nálada | postava_1 (jen první skupina) ...]. Věty ze scénáře spojí po nejvýš deseti od jedné postavy v jedné náladě, jedna skupina = jeden dotaz. Hraje podle zadání z "vzory6" (vzor6.py), nahrávky zůstávají ve work/<id>/hra/, věty jdou do work/<id>/omni/. Nejisté věty nepřepíše, jen vypíše. Hotové nahrávky přeskočí, takže jde pustit znovu po obnovení limitu."""
import difflib, json, os, sys, unicodedata, re, librosa, numpy as np, soundfile as sf
from vzor6 import zadani, rychlost, modely
def skupiny(R, vet=10, sekund=35):
    """{(jméno, pořadí): [čísla vět]} po sobě jdoucí věty téže postavy a nálady."""
    G = {}
    for i, l in enumerate(R):
        k = l["kdo"]+("-"+l["nalada"] if "nalada" in l else ""); L = G.setdefault(k, [[]])
        if len(L[-1]) == vet or sum(R[j]["do"]-R[j]["od"] for j in L[-1])+l["do"]-l["od"] > sekund: L.append([])
        L[-1].append(i)
    return {(k, n): v for k, L in G.items() for n, v in enumerate((x for x in L if x), 1)}
def hole(t): return re.sub("[^a-z ]", "", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()).split()
def strih(y, sr, slova, vety):
    """[(od, do, shoda)] ve vzorcích. slova = [(slovo, od, do)] z přepisu; řeže se v nejdelším tichu mezi posledním slovem věty a prvním slovem další."""
    P = [(w, i) for i, v in enumerate(vety) for w in hole(v)]; S = [(h, a, b) for w, a, b in slova for h in hole(w)]
    m = [None]*len(P)
    for t, a, b, c, d in difflib.SequenceMatcher(None, [p[0] for p in P], [s[0] for s in S], autojunk=False).get_opcodes():
        if t == "equal" or (t == "replace" and b-a == d-c): m[a:b] = range(c, d)
    I = [[m[j] for j, p in enumerate(P) if p[1] == i] for i in range(len(vety))]
    def rozumet(v, q):
        x = [j for j in q if j is not None]; return difflib.SequenceMatcher(None, "".join(hole(v)), "".join(s[0] for s in S[min(x):max(x)+1]), autojunk=False).ratio() if x else 0  # po písmenech, přepis občas slova spojí
    sh = [rozumet(v, q) for v, q in zip(vety, I)]
    n = int(.02*sr); e = np.array([np.sqrt((y[k:k+n]**2).mean()) for k in range(0, len(y)-n+1, n)]); ticho = e < e.max()*10**(-35/20); R = [0]
    for i in range(len(vety)-1):
        a = [x for x in I[i] if x is not None]; b = [x for x in I[i+1] if x is not None]
        if not a or not b: sh[i] = sh[i+1] = 0; R.append(R[-1]); continue
        k0, k1 = int((S[a[-1]][1]+S[a[-1]][2])/2*sr/n), int((S[b[0]][1]+S[b[0]][2])/2*sr/n); best = (0, k0); z = None
        for k in range(k0, min(k1, len(ticho)-1)+1):
            if ticho[k] and z is None: z = k
            if z is not None and (not ticho[k] or k == min(k1, len(ticho)-1)): best = max(best, (k-z, (k+z)//2)); z = None
        if best[0] < 4: sh[i] = sh[i+1] = 0  # bez aspoň 80 ms ticha by řez vzal kus sousední věty
        R.append(best[1]*n)
    return [(a, b, float(s)) for a, b, s in zip(R, R[1:]+[len(y)], sh)]
_v = lambda k, a, b, **x: {"kdo": k, "od": a, "do": b, **x}
assert skupiny([_v("A", 0, 2), _v("B", 2, 3), _v("A", 3, 4, nalada="g-vztek"), _v("A", 4, 38)]) == {("A", 1): [0], ("A", 2): [3], ("B", 1): [1], ("A-g-vztek", 1): [2]}
_t = np.sin(np.arange(3000)*.3); _t[1300:1700] = 0; _s = strih(_t, 1000, [("Ahoj", .1, 1.2), ("Jak", 1.75, 2.), ("je?", 2.1, 2.9)], ["Ahoj.", "Jak je?"]); assert 1300 < _s[0][1] < 1700 and _s[0][2] == _s[1][2] == 1
if __name__ == "__main__":
    from namluv_klid import vyslov; from vzory_emoci import C; from gmluv import zahraj; from faster_whisper import WhisperModel
    S = json.load(open("serial.json")); w = f"work/{sys.argv[1]}/"; os.makedirs(w+"hra", exist_ok=True); os.makedirs(w+"omni", exist_ok=True); R = json.load(open(w+"repliky.json"))["repliky"]; W = None; chybi = []; slabe = []
    for (k, n), I in skupiny(R).items():
        if sys.argv[2:] and not {k, f"{k}_{n}"} & set(sys.argv[2:]): continue
        f = f"{w}hra/{k}_{n}.wav"; T = [vyslov(R[i]["text"]) for i in I]; popis = f[:-3]+"json"; v = zadani(k, S)
        if os.path.exists(f) and json.load(open(popis)) != T: print(f"{k} {n}: text se od nahrávky změnil, smaž {f} a pusť znovu"); chybi.append(f"{k} {n}"); continue
        for m in () if os.path.exists(f) else modely(v):
            try: zahraj(v["hlas"], C+"Hraje, nečte. Jsou to samostatné repliky ze scény, mezi nimi vždycky vteřina úplného ticha, pořád stejný hlas. "+v["styl"], "\n\n".join(T), f, m); json.dump(T, open(popis, "w"), ensure_ascii=False); break
            except SystemExit as e: print(k, n, m, str(e)[-160:].replace("\n", " "), flush=True)
        if not os.path.exists(f): chybi.append(f"{k} {n}"); continue
        W = W or WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", compute_type="int8", cpu_threads=4)
        y = librosa.load(f, sr=24000)[0]; sl = [(x.word, x.start, x.end) for s in W.transcribe(librosa.resample(y, orig_sr=24000, target_sr=16000), language="cs", temperature=0, word_timestamps=True, condition_on_previous_text=False)[0] for x in s.words]; r = rychlost(v)
        for i, (a, b, c) in zip(I, strih(y, 24000, sl, T)):
            u = librosa.effects.trim(y[a:b], top_db=45)[0] if b > a else y[:0]; u = librosa.resample(u, orig_sr=24000*r, target_sr=24000) if r != 1 and len(u) else u; d = len(u)/24000; okno = R[i]["max"]-R[i]["od"]; ok = c >= .7
            if ok: sf.write(f"{w}omni/{i:02}.wav", u, 24000)
            pozn = [] if ok else ["NEJISTÝ STŘIH, neuloženo"]; pozn += ["moc dlouhá"] if d > okno*1.07 else []; slabe += [i] if pozn else []
            print(i, k, f"{d:.1f}/{okno:.1f}s rozumět {c:.2f}", R[i]["text"], *pozn, flush=True)
    if slabe: print("k opravě:", ",".join(map(str, slabe)))
    if chybi: raise SystemExit("chybí nahrávka: "+", ".join(chybi))
