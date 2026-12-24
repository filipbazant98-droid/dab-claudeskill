"""Výška hlasu v čase."""
import numpy as np, parselmouth
def _f0(y, sr):
    p = parselmouth.Sound(np.asarray(y, float), sr).to_pitch_ac(time_step=.01, pitch_floor=75, pitch_ceiling=650)
    f = p.selected_array["frequency"]; on = f > 0
    if on.sum() < 8: return None
    s = 12*np.log2(f[on]/100); m = np.median(s); ok = abs(s-m) < 11  # skoky o oktávu pryč
    t = p.xs()[on][ok]; s = np.convolve(np.pad(s[ok], 2, "edge"), np.ones(5)/5, "valid")
    return t, s, float(np.median(s))
