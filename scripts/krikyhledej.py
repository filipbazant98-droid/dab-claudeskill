"""Hlasité hlasy originálu mimo repliky (křik, bojové pokřiky): krikyhledej.py <id> → work/<id>/kriky-hledane.json. Písničky z dil.json vynechá. Úseky, kde hlas skoro zaniká v ruchu, označí "podezrely" a za sebou je uloží do work/<id>/kriky-podezrele.wav, bývá to zbytek výbuchu a převod by z něj udělal slovo. Co z toho je křik a čí, zapiš do work/<id>/kriky.json jako [[od, do, "postava"], ...]."""
import json, os, sys, librosa, numpy as np, soundfile as sf
from casy import useky, SR
def sila(x): return 20*np.log10(np.sqrt((x**2).mean())+1e-9)
def podezrely(hlas, orig): return bool(sila(hlas)-sila(orig) < -10)  # shortcut: hranice z devíti výkřiků jednoho klipu (falešný -11, většina 0 až -8), upřesnit po celém dílu
_s = np.sin(np.arange(SR)/20); assert podezrely(_s*.1, _s) and not podezrely(_s*.5, _s)
if len(sys.argv) < 2: sys.exit()
w = f"work/{sys.argv[1]}/"; J = json.load(open(w+"repliky.json")); L = J["repliky"]; D = json.load(open(w+"dil.json")) if os.path.exists(w+"dil.json") else {}
o = librosa.load(w+"sep/orig.wav", sr=SR)[0]; v = o-librosa.load(w+"sep/podklad.wav", sr=SR)[0]
plno = sorted([(l["od"], l["max"]) for l in L]+[(k["od"], k["do"]) for k in J["kriky"]]+[tuple(p) for p in D.get("pisnicky", [])]+[(len(v)/SR, 1e9)]); p, V = 0, []
for a, b in plno:
    if a-p >= .35:  # kratší mezera nemůže křik obsahovat a prázdná shodí useky()
        for x, y in useky(v, p, a, pauza=.3):
            c = slice(int(x*SR), int(y*SR)); d = sila(v[c])
            if y-x >= .35 and d > -33.5: V.append({"od": float(x), "do": float(y), "db": round(float(d)), **({"podezrely": True} if podezrely(v[c], o[c]) else {})})
    p = max(p, b)
json.dump(V, open(w+"kriky-hledane.json", "w"), indent=1); print(len(V), "úseků,", round(sum(x["do"]-x["od"] for x in V), 1), "s")
P = [x for x in V if x.get("podezrely")]; z = w+"kriky-podezrele.wav"
if P: sf.write(z, np.concatenate([np.r_[o[int(max(0, x["od"]-.5)*SR):int((x["do"]+.5)*SR)], np.zeros(SR)] for x in P]), SR); print("PODEZŘELÉ, spíš ruch než hlas:", ", ".join(f'{x["od"]:.1f}-{x["do"]:.1f}' for x in P), "→", z)
elif os.path.exists(z): os.remove(z)
