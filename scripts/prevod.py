"""Převleče zahranou větu do hlasu naší postavy, projev zůstane: prevod.py ukoly.json, kde úkol = {"z": wav, "hlas": [wavy postavy], "ven": wav, "pul": posun v půltónech, "kroku": 25}. Spouští se ze složky seed-vc, cesty v úkolech musí být úplné."""
import json, os, shutil, sys, tempfile, time, types
sys.path.insert(0, os.getcwd()); import numpy as np, librosa, soundfile as sf, torch, inference
torch.set_num_threads(4); model = []; puvodni = inference.load_models
inference.load_models = lambda a: model[0] if model else model.append(puvodni(a)) or model[0]  # modely se načtou jen jednou
def prevlec(z, hlas, ven, pul=0, kroku=25):
    with tempfile.TemporaryDirectory() as d:
        r = np.concatenate([np.r_[librosa.effects.trim(librosa.load(h, sr=44100)[0], top_db=40)[0], np.zeros(8820, np.float32)] for h in hlas]); sf.write(d+"/ref.wav", r, 44100)
        y = librosa.load(z, sr=44100)[0]; k = 13230; sf.write(d+"/z.wav", np.r_[np.zeros(k, np.float32), y, np.zeros(k, np.float32)], 44100)  # ticho kolem, ať krátká věta nemá useknutý okraj
        inference.main(types.SimpleNamespace(source=d+"/z.wav", target=d+"/ref.wav", output=d+"/o", diffusion_steps=kroku, length_adjust=1.0, inference_cfg_rate=.7, f0_condition=True, auto_f0_adjust=False, semi_tone_shift=pul, checkpoint=None, config=None, fp16=False))
        v, sr = sf.read(d+"/o/"+os.listdir(d+"/o")[0]); v = v[k:k+len(y)]; assert abs(len(v)-len(y)) < 2000, "převod změnil délku"; sf.write(ven, v, sr)
if __name__ == "__main__":
    for u in json.load(open(sys.argv[1])): t = time.time(); prevlec(**u); print("hotovo", u["ven"], f"{time.time()-t:.0f} s", flush=True)
