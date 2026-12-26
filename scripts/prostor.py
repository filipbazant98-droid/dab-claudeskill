"""Ozvěna podle originálu: prostor.py <id>. V každém prostředí z work/<id>/dil.json změří, jak dlouho doznívá původní řeč, a našim větám dá takovou sílu dozvuku, aby doznívaly stejně. Zapíše ji jako třetí údaj k "prostory".
Stejně pojmenovaná prostředí se měří dohromady. shortcut: tvar dozvuku je vždy jako v pokoji, mění se jen síla; velká hala nebo jeskyně by potřebovala i delší dobu."""
import glob, json, sys
import librosa, numpy as np
from efekt_original import dozvuk
from mistr import odraz
SR = 24000; SILY = (0, .02, .04, .06, .08, .1, .13, .16, .2, .25, .3)
def krivka(suche):
    """Doba doznívání suchých vět po přidání každé síly dozvuku."""
    return [dozvuk([y+odraz(y, SR, s) for y in suche], SR)[0] for s in SILY]
def sila_pro(cil, K):
    """Síla, se kterou věty doznívají jako originál; do 10 % nad suchým hlasem jde o suchou nahrávku."""
    return 0 if not cil > 1.1*K[0] else SILY[int(np.argmin([abs(k-cil) for k in K]))]
if __name__ == "__main__":
    w = f"work/{sys.argv[1]}/"; D, J = (json.load(open(w+f)) for f in ("dil.json", "repliky.json")); P = [x[:2] for x in D["prostory"]]
    if P[0][0] > 0: P.insert(0, [0, "pokoj"])
    N = sorted(glob.glob(w+"omni/*.wav")); N = N[::max(1, len(N)//25)]; assert len(N) >= 5, "nejdřív namluv aspoň pět vět"
    suche = [np.pad(librosa.effects.trim(librosa.load(f, sr=SR)[0], top_db=55)[0], (0, SR//2)) for f in N]; K = krivka(suche)
    zkus = dozvuk([y+odraz(y, SR, .1) for y in suche], SR)[0]; assert .06 <= sila_pro(zkus, K) <= .16 and sila_pro(K[0], K) == 0  # zkouška na dozvuku známé síly
    hlas = librosa.load(w+"sep/orig.wav", sr=SR)[0]-librosa.load(w+"sep/podklad.wav", sr=SR)[0]; S = {}
    for l in J["repliky"]:
        if not l.get("efekt"): S.setdefault(next(p for t, p in reversed(P) if l["od"] >= t), []).append(hlas[int(l["od"]*SR):int((l["do"]+.1)*SR)])
    V = {}
    for p, x in S.items():
        d = dozvuk(x, SR)[0]; V[p] = sila_pro(d, K); print(f"{p}: vět {len(x)}, originál doznívá {d:.2f} s, suchý hlas {K[0]:.2f} s, síla {V[p]}", "(málo vět, ověř poslechem)" if len(x) < 5 else "")
    D["prostory"] = J["prostory"] = [[t, p, V.get(p, 0)] for t, p in P]
    json.dump(D, open(w+"dil.json", "w"), ensure_ascii=False); json.dump(J, open(w+"repliky.json", "w"), ensure_ascii=False, indent=1)
