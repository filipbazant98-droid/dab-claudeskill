"""Krátké repliky jedné postavy řekne najednou a rozstřihne: spolu.py <id> [63,64 ...] [pokusu=8] [seed=1]. Bez čísel si skupiny najde sám mezi nenamluvenými.
Osamocená krátká věta zní čteně a hlas mezi sousedními větami skáče; dohromady drží jeden dech."""
import json, os, sys, numpy as np
def skupiny(R, hotove, mezera=1., delka=4., nejvic=3):
    """Po sobě jdoucí nenamluvené věty stejné postavy a nálady, krátké a s malou mezerou."""
    G = []
    for i, l in enumerate(R):
        p = G[-1][-1] if G else None
        if i in hotove or l["do"]-l["od"] > delka: continue
        if p == i-1 and len(G[-1]) < nejvic and all(R[p].get(k) == l.get(k) for k in ("kdo", "nalada", "efekt")) and l["od"]-R[p]["do"] <= mezera: G[-1].append(i)
        else: G.append([i])
    return [g for g in G if len(g) > 1]
def cas(R, i, posledni):
    """Kolik času věta má: u těsné mezery smí doznít až k další větě téhož mluvčího, delší pauzu originálu nechá být."""
    return R[i]["do"]-R[i]["od"] if posledni or R[i+1]["od"]-R[i]["do"] > .6 else R[i+1]["od"]-.03-R[i]["od"]
def rozrez(y, W, pocty, sr=24000):
    """Řízne v nejtišším místě mezi slovy. W: (začátek, konec) slyšených slov, pocty: kolik slov má která věta. None, když slova nesedí nebo tam ticho není."""
    if len(W) != sum(pocty): return None
    e = np.convolve(y**2, np.ones(480)/480, "same"); K = [0]
    for n in np.cumsum(pocty)[:-1]:
        a, b = (int(sum(W[j])/2*sr) for j in (n-1, n)); c = a+int(np.argmin(e[a:b])) if b > a else 0
        if not c or e[c] > e.max()*1e-3: return None
        K.append(c)
    V = [y[a:b].copy() for a, b in zip(K, K[1:]+[len(y)])]
    for v in V: v[:192] *= np.linspace(0, 1, 192); v[-192:] *= np.linspace(1, 0, 192)
    return V
if __name__ == "__main__" and len(sys.argv) < 2:
    l = lambda od, do, kdo="A": {"kdo": kdo, "od": od, "do": do}; R = [l(0, 1), l(1.2, 2), l(2.1, 3), l(3.1, 4), l(4.1, 5, "B"), l(7, 8, "B"), l(8.1, 13, "B")]
    assert skupiny(R, set()) == [[0, 1, 2]] and skupiny(R, {1}) == [[2, 3]] and skupiny(R, {0}) == [[1, 2, 3]]
    assert abs(cas(R, 0, False)-1.17) < 1e-9 and abs(cas(R, 4, False)-.9) < 1e-9 and cas(R, 1, True) == .8
    s = np.sin(np.arange(24000)/20); y = np.r_[s, np.zeros(4800), s]; V = rozrez(y, [(0, 1), (1.2, 2.2)], [1, 1])
    assert 24000 <= len(V[0]) <= 28800 and sum(map(len, V)) == len(y) and rozrez(y, [(0, 1)], [1, 1]) is None and rozrez(np.r_[s, s], [(0, 1), (1, 2)], [1, 1]) is None
elif __name__ == "__main__":
    import librosa, soundfile as sf, torch, namluv_klid as N
    w = f"work/{sys.argv[1]}"; D = json.load(open(w+"/repliky.json")); R = D["repliky"]; a = dict(x.split("=") for x in sys.argv[2:] if "=" in x); cesta = lambda i: f"{w}/omni/{i:02}.wav"
    G = [[int(i) for i in x.split(",")] for x in sys.argv[2:] if "=" not in x] or skupiny(R, {i for i in range(len(R)) if os.path.exists(cesta(i))})
    H = "hlasy-postav/"; J = json.load(open(H+"postavy.json")); hlasy = {}; m = None; os.makedirs(w+"/omni", exist_ok=True); torch.set_num_threads(4)
    for g in G:
        k = R[g[0]]["kdo"]+("-"+R[g[0]]["nalada"] if "nalada" in R[g[0]] else ""); text = [N.vyslov(R[i]["text"]) for i in g]
        if any((R[i]["kdo"], R[i].get("nalada")) != (R[g[0]]["kdo"], R[g[0]].get("nalada")) for i in g) or g != list(range(g[0], g[0]+len(g))): sys.exit(f"{g}: spolu jdou jen sousední věty stejné postavy a nálady")
        if k not in J: print(g, "čeká na vzor", k); continue
        m = m or N.nacti()
        if k not in hlasy: hlasy[k] = m.create_voice_clone_prompt(ref_audio=H+k+".wav", ref_text=J[k]["text_nahravky"]), N._f0(librosa.load(H+k+".wav", sr=24000)[0], 24000)[2]
        pr, stred = hlasy[k]; C = [cas(R, i, i == g[-1]) for i in g]; best = None
        for p in range(int(a.get("pokusu", 8))):
            torch.manual_seed(int(a.get("seed", 1))+p); y = N.mluv(m, " ".join(text), pr, min(R[g[-1]]["do"]-R[g[0]]["od"], len(" ".join(text))/8), **({"class_temperature": .8} if "zivy" in J[k] else {}))
            W = [(x.start, x.end) for q in N._w.transcribe(librosa.resample(y, orig_sr=24000, target_sr=16000), language="cs", temperature=0, word_timestamps=True)[0] for x in q.words]
            V = rozrez(y, W, [len(t.split()) for t in text])
            if not V: print(g, "pokus", p, "nejde čistě rozstřihnout", flush=True); continue
            Z = [N.znamka(v, stred, c, t, R[i].get("vzor"), "zivy" in J[k]) for v, c, t, i in zip(V, C, text, g)]; q = sum(z[0] for z in Z)
            if best is None or q < best[0]: best = q, V, Z, p
        if not best: print(g, "nepovedlo se, namluv je po jedné"); continue
        for i, v, c, z in zip(g, best[1], C, best[2]):
            sf.write(cesta(i), v, 24000); R[i]["max"] = max(R[i].get("max", 0), round(R[i]["od"]+c, 2)); print(i, k, "pokus", best[3], z[1], R[i]["text"], flush=True)
        json.dump(D, open(w+"/repliky.json", "w"), ensure_ascii=False, indent=1)
