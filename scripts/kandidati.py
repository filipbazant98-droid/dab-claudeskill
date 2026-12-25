"""Víc pokusů na větu do work/<id>/kand/<věta>_<pokus>.wav, vybírá se poslechem (vyber.py): kandidati.py <id> i,j,k [pokusů] [kolik dobrých stačí] [semínko]. Vyřadí jen useknuté, nesrozumitelné a moc dlouhé. Věty bez jediného dobrého pokusu zkus příště s jiným semínkem."""
import glob, json, os, sys, librosa, numpy as np, torch, soundfile as sf
from namluv_klid import nacti, srozumitelnost, vyslov, dozneni, dojezd, pauza, mluv
torch.set_num_threads(4); H = "hlasy-postav/"; J = json.load(open(H+"postavy.json")); w = f"work/{sys.argv[1]}/"; os.makedirs(w+"kand", exist_ok=True)
R = json.load(open(w+"repliky.json"))["repliky"]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 5; dost = int(sys.argv[4]) if len(sys.argv) > 4 else N; S = int(sys.argv[5]) if len(sys.argv) > 5 else 700; hlasy = {}
m = nacti()
for i in map(int, sys.argv[2].split(",")):
    l = R[i]; k = l["kdo"]+("-"+l["nalada"] if "nalada" in l else ""); t = vyslov(l["text"]); d = l["do"]-l["od"]
    if k not in hlasy: hlasy[k] = m.create_voice_clone_prompt(ref_audio=H+k+".wav", ref_text=J[k]["text_nahravky"])
    ok_ = 0; kratka = len(t.split()) <= 3; dal = min((x["od"] for x in R if x["od"] > l["od"]+.05 and "pod" not in x), default=1e9)
    strop = max(1.15, min(1.6, (dal-.01-l["od"])/d))  # kde je za větou ticho, smí být delší než originál
    if glob.glob(f"{w}kand/{i:02}_[0-9]*.wav"): continue  # po přerušení pokračuje, kde skončil
    for p in range(N):
        if ok_ == dost: break
        torch.manual_seed(S+p); y = mluv(m, t, hlasy[k], d*(1+.04*p), class_temperature=.5+.1*(p % 3))
        a, b = librosa.effects.trim(y, top_db=38)[1]; r = (b-a)/24000/d; c = srozumitelnost(y, t); u = dozneni(y); z = dojezd(y, 24000); ok = (u < -35 or u < -30 and z >= 100) and z >= (30 if kratka else 40) and pauza(y, 24000, t) < .2 and c > (.65 if kratka else .85) and r < strop
        ok_ += ok
        if ok: sf.write(f"{w}kand/{i:02}_{p}.wav", y, 24000)
        print(i, p, "ok" if ok else "vyřazen", "délka", round(r, 2), "rozumět", round(c, 2), "konec dB", round(float(u)), "dojezd", z, t, flush=True)
