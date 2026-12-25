"""Změří efekt hlasu v původním zvuku a stejný dá našemu dabingu: efekt_original.py <id> vypíše dozvuk postav; efekt_original.py <id> <postava> [půltóny] vypíše profil do serial.json ("efekt": {...}), míchání ho použije.
Jedna věta je na měření málo, bere se medián přes všechny věty postavy a porovnává se s běžným hlasem téhož dílu."""
import json, sys
import numpy as np
from scipy.signal import fftconvolve, stft
PASMA = [(80, 160), (160, 315), (315, 630), (630, 1250), (1250, 2500), (2500, 5000), (5000, 10000)]
SILY = (0, .05, .1, .14, .2, .28, .4, .6)
db = lambda x: 10*np.log10(x+1e-12)
def dozvuk(klipy, sr):
    """(doba doznívání v s, hladina 250 ms po konci řeči v dB): čím víc dozvuku, tím vyšší obojí."""
    T, O = [], []
    for y in klipy:
        y = np.pad(y, (0, int(.5*sr))); h = int(.01*sr); f, _, Z = stft(y, sr, nperseg=1024, noverlap=1024-h); S = np.abs(Z)**2
        for p, q in ((300, 600), (600, 1200), (1200, 2400), (2400, 4800)):
            e = np.convolve(db(S[(f >= p) & (f < q)].sum(0)), np.ones(3)/3, "same"); k = 0
            while k < len(e)-6:
                j = k
                while j+1 < len(e) and e[j+1] < e[j]: j += 1
                if j-k >= 6 and e[k] > e.max()-25 and e[k]-e[j] > 8: T.append(60*(j-k)*.01/(e[k]-e[j]))
                k = j+1
        L = db(S[(f > 200) & (f < 6000)].sum(0)); k = np.where(L > L.max()-15)[0][-1]; O.append(max(-60, L[k+20:k+30].mean()-L.max()))
    return (float(np.median(T)) if T else np.nan), float(np.median(O))
def pridej(y, sr, T, sila):
    """Dozvuk stejného druhu jako efekt duch, s volitelnou délkou a silou; suchý hlas beze změny."""
    if not sila: return np.asarray(y, np.float32)
    t = np.arange(int(max(.3, 2.5*T)*sr))/sr; ir = np.convolve(np.random.default_rng(2).standard_normal(len(t)), np.ones(7)/7, "same")*np.exp(-t/T)*(t > .02); ir /= np.sqrt((ir**2).sum())
    v = np.pad(np.asarray(y, np.float32), (0, len(t))); return (v+sila*fftconvolve(v, ir)[:len(v)]).astype(np.float32)
def najdi(klipy, sr, pomer, T=.6):
    """Síla dozvuku, po které naše věty doznívají pomer-krát déle než suché, stejně jako postava v originále proti běžnému hlasu.
    shortcut: délka T je daná předem, oddělovač hudby v originále usekává konce dozvuku; zpřesnit, až budou konce slyšet."""
    zaklad = dozvuk(klipy, sr)[0]; m = [(s, dozvuk([pridej(y, sr, T, s) for y in klipy], sr)[0]/zaklad) for s in SILY]; return min(m, key=lambda x: abs(np.log(x[1]/pomer)))
def spektrum(klipy, sr):
    y = np.concatenate(klipy); f, _, Z = stft(y, sr, nperseg=4096); S = np.abs(Z)**2; e = S.sum(0); s = S[:, e > e.max()*.01].mean(1); p = np.array([s[(f >= a) & (f < b)].sum() for a, b in PASMA]); return db(p/p.sum())
def podle_originalu(y, sr, pul=0, pasma=None, T=.6, sila=0):
    """Hlas posunutý o pul půltónů, se zastoupením pásem podle originálu a s dozvukem; hlasitost řeči stejná. Umělé chrčení nepřidávat, uživatel v něm slyšel cikády."""
    import librosa
    y = np.asarray(y, np.float32); v = librosa.effects.pitch_shift(y, sr=sr, n_steps=pul) if pul else y.copy()
    if pasma is not None:
        g = np.clip(np.array(pasma)-spektrum([v], sr), -14, 14); f = np.fft.rfftfreq(len(v), 1/sr); st = np.log([np.sqrt(a*b) for a, b in PASMA])
        v = np.fft.irfft(np.fft.rfft(v)*10**(np.interp(np.log(f+1), st, g)/20), len(v))
    v = v*np.sqrt(np.mean(y**2)/np.mean(v**2)); s = np.abs(v).max()/.9; v = np.tanh(v/max(s, .5))*max(s, .5) if s > 1 else v
    return pridej(v, sr, T, sila)
def profil(orig, sr, bezny, pul=0):
    """Nastavení pro podle_originalu(): klipy postavy v originále a klipy běžných hlasů z originálu."""
    p = dozvuk(orig, sr)[0]/dozvuk(bezny, sr)[0]; return {"pul": pul, "pasma": [round(float(x), 1) for x in spektrum(orig, sr)], "T": .6, "sila": najdi(bezny, sr, p)[0] if p > 1.3 else 0}
if __name__ == "__main__":
    import librosa, soundfile as sf
    w = f"work/{sys.argv[1]}/"; R = json.load(open(w+"repliky.json"))["repliky"]; SR = 22050; K = {}
    def klip(l): a, b = (sf.read(w+f"sep/{n}.wav", start=int(l["od"]*44100), stop=int((l["do"]+.5)*44100), dtype="float32")[0].mean(1) for n in ("orig", "podklad")); return librosa.resample(a-b, orig_sr=44100, target_sr=SR)
    for l in R:
        if l["do"]-l["od"] > .6 and len(K.setdefault(l["kdo"], [])) < 10: K[l["kdo"]].append(klip(l))
    D = {k: dozvuk(x, SR)[0] for k, x in K.items()}; stred = float(np.nanmedian([D[k] for k in K if len(K[k]) >= 5])); bezny = [y for k in K if len(K[k]) >= 5 and D[k] < 1.2*stred for y in K[k][:3]]; b = dozvuk(bezny, SR)[0]
    y = bezny[:6]; assert najdi(bezny, SR, dozvuk([pridej(x, SR, .6, .14) for x in y], SR)[0]/dozvuk(y, SR)[0])[0] in (.1, .14, .2)  # zkouška na dozvuku známé síly
    if len(sys.argv) > 2: print(json.dumps(profil(K[sys.argv[2]], SR, bezny, float(sys.argv[3]) if len(sys.argv) > 3 else 0))); sys.exit()
    for k, x in K.items(): p = D[k]/b; print(f"{k}: vět {len(x)}, doznívá {p:.2f}x", "málo vět, ověř poslechem" if len(x) < 3 else f"DOZVUK, síla asi {najdi(bezny, SR, p)[0]}" if p > 1.3 else "bez dozvuku")
