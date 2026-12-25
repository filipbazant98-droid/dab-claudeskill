"""Hlídá, že postava zní ve všech náladách jako jeden člověk: stejny_hlas.py <postava> ... Porovná otisk hlasu (CAM++) nahrávek ukazky-hlasu/<postava>-g-*-g6.wav se základem <postava>-g6.wav a se základy ostatních postav. Je to síto: na krátkých nahrávkách měla stejná postava v různých náladách 0.44-0.71, cizí až 0.60. Běží v prostředí Seed-VC."""
import glob, os, sys, librosa, torch, torchaudio
D = os.path.join(os.environ.get("DAB_HOME", os.path.expanduser("~/.dab")), "seed-vc"); sys.path.insert(0, D)
from modules.campplus.DTDNN import CAMPPlus
def nacti(): m = CAMPPlus(feat_dim=80, embedding_size=192); m.load_state_dict(torch.load(D+"/campplus_cn_common.bin", map_location="cpu")); return m.eval()
@torch.no_grad()
def otisk(m, f):
    x = torchaudio.compliance.kaldi.fbank(torch.from_numpy(librosa.load(f, sr=16000)[0])[None], num_mel_bins=80, dither=0, sample_frequency=16000); return torch.nn.functional.normalize(m((x-x.mean(0, keepdim=True))[None])[0], dim=0)
if __name__ == "__main__":
    m = nacti(); jm = lambda f: os.path.basename(f)[:-7]; Z = {jm(f): otisk(m, f) for f in glob.glob("ukazky-hlasu/*-g6.wav") if "-g-" not in f}; spatne = 0
    for k in sys.argv[1:]:
        for f in sorted(glob.glob(f"ukazky-hlasu/{glob.escape(k)}-g-*-g6.wav")):
            o = otisk(m, f); s = float(o@Z[k]); c, kdo = max(((float(o@z), p) for p, z in Z.items() if p != k), default=(-1, "")); zle = s < c or s < .4; spatne += zle
            print(f"{jm(f)}: shoda {s:.2f}, nejbližší cizí {kdo} {c:.2f}{'  POZOR, možná jiný hlas' if zle else ''}", flush=True)
    sys.exit(spatne > 0)
