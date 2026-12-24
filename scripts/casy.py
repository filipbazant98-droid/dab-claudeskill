"""Úseky řeči v nahrávce (s přesností 10 ms): useky(y, od, do) -> [(začátek, konec), ...]"""
import numpy as np
SR = 48000
def useky(y, od, do, pauza=.14, pod=26):
    h = SR//100; x = y[int(od*SR):int(do*SR)]
    r = np.array([20*np.log10(np.sqrt(np.mean(x[i:i+2*h]**2))+1e-6) for i in range(0, len(x)-2*h, h)])
    on = np.flatnonzero(r > max(np.percentile(r, 97)-pod, -48))
    if not len(on): return []
    s = [[on[0], on[0]]]
    for i in on[1:]:
        if (i-s[-1][1])/100 > pauza: s.append([i, i])
        else: s[-1][1] = i
    return [(round(od+a/100, 2), round(od+b/100+.02, 2)) for a, b in s if b-a >= 5]
if __name__ == "__main__":
    t = np.zeros(SR*3, np.float32); t[SR//2:SR] = .1; t[int(1.5*SR):2*SR] = .1
    u = useky(t, 0, 3); assert len(u) == 2 and abs(u[0][0]-.5) < .03 and abs(u[1][1]-2) < .03, u
