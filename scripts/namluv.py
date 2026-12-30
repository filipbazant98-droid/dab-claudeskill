"""Namluví věty uloženými hlasy z hlasy-postav/: namluv.py <id> [jen=0,4] [seed=1]. Věta s "nalada" použije předlohu <Postava>-<nálada>; zamčené postavy se nemění."""
import json, os, sys, librosa, numpy as np, torch, soundfile as sf
from namluv_klid import nacti, _f0, vyslov, znamka, mluv
torch.set_num_threads(4); H = "hlasy-postav/"; J = json.load(open(H+"postavy.json"))
a = dict(x.split("=") for x in sys.argv[2:]); w = f"work/{sys.argv[1]}"; os.makedirs(w+"/omni", exist_ok=True)
only = [int(i) for i in a.get("jen", "").split(",") if i]; seed = int(a.get("seed", 1)); hlasy = {}
m = nacti()
for i, l in enumerate(json.load(open(w+"/repliky.json"))["repliky"]):
    l["text"] = vyslov(l["text"])
    k = l["kdo"]+("-"+l["nalada"] if "nalada" in l else ""); cesta = f"{w}/omni/{i:02}.wav"
    if (only and i not in only) or ("chybi" in a and os.path.exists(cesta)) or ("oprav" not in a and i not in only and J[l["kdo"]].get("zamceno") and os.path.exists(cesta)): continue
    if k not in hlasy: hlasy[k] = m.create_voice_clone_prompt(ref_audio=H+k+".wav", ref_text=J[k]["text_nahravky"]), _f0(librosa.load(H+k+".wav", sr=24000)[0], 24000)[2]
    pr, stred = hlasy[k]; cil = d = min(l["do"]-l["od"], max(1, len(l["text"])/8)); best = None  # delší čas, než věta unese, model vyplní mumláním
    zn = lambda y: znamka(y, stred, cil, l["text"], l.get("vzor"), "zivy" in J[k])
    if "oprav" in a:  # druhé kolo: jen slabé věty, nový pokus musí být lepší než dosavadní
        y = librosa.load(cesta, sr=24000)[0]; best = (*zn(y), y, "původní")
        if best[0] < 2.5: continue
    nejvic = int(a["oprav"]) if "oprav" in a else 6 if l["text"].endswith(("?", "?!")) else 4
    for pokus in range(nejvic+8):
        if pokus >= nejvic and best and best[0] < 50: break  # navíc jen když má každý pokus zbylé „Dobře“  # otázka se povede jen občas
        torch.manual_seed(seed+pokus)
        try: y = mluv(m, l["text"], pr, d, **({"class_temperature": .7} if "zivy" in J[k] else {})); q = zn(y)
        except ValueError: continue  # model občas vrátí ticho nebo zvuk bez měřitelné výšky, jeden takový pokus nesmí shodit celou dávku
        if best is None or q[0] < best[0]: best = (*q, y, pokus)
        if best[0] < 1.8: break
        if "délka" in q[1]: d = cil*float(np.clip(d/cil/q[1]["délka"], .85, 1.25))  # délku ať trefí model, natahování hotové řeči je slyšet
    if not best: print(i, k, "NEPOVEDLO SE, samé prázdné nahrávky", l["text"], flush=True); continue
    sf.write(cesta, best[2], 24000); print(i, k, "vybrán", best[3], best[1], l["text"], flush=True)
