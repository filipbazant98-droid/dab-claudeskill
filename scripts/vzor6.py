"""Živý hlas postavy: Gemini zahraje 6 až 10 vět v jednom kuse a ostatní modely pak mluví podle nich. vzor6.py [postava | postava-g-nálada | postava-g (celá banka nálad po sadách) | postava-g-<sada> (hlasite, bolest, chlad, vlidne, tiche) | postava-g-nálada+nálada (klid a pak nálady v jedné nahrávce, rozstříhá se) ...]. Základ je v serial.json ve "vzory6", nálady mají stejný hlas i stejné věty, mění se jen hra. Výsledek ukazky-hlasu/<jméno>-g6.wav, po schválení uloz-hlas <jméno> g6. Jeden dotaz na nahrávku, syrová zůstává v gemini/vzor6/."""
import difflib, json, os, shutil, subprocess, sys, unicodedata
import numpy as np
from gmluv import zahraj
from vzory_emoci import CESKY
from nalady import NALADY, SADY, SITUACE, TEXTY
M = ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-2.5-flash-preview-tts"); J = "Nálada po celou dobu jediná: "
HRA = CESKY+"Mluví k živému člověku, nečte. Tempo se mění podle toho, co cítí, někde zaváhá nebo se zadrhne, mezi myšlenkami se slyšitelně nadechne. Věty na sebe navazují a pauzy mezi nimi jsou přirozené, každá jinak dlouhá. "
def zadani(k, S):
    """Zadání nahrávky; <postava>-g-<nálada> převezme hlas i rychlost základu a věty nálady z nalady.py, vlastní zápis ve "vzory6" má přednost. Další nálady přidá serial.json v "nalady_hry"."""
    V = S.get("vzory6", {})
    R = " "+S["rezie"][k] if k in S.get("rezie", {}) else ""  # přesný pokyn podle originálu, viz rezie.py
    if k in V: return {**({"text": TEXTY[k.rsplit("-g-", 1)[1]]} if "-g-" in k and k.rsplit("-g-", 1)[1] in TEXTY else {}), **V[k], "styl": V[k]["styl"]+R}
    p, n = k.rsplit("-g-", 1); v = V[p]; assert J in v["styl"], f"{p}: styl má končit „{J}…“"
    return {**v, "text": TEXTY.get(n, v["text"]), "styl": v["styl"].split(J)[0]+"Hlas, věk i barva zůstávají přesně stejné jako v klidu, mění se jen hra. "+J+{**NALADY, **S.get("nalady_hry", {})}[n]+(" "+SITUACE[n] if n in SITUACE else "")+R}
def modely(v): return [v["model"]] if "model" in v else M  # týž hlas zní u každého modelu jinak, schválený se proto dá připnout
assert modely({}) == M and modely({"model": "x"}) == ["x"]
def rozepis(a):
    """postava-g je celá banka nálad, postava-g-<sada> jedna sada; každá sada je jedna společná nahrávka, tedy jeden dotaz."""
    a = [x for k in a for x in ([f"{k}-{s}" for s in SADY] if k.endswith("-g") else [k])]; return [f"{k.rsplit('-g-', 1)[0]}-g-"+"+".join(SADY[k.rsplit("-g-", 1)[1]]) if "-g-" in k and k.rsplit("-g-", 1)[1] in SADY else k for k in a]
def rychlost(v):
    """Rychlejší přehrání omladí hlas a zvýší ho bez kovového zvuku; víc než o pětinu už zní nepřirozeně."""
    r = float(v.get("rychlost", 1)); assert .85 <= r <= 1.2, f"rychlost {r} je mimo 0.85-1.2"; return r
assert rychlost({}) == 1 and rychlost({"rychlost": 1.06}) == 1.06
_S = {"vzory6": {"A": {"hlas": "X", "styl": "Kluk. "+J+"klid.", "text": "Ahoj."}}}; _z = zadani("A-g-vztek", _S); assert zadani("A-g-vztek", {**_S, "rezie": {"A-g-vztek": "Tiše."}})["styl"] == _z["styl"]+" Tiše."
assert _z["hlas"] == "X" and _z["text"] == TEXTY["vztek"] and "vztek" in _z["styl"] and "klid." not in _z["styl"] and len(rozepis(["A", "A-g"])) == 1+len(SADY) and rozepis(["A-g-tiche"]) == ["A-g-"+"+".join(SADY["tiche"])]
def spolu(k):
    """Části společné nahrávky: klid drží hlas, nálady jdou hned za ním."""
    p, n = k.rsplit("-g-", 1); return [p]+[f"{p}-g-{x}" for x in n.split("+")]
