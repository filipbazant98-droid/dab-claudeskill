"""Hlídá, že postava zní ve všech náladách jako jeden člověk: stejny_hlas.py <postava> ... Porovná otisk hlasu (CAM++) všech nahrávek postavy (ukazky-hlasu/*-g6.wav a work/*/hra/*.wav) s její klidnou nahrávkou a s klidnými nahrávkami ostatních postav. Je to síto: na krátkých nahrávkách měla stejná postava v různých náladách 0.44-0.71, cizí až 0.60. Běží v prostředí Seed-VC."""
import glob, os, re, sys, librosa, torch, torchaudio
D = os.path.join(os.environ.get("DAB_HOME", os.path.expanduser("~/.dab")), "seed-vc"); sys.path.insert(0, D)
from modules.campplus.DTDNN import CAMPPlus
def nacti(): m = CAMPPlus(feat_dim=80, embedding_size=192); m.load_state_dict(torch.load(D+"/campplus_cn_common.bin", map_location="cpu")); return m.eval()
@torch.no_grad()
def otisk(m, f):
    x = torchaudio.compliance.kaldi.fbank(torch.from_numpy(librosa.load(f, sr=16000)[0])[None], num_mel_bins=80, dither=0, sample_frequency=16000); return torch.nn.functional.normalize(m((x-x.mean(0, keepdim=True))[None])[0], dim=0)
if __name__ == "__main__":
    m = nacti(); jm = lambda f: re.sub(r"(-g6|_\d+)\.wav$", "", os.path.basename(f)); F = sorted(glob.glob("ukazky-hlasu/*-g6.wav"))+sorted(glob.glob("work/*/hra/*.wav")); zaklad = {jm(f): f for f in reversed(F) if "-g-" not in f}; Z = {k: otisk(m, f) for k, f in zaklad.items()}; spatne = 0
    for k in sys.argv[1:]:
        for f in (f for f in F if jm(f).split("-g-")[0] == k and f != zaklad.get(k)):
            o = otisk(m, f); s = float(o@Z[k]); c, kdo = max(((float(o@z), p) for p, z in Z.items() if p != k), default=(-1, "")); zle = s < c or s < .4; spatne += zle
            print(f"{f}: shoda {s:.2f}, nejbližší cizí {kdo} {c:.2f}{'  POZOR, možná jiný hlas' if zle else ''}", flush=True)
    sys.exit(spatne > 0)
