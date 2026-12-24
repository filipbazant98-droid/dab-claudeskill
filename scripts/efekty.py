"""Zvukové efekty hlasů pro míchání; v repliky.json: "hlasy": {"Příšera": {"efekt": "monstrum"}}."""
import librosa, numpy as np
from scipy.signal import butter, fftconvolve, sosfilt
def monstrum(y, sr, sila=.6):
    """Hlas zdvojený o kvintu a oktávu níž, chraplavé chvění a dozvuk jeskyně; původní hlas zůstává nejsilnější, ať je rozumět."""
    y = np.asarray(y, np.float32); n = len(y)+int(.6*sr); z = lambda a: np.pad(a, (0, n-len(a)))
    kvinta, oktava = (librosa.effects.pitch_shift(y, sr=sr, n_steps=s) for s in (-7, -12))
    t = np.arange(n)/sr; v = z(y)+sila*(.6*np.roll(z(kvinta), int(.012*sr))+.55*np.roll(z(oktava), int(.02*sr))*(1+.5*np.sin(2*np.pi*31*t)))
    v = np.tanh(2.2*v/np.abs(v).max()); T = np.arange(int(.6*sr))/sr
    ir = np.random.default_rng(1).standard_normal(len(T))*np.exp(-T/.16); ir /= np.sqrt((ir**2).sum())
    v = v+.22*sila*fftconvolve(v, ir)[:n]; return (v/np.abs(v).max()*np.abs(y).max()).astype(np.float32)
def duch(y, sr, sila=.14):
    """Dlouhý měkký dozvuk ze záhrobí; suchý hlas beze změny."""
    y = np.asarray(y, np.float32); n = len(y)+int(2*sr); T = np.arange(int(2*sr))/sr
    ir = np.convolve(np.random.default_rng(2).standard_normal(len(T)), np.ones(7)/7, "same")*np.exp(-T/.6)*(T > .06); ir /= np.sqrt((ir**2).sum())
    v = np.pad(y, (0, n-len(y))); return (v+sila*fftconvolve(v, ir)[:n]).astype(np.float32)
def plna_pusa(y, sr):
    """Mluví s jídlem v puse: výšky tlumené, huhňavé hloubky, hlasitost stejná. Samo nestačí, zmuchlat se musí i text pro model („Fo je koufek ofut.“)."""
    y = np.asarray(y, np.float32); f = np.fft.rfftfreq(len(y), 1/sr)
    g = 1/np.sqrt(1+(f/2100)**4)+.05; g *= 1+.6*np.exp(-((f-280)/130)**2)-.45*np.exp(-((f-1100)/300)**2)
    v = np.fft.irfft(np.fft.rfft(y)*g, len(y)); return (v*np.sqrt(np.mean(y**2)/np.mean(v**2))).astype(np.float32)
def televize(y, sr):
    """Reproduktor staré televize v pokoji: žádné basy, ořezané výšky, nosové středy, lehké přebuzení a ozvěna plastové skříně; hlasitost stejná."""
    y = np.asarray(y, np.float32); v = sosfilt(butter(4, [320, 4200], "band", fs=sr, output="sos"), y); v = v+.8*sosfilt(butter(1, [900, 1900], "band", fs=sr, output="sos"), v)
    v = np.tanh(2.5*v/(np.abs(v).max()+1e-9)); d = int(.0011*sr); v[d:] += .35*v[:-d].copy(); v = sosfilt(butter(2, [300, 5000], "band", fs=sr, output="sos"), v)
    return (v*np.sqrt(np.mean(y**2)/(np.mean(v**2)+1e-12))).astype(np.float32)
EFEKTY = {"televize": televize, "monstrum": monstrum, "duch": duch, "plna_pusa": plna_pusa}
if __name__ == "__main__":
    x = np.random.default_rng(0).standard_normal(48000)*.1; o = televize(x, 48000); S = np.abs(np.fft.rfft(o))**2; assert len(o) == 48000 and S[:200].mean()+S[8000:].mean() < .1*S[600:3000].mean() and abs(o.std()/x.std()-1) < .01
    t = np.arange(48000)/48000; y = (.1*np.sin(2*np.pi*150*t)).astype(np.float32); o = monstrum(y, 48000); F = np.abs(np.fft.rfft(o[:48000]))**2; assert np.isfinite(o).all() and F[60:120].sum() > .01*F.sum()  # přibyly hloubky
    assert len(duch(y, 48000)) == 3*48000 and abs(plna_pusa(x, 48000).std()/x.std()-1) < .01
