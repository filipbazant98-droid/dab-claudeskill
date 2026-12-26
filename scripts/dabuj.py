"""Mix dabingu do videa: dabuj.py <id> <video> <výstup.mp4>. Bere work/<id>/repliky.json, nahrávky z omni/ a zvuk bez hlasů ze sep/podklad.wav."""
import json, os, re, subprocess, sys
import librosa, numpy as np, parselmouth, soundfile as sf
from parselmouth.praat import call
from efekty import EFEKTY
from efekt_original import podle_originalu
from mistr import jas, sila, vyrovnej, odraz, okna
SR = 48000; vid, video, out = sys.argv[1:4]
w = f"work/{vid}"; J = json.load(open(f"{w}/repliky.json")); V, L = J["hlasy"], J["repliky"]
load = lambda p: librosa.load(p, sr=SR, mono=False)[0]
stereo = lambda y: np.atleast_2d(y) if np.ndim(y) > 1 else np.stack([y, y])
orig, pod = stereo(load(f"{w}/sep/orig.wav")), stereo(load(f"{w}/sep/podklad.wav"))  # podklad: oddel.py
voc = orig-pod; mono, n = voc.mean(0), orig.shape[1]
hlas = lambda l: sila(mono[int(l["od"]*SR):int(l["do"]*SR)], SR); HLAS = np.median([hlas(l) for l in L])
new = np.zeros(n, np.float32); long_ = []; vrstvy = {}; skup = lambda l: (l["kdo"], l.get("nalada")); JAS = {}
for i, l in enumerate(L): JAS.setdefault(skup(l), []).append(jas(librosa.effects.trim(load(f"{w}/omni/{i:02}.wav"), top_db=35)[0], SR))
for i, l in enumerate(L):
    slot = l["max"]-l["od"]; y = librosa.effects.trim(load(f"{w}/omni/{i:02}.wav"), top_db=55)[0]; y[-480:] *= np.linspace(1, 0, 480)  # tiché koncovky patří k větě
    konec = librosa.effects.trim(y, top_db=38)[1][1]/SR  # délku řeči měř bez tichého doznění
    scale = float(np.clip((l["do"]-l["od"])/konec, .93, 1.1))  # na délku originálu, víc už by znělo plechově
    if abs(scale-1) > (.08 if konec < slot+.05 else .02): y = call(parselmouth.Sound(y.astype(float), SR), "Lengthen (overlap-add)", 70, 700, scale).values[0].astype(np.float32)
    delka = librosa.effects.trim(y, top_db=38)[1][1]/SR
    if delka > slot+.1: long_.append(l["text"])
    y = vyrovnej(y, SR, np.median(JAS[skup(l)])); y *= 10**((-21+l.get("hlasitost", np.clip(.9*(hlas(l)-HLAS), -3, 5))-sila(y, SR))/20)  # šepot tišeji a křik silněji, jak to zahrál původní herec
    if e := l.get("efekt", V[l["kdo"]].get("efekt")): y = podle_originalu(y, SR, **e) if isinstance(e, dict) else EFEKTY[e](y, SR)  # až po hlasitosti, dozvuk by ji zkreslil
    a = int(l["od"]*SR); y = y[:n-a]; new[a:a+len(y)] += y
    kde = next((p[-1] for p in reversed(J.get("prostory", [])) if l["od"] >= p[0]), "pokoj"); vrstvy.setdefault(kde, np.zeros(n, np.float32))[a:a+len(y)] += y
    print(f'{i:3} {l["kdo"]:10}{l["od"]:7} {delka:.2f}/{slot:.2f}s {l["text"]}')
for k in J.get("kriky", []):  # původní křik převlečený do hlasu postavy (prevod.py), hlasitost podle originálu; dozvuk už v sobě má
    a, b = int(k["od"]*SR), int(k["do"]*SR); y = librosa.load(k["soubor"], sr=SR)[0][:b-a]; y = y*10**((sila(mono[a:b], SR)-sila(y, SR))/20); f = int(.03*SR); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f); new[a:a+len(y)] += y
print("NEVEJDE SE:", long_)
# mimo repliky zůstává nedotčený originál i s vzdechy a ranami, jinak efekty mizí a vracejí se
rec = np.convolve(okna(L+J.get("kriky", []), mono, SR), np.ones(1920)/1920, "same").astype(np.float32); bed = orig-voc*rec
sum_ = np.convolve(np.random.default_rng(3).standard_normal(n), np.ones(40)/40, "same"); sum_ *= 10**(-62/20)/sum_.std()  # místo digitálního ticha
mix = (bed+new+sum_+sum(odraz(y, SR, k) for k, y in vrstvy.items())).astype(np.float32)
sf.write(f"{w}/hlasy.wav", new, SR); mix *= min(1, .95/np.abs(mix).max()); sf.write(f"{w}/mix.wav", mix.T, SR)
def ffm(*a): return subprocess.run(["ffmpeg", "-hide_banner", *a], check=True, capture_output=True, text=True).stderr
lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", ffm("-i", f"{w}/mix.wav", "-af", "ebur128", "-f", "null", "-"))[-1]); os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
# stálé zesílení a omezovač špiček; loudnorm v jednom průchodu hlasitost průběžně měnil a efekty kolísaly
ffm("-y", "-i", video, "-i", f"{w}/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", f"volume={-14-lufs}dB,alimiter=limit=.8:level=false", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", out)
