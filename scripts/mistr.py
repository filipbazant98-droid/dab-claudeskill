"""Mastering dialogu před mícháním: srovnání barvy vět jedné postavy, jemná komprese, prostor podle scény, zbytky původní řeči."""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
def jas(y, sr):
    """Poměr výšek (2 až 6 kHz) k tělu hlasu (0,2 až 1 kHz) v dB."""
    S = np.abs(np.fft.rfft(y))**2; f = np.fft.rfftfreq(len(y), 1/sr); return 10*np.log10(S[(f > 2000) & (f < 6000)].sum()/S[(f > 200) & (f < 1000)].sum()+1e-9)
def sila(y, sr):
    """Hlasitost řeči bez pauz (dB): průměr nejhlasitější třetiny. Průměr přes celé okno počítal i ticho a křik pak vyšel stejně jako šepot."""
    k = sr//50; e = np.sort([np.mean(y[i:i+k]**2) for i in range(0, max(1, len(y)-k), k//2)]); return 10*np.log10(np.mean(e[-max(3, len(e)//3):])+1e-12)
def vyrovnej(y, sr, cil):
    """Dorovná jas k ostatním větám postavy (napůl, nejvýš 4 dB), odřízne dunění a zkrotí špičky 2:1."""
    y = sosfilt(butter(2, 70, "high", fs=sr, output="sos"), y); g = np.clip((cil-jas(y, sr))/2, -4, 4)
    f = np.fft.rfftfreq(len(y), 1/sr); y = np.fft.irfft(np.fft.rfft(y)*10**(g*np.clip(np.log2(np.maximum(f, 1)/1000), 0, 1)/20), len(y))
    k = int(.03*sr); e = 20*np.log10(np.sqrt(np.convolve(y**2, np.ones(k)/k, "same"))+1e-6); prah = np.percentile(e, 75)
    r = np.convolve(np.clip((e-prah)/2, 0, 3), np.ones(k)/k, "same"); return (y*10**(-r/20)).astype(np.float32)
def dojezd(y, sr):
    """Za kolik ms věta dozní: od posledního hlasitého místa (-12 dB) do ticha (-35 dB). Živá řeč má většinou přes 50, pod 40 zní konec useknutě."""
    k = int(.01*sr); e = np.array([np.sqrt(np.mean(y[a:a+2*k]**2)) for a in range(0, max(1, len(y)-2*k), k)]); d = 20*np.log10(e/(e.max()+1e-9)+1e-6)
    return 10*int(np.flatnonzero(d > -35)[-1]-np.flatnonzero(d > -12)[-1])
def pauza(y, sr, text):
    """O kolik sekund je nejdelší ticho uvnitř věty delší, než dává smysl: s interpunkcí uvnitř 0,7 s, bez ní 0,3 s."""
    k = sr//100; e = np.array([np.sqrt(np.mean(y[a:a+k]**2)) for a in range(0, max(1, len(y)-k), k)]); h = np.flatnonzero(e > e.max()*10**(-35/20)); d = np.diff(h).max() if len(h) > 1 else 0
    return max(0., d/100-(.7 if any(c in ",.;:!?…" for c in text.rstrip(" .,!?…")) else .3))
PROSTOR = {"pokoj": (.045, .008, .16), "chodba": (.11, .012, .2), "venku": (.03, .045, 0)}  # doznívání s, první odraz s, síla; venku originál nedoznívá, dřívější 0,07 znělo jako místnost
def odraz(y, sr, kde):
    """Dozvuk prostředí: jméno z PROSTOR, nebo přímo síla změřená z originálu (prostor.py)."""
    doz, prvni, sila = PROSTOR[kde] if kde in PROSTOR else (*PROSTOR["pokoj"][:2], kde); T = np.arange(int((prvni+5*doz)*sr))/sr
    ir = np.convolve(np.random.default_rng(0).standard_normal(len(T)), np.ones(9)/9, "same")*np.exp(-T/doz)*(T > prvni); ir /= np.sqrt((ir**2).sum())
    return sila*fftconvolve(y, ir.astype(np.float32))[:len(y)]
def okna(L, hlas, sr, nejvic=.5):
    """Kde pustit podklad bez hlasu: věta s okrajem a k ní doznívající zbytek původní řeči. Delší zvuk je vzdech nebo křik, ten zůstává."""
    h = sr//100; e = np.array([np.sqrt(np.mean(hlas[i:i+h]**2)) for i in range(0, len(hlas)-h, h)]); akt = e > 10**(-45/20); m = np.zeros(len(e)+1, bool)
    for l in L: m[max(0, int((l["od"]-.08)*100)):int((l["do"]+.12)*100)] = 1
    q = m.copy(); a = None
    for i in range(len(e)+1):
        x = i < len(e) and akt[i] and not m[i]
        if x and a is None: a = i
        if not x and a is not None:
            if i-a <= nejvic*100 and m[max(0, a-12):i+12].any(): q[max(0, a-12):i+6] = 1
            a = None
    return np.pad(np.repeat(q, h), (0, sr))[:len(hlas)].astype(np.float32)
if __name__ == "__main__":
    sr = 16000; t = np.arange(4*sr)/sr; v = .1*np.sin(2*np.pi*200*t)*((t > 1) & (t < 2.4) | (t > 3)); o = okna([{"od": 1, "do": 2}], v, sr)
    assert o[int(2.35*sr)] == 1 and o[int(3.5*sr)] == 0 and o[int(.5*sr)] == 0  # zbytek řeči pryč, samostatný zvuk zůstává
    x = np.r_[v[int(1.1*sr):int(2.3*sr)], np.zeros(sr)]; assert dojezd(x, sr) < 40 < dojezd(np.r_[x[:sr], x[:sr//5]*np.linspace(1, 0, sr//5), np.zeros(sr)], sr)
    x = np.r_[v[int(1.1*sr):int(1.5*sr)], np.zeros(sr//2), v[int(1.1*sr):int(1.5*sr)]]; assert abs(pauza(x, sr, "Podle místních obyvatel.")-.2) < .03 and pauza(x, sr, "Jo, jasně.") == 0
    z = np.r_[np.zeros(sr), .1*np.sin(np.arange(sr//2)/5)]; assert abs(sila(z, sr)-sila(z[sr:], sr)) < 1  # ticho kolem nesmí měnit výsledek
    x = np.random.default_rng(0).standard_normal(sr)*.1; assert jas(vyrovnej(x, sr, jas(x, sr)+6), sr) > jas(x, sr)+1.5
