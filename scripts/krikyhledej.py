"""Hlasité hlasy originálu mimo repliky (křik, bojové pokřiky): krikyhledej.py <id> → work/<id>/kriky-hledane.json. Písničky z dil.json vynechá. Co z toho je křik a čí, zapiš do work/<id>/kriky.json jako [[od, do, "postava"], ...]."""
import json, os, sys, librosa, numpy as np
from casy import useky, SR
w = f"work/{sys.argv[1]}/"; J = json.load(open(w+"repliky.json")); L = J["repliky"]; D = json.load(open(w+"dil.json")) if os.path.exists(w+"dil.json") else {}
v = librosa.load(w+"sep/orig.wav", sr=SR)[0]-librosa.load(w+"sep/podklad.wav", sr=SR)[0]
plno = sorted([(l["od"], l["max"]) for l in L]+[(k["od"], k["do"]) for k in J["kriky"]]+[tuple(p) for p in D.get("pisnicky", [])]+[(len(v)/SR, 1e9)]); p, V = 0, []
for a, b in plno:
    if a > p:
        for x, y in useky(v, p, a, pauza=.3):
            s = v[int(x*SR):int(y*SR)]; d = 20*np.log10(np.sqrt((s**2).mean())+1e-9)
            if y-x >= .35 and d > -33.5: V.append({"od": float(x), "do": float(y), "db": round(float(d))})
    p = max(p, b)
json.dump(V, open(w+"kriky-hledane.json", "w"), indent=1); print(len(V), "úseků,", round(sum(x["do"]-x["od"] for x in V), 1), "s")
