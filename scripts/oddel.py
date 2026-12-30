"""Oddělí hlas od hudby a efektů: oddel.py <id> [od do] -> work/<id>/sep/podklad.wav (původní zvuk bez hlasu).
Mel-Band RoFormer, github.com/KimberleyJensen/Mel-Band-Roformer-Vocal-Model (MIT). Demucs mazal s hlasem i rány, filmový CDX23 zase nechával křik."""
import os, sys, time, numpy as np, torch, yaml, soundfile as sf
K = os.path.join(os.environ.get("DAB_HOME") or os.path.expanduser("~/.dab"), "roformer/"); sys.path.insert(0, K)
from models.mel_band_roformer import MelBandRoformer
torch.set_num_threads(4); w = f"work/{sys.argv[1]}/sep"
class L(yaml.SafeLoader): pass
L.add_constructor("tag:yaml.org,2002:python/tuple", lambda l, n: tuple(l.construct_sequence(n)))
m = MelBandRoformer(**yaml.load(open(K+"configs/config_vocals_mel_band_roformer.yaml"), L)["model"])
m.load_state_dict(torch.load(K+"MelBandRoformer.ckpt", map_location="cpu", weights_only=True)); m.eval(); ZAR = "cuda" if torch.cuda.is_available() else "cpu"; m.to(ZAR)
x, sr = sf.read(f"{w}/orig.wav", dtype="float32", always_2d=True); assert sr == 44100 and x.shape[1] == 2, (sr, x.shape)
cely = x
if len(sys.argv) > 2:  # jen úsek, s 4 s navíc kvůli okrajům; zbytek souboru zůstává, jak byl
    od, do = (int(float(t)*sr) for t in sys.argv[2:4]); od = max(0, od); do = min(len(x), do); zac = max(0, od-4*sr); x = x[zac:do+4*sr]
C, H = 352800, 176400; n = len(x); X = np.pad(x.T, ((0, 0), (H, C))); hlas, vaha = np.zeros_like(X), np.zeros(X.shape[1], np.float32)
okno = np.hanning(C).astype(np.float32)+1e-4; t0 = time.time()
with torch.inference_mode():
    for a in range(0, n+H, H):
        k = X[:, a:a+C]
        if k.shape[1] < C: break
        y = m(torch.from_numpy(k)[None].to(ZAR))[0].cpu().numpy(); hlas[:, a:a+y.shape[1]] += y*okno[:y.shape[1]]; vaha[a:a+y.shape[1]] += okno[:y.shape[1]]
        print(round(a/sr), "s", round(time.time()-t0), "s práce", flush=True)
hlas = (hlas/np.maximum(vaha, 1e-6))[:, H:H+n]; p = x-hlas.T
if len(sys.argv) > 2:
    try: q = sf.read(f"{w}/podklad.wav", dtype="float32", always_2d=True)[0]
    except sf.LibsndfileError: q = cely.copy()
    assert len(q) == len(cely); q[od:do] = p[od-zac:do-zac]; p = q
sf.write(f"{w}/podklad.wav", p, sr)
