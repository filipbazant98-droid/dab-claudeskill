"""Doslovný přepis bez doplňování: hlasky.py <nahrávka.wav> ... Model píše písmeno, jen když ho slyší (žádný jazykový model, na rozdíl od Whisperu nic nehádá z kontextu). Porovná to s textem vzoru a vypíše, které hlásky chybí nebo zní jinak. Text bere z .json vedle nahrávky, jinak ze "vzory6". Je to síto, verdikt má uživatel; nahrávku kvůli němu sám nezahazuj."""
import collections, difflib, json, os, re, sys
MODEL = "comodoro/wav2vec2-xls-r-300m-cs-250"
ZNELE = str.maketrans("bdďgvzžh", "ptťkfsšx")  # na konci slov a vedle sebe se znělost v češtině mění, není to chyba
def zvuky(t):
    """Text na posloupnost (hláska, pořadí slova) podle výslovnosti; délky samohlásek a i/y se nerozlišují."""
    o = []
    for n, w in enumerate(re.sub(r"[^\w ]", " ", t.lower()).split()):
        for a, b in (("ch", "X"), ("dě", "ďe"), ("tě", "ťe"), ("ně", "ňe"), ("mě", "mňe"), ("ě", "je"), ("x", "ks"), ("w", "v"), ("q", "kv")): w = w.replace(a, b)
        w = re.sub(r"([dtn])(?=[ií])", lambda m: {"d": "ď", "t": "ť", "n": "ň"}[m[1]], w)
        o += [(c, n) for c in w.translate(str.maketrans("áéíóúůýy", "aeiouuii")) if c.isalpha()]
    return o
def stejne(a, b): return a.lower().translate(ZNELE) == b.lower().translate(ZNELE) or {a, b} in ({"X", "h"}, {"X", "k"})
def porovnej(text, prepis):
    """Co v přepisu proti textu nesedí: [(slovo, hláska, co místo ní zní)] a kolikrát která hláska v textu je. Hranice slov nerozhodují, model je často posouvá."""
    A, B = zvuky(text), zvuky(prepis); W = re.sub(r"[^\w ]", " ", text).split(); f = lambda Z: [c.lower().translate(ZNELE) for c, n in Z]; R = []
    for t, i, j, k, l in difflib.SequenceMatcher(None, f(A), f(B), autojunk=False).get_opcodes():
        if t in ("replace", "delete"):
            for x in range(i, j):
                b = B[k+x-i][0] if t == "replace" and k+x-i < l else ""
                if not (x and stejne(A[x][0], A[x-1][0])) and not (b and stejne(A[x][0], b)): R.append((W[A[x][1]], A[x][0], b))  # zdvojená hláska zní jednou
    return R, collections.Counter(c for c, n in A)
assert porovnej("Řekni, už přijeli?", "řekni uš přijeli")[0] == [] and porovnej("Dlouhé cesty.", "dlouhé ces")[0] == [("cesty", "t", ""), ("cesty", "i", "")] and porovnej("Říkal čaj", "ríkal caj")[0] == [("Říkal", "ř", "r"), ("čaj", "č", "c")]
def nacti():
    import torch; from transformers import AutoModelForCTC, Wav2Vec2CTCTokenizer, Wav2Vec2FeatureExtractor
    torch.set_num_threads(4); return AutoModelForCTC.from_pretrained(MODEL).eval(), Wav2Vec2FeatureExtractor.from_pretrained(MODEL), Wav2Vec2CTCTokenizer.from_pretrained(MODEL)
def slys(M, f):
    """Doslovný přepis; dlouhou nahrávku krájí v tichu, ať nedojde paměť."""
    import librosa, numpy as np, torch
    m, fe, tk = M; y = librosa.load(f, sr=16000)[0]; T = librosa.effects.split(y, top_db=35); K = []
    for a, b in T:
        if K and b-K[-1][0] < 12*16000: K[-1][1] = b
        else: K.append([a, b])
    with torch.no_grad(): return " ".join(tk.decode(m(fe(np.pad(y[max(0, a-1600):b+1600], 3200), sampling_rate=16000, return_tensors="pt").input_values).logits[0].argmax(-1)) for a, b in K)
if __name__ == "__main__":
    S = json.load(open("serial.json")); M = nacti()
    for f in sys.argv[1:]:
        p = f[:-3]+"json"
        if os.path.exists(p): text = " ".join(json.load(open(p)))
        else: from vzor6 import zadani; text = zadani(re.sub(r"(-g6)?\.wav$", "", os.path.basename(f)), S)["text"]
        t = slys(M, f); R, N = porovnej(text, t); C = collections.Counter(h for _, h, _ in R)
        print(f"\n{f}\n  slyší: {t}\n  sedí {1-len(R)/sum(N.values()):.0%} hlásek; nikdy nezazní správně: {' '.join(h for h in C if C[h] == N[h]) or 'nic'}\n  nesedí: "+(", ".join(f"{w} ({h}→{b or 'nic'})" for w, h, b in R) or "nic"), flush=True)