assert spolu("A-g-vztek+strach") == ["A", "A-g-vztek", "A-g-strach"]
def rezy(y, sr, delky):
    """Hrubé hranice částí ve vzorcích: nejdelší ticho poblíž místa, kde má podle délky textu část končit. Po těchhle kusech se přepisuje, protože v celku přepis stejné věty za sebou přeskakuje; přesné místo pak najde predely()."""
    n = int(.02*sr); e = np.array([np.sqrt((y[k:k+n]**2).mean()) for k in range(0, len(y)-n+1, n)]); T = np.flatnonzero(np.diff(np.r_[0, e < e.max()*10**(-35/20), 0])).reshape(-1, 2); R = [0]
    for i in range(1, len(delky)):
        cil = sum(delky[:i])/sum(delky)*len(e); okno = .4*min(delky[i-1:i+1])/sum(delky)*len(e)
        G = [(b-a, (a+b)//2) for a, b in T if abs((a+b)/2-cil) < okno and (a+b)//2*n > R[-1]]; R.append(int(max(G)[1])*n if G else R[-1])
    return R+[len(y)]
def pismena(t): return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if c.isascii() and c.isalpha())
def podoba(a, b): return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
def predely(slova, texty):
    """Pořadí prvního slova každé další části: poblíž očekávaného místa hledá, kde před řezem zní konec jednoho textu a za ním začátek dalšího."""
    W = [pismena(x) for x in slova]; T = [pismena(t) for t in texty]; n = [0]; R = []
    for x in W: n.append(n[-1]+len(x))
    for i in range(1, len(T)):
        cil = sum(map(len, T[:i]))/sum(map(len, T))*n[-1]
        R.append(max(range(1, len(W)), key=lambda j: podoba("".join(W[:j])[-15:], T[i-1][-15:])+podoba("".join(W[j:])[:15], T[i][:15])-abs(n[j]-cil)/min(len(T[i-1]), len(T[i]))))
    return R
_v = "Paní velitelko? Už jdou zase blíž. Musíme je tu zdržet. Podívejte se nahoru, ona opravdu letí."; assert predely((_v+" "+_v.replace("jdou", "dou")+" "+_v).split(), [_v]*3) == [16, 32]
def cela(text, prepis):
    """Je v části celý její text a nic ze sousední? Hlídá hlavně začátek a konec, tam by se chybný střih ukázal."""
    a, b = pismena(text), pismena(prepis); s = podoba
    return s(a, b) >= .8 and s(a[:10], b[:10]) >= .6 and s(a[-10:], b[-10:]) >= .6
_y = np.sin(np.arange(9000)*.3); _y[1000:1100] = _y[2900:3200] = _y[6100:6400] = 0; assert [round(x, -2) for x in rezy(_y, 1000, [5, 5, 5])] in ([0, 3000, 6200, 9000], [0, 3000, 6300, 9000])
assert cela("Boj skončil. Vzdejte se.", " boj skončil, zdejte se") and not cela("Tohle je naše nebe, náš domov. Boj skončil. Vzdejte se.", "Tohle je naše nebe, náš domov. Boj skončil.")
def nahraj_spolu(k, S, K):
    """Jeden dotaz na všechny nálady, hlas se mezi nimi nemá kde změnit. Uloží je do gemini/vzor6/ jako samostatné vzory i s textem; klid uloží jen postavě, která ještě žádný nemá, schválený hlas nepřepíše."""
    import librosa, soundfile as sf; from faster_whisper import WhisperModel; from herec import strih
    P = spolu(k); z = f"gemini/vzor6/{k}.wav"; Z = [zadani(x, S) for x in P]; Z[0]["text"] = TEXTY["klid"]; v = Z[0]; prvni = K.get(P[0])
    U = HRA+"Jeden herec v jedné nahrávce, od začátku do konce úplně stejný hlas, věk i barva, mění se jen hra. Dvě vteřiny ticha jsou jen mezi částmi, uvnitř části ne. "
    for m in () if os.path.exists(z) else sorted((m for m in modely(v) if "model" in v or "lite" not in m), key=lambda x: x != prvni):  # lite v dlouhé nahrávce hru zplošťuje, křik ani šepot nezahraje
        try: zahraj(v["hlas"], U, [(x["styl"], x["text"]) for x in Z], z, m); K[k] = m; break
        except SystemExit as e: print(k, m, str(e)[-260:].replace("\n", " "), flush=True)
    if not os.path.exists(z): return []
    y = librosa.load(z, sr=24000)[0]; w = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", compute_type="int8", cpu_threads=4); ok = []; R = rezy(y, 24000, [len(q["text"]) for q in Z]); sl = []
    for a, b in zip(R, R[1:]): sl += [(o.word, a/24000+o.start, a/24000+o.end) for s in w.transcribe(librosa.resample(y[a:b], orig_sr=24000, target_sr=16000), language="cs", temperature=0, word_timestamps=True, condition_on_previous_text=False)[0] for o in s.words]
    H = [0]+[strih(y, 24000, [("a", *sl[j-1][1:]), ("b", *sl[j][1:])], ["a", "b"])[0][1] for j in predely([o[0] for o in sl], [q["text"] for q in Z])]+[len(y)]
    for x, q, a, b in zip(P, Z, H, H[1:]):
        t = "".join(o for o, c, d in sl if a <= (c+d)/2*24000 < b); c = cela(q["text"], t)
        print(f"{x}: {(b-a)/24000:.1f} s{'' if c else ' NEJISTÝ STŘIH, neuloženo, přepis: '+t}", flush=True)
        if c and (x != P[0] or not os.path.exists(f"gemini/vzor6/{x}.wav")): json.dump([q["text"]], open(f"gemini/vzor6/{x}.json", "w"), ensure_ascii=False); sf.write(f"gemini/vzor6/{x}.wav", librosa.effects.trim(y[a:b], top_db=45)[0], 24000); K[x] = K.get(k, ""); ok.append(x)
    return ok
if __name__ == "__main__":
    S = json.load(open("serial.json")); os.makedirs("gemini/vzor6", exist_ok=True); os.makedirs("ukazky-hlasu", exist_ok=True); chybi = []; p = "gemini/vzor6/modely.json"; K = json.load(open(p)) if os.path.exists(p) else {}
    A = rozepis(sys.argv[1:] or list(S.get("vzory6", {})))
    for k in [k for k in A if "+" in k]: hotove = nahraj_spolu(k, S, K); chybi += [x for x in spolu(k)[1:] if x not in hotove]; A += hotove; json.dump(K, open(p, "w"), ensure_ascii=False, indent=1)
    for k in [k for k in A if "+" not in k]:
        v = zadani(k, S); r = rychlost(v); z = f"gemini/vzor6/{k}.wav"; prvni = K.get(k.rsplit("-g-", 1)[0])  # stejný hlas zní u každého modelu trochu jinak, nálady proto nejdřív zkusí model základu
        for m in () if os.path.exists(z) else sorted(modely(v), key=lambda x: x != prvni):
            try: zahraj(v["hlas"], HRA+"Pořád stejný hlas. "+v["styl"], v["text"], z, m); json.dump([v["text"]], open(z[:-3]+"json", "w"), ensure_ascii=False); K[k] = m; json.dump(K, open(p, "w"), ensure_ascii=False, indent=1); break
            except SystemExit as e: print(k, m, str(e)[-260:].replace("\n", " "), flush=True)
        if not os.path.exists(z): chybi.append(k); continue
        if os.path.exists(z[:-3]+"json"): shutil.copy(z[:-3]+"json", f"ukazky-hlasu/{k}-g6.json")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", z, "-af", f"aresample=24000,asetrate={round(24000*r)},aresample=24000", f"ukazky-hlasu/{k}-g6.wav"], check=True); print("k poslechu:", f"ukazky-hlasu/{k}-g6.wav", K.get(k, ""), flush=True)
    if chybi: raise SystemExit("bez nahrávky: "+", ".join(chybi))
