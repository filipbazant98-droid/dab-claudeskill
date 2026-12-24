"""Křiky originálu k převlečení: krikyvyrez.py <id>. Čte work/<id>/kriky.json ([[od, do, "postava"], ...]), vyřízne hlas a napíše work/<id>/ukoly-kriky.json pro prevod.py; hotové přeskočí. sestav.py je pak přidá do scénáře."""
import json, os, sys, soundfile as sf
w = os.path.abspath(f"work/{sys.argv[1]}")+"/"; H = os.path.abspath("hlasy-postav")+"/"; os.makedirs(w+"kriky", exist_ok=True); REF = json.load(open("serial.json")).get("kriky_predlohy", {})
o, sr = sf.read(w+"sep/orig.wav", dtype="float32"); p, _ = sf.read(w+"sep/podklad.wav", dtype="float32"); U = []
for i, (a, b, k) in enumerate(json.load(open(w+"kriky.json"))):
    z, ven = f"{w}kriky/{i:02}_z.wav", f"{w}kriky/{i:02}.wav"; sf.write(z, (o-p)[int(a*sr):int(b*sr)].mean(1), sr)
    if not os.path.exists(ven): U.append({"z": z, "hlas": [f"{H}{n}.wav" for n in REF.get(k, [k])], "ven": ven, "pul": 0})
for u in U: assert all(map(os.path.exists, u["hlas"])), u
json.dump(U, open(w+"ukoly-kriky.json", "w"), ensure_ascii=False); print(len(U), "křiků k převodu")
