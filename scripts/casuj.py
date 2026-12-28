"""Doladí časy replik podle skutečné řeči v originálu: casuj.py <id>. Titulkové časy bývají o pár desetin vedle; repliky s "presne" nechává."""
import json, sys, librosa, numpy as np
from casy import useky, SR
def dolad(l, u, z, k):
    """Nové (od, do) podle úseků řeči v okně z–k, nebo původní: když by se posunuly nevěrohodně, nebo řeč sahá až na kraj okna (tam mluví soused)."""
    if not u: return l["od"], l["do"]
    a, b = u[0][0], u[-1][1]; d = l["do"]-l["od"]
    return (a if a > z+.03 and abs(a-l["od"]) < .45 else l["od"]), (b if b < k-.03 and abs(b-l["do"]) < .6 and b-a > .5*d else l["do"])
def predstih(L, U):
    """O kolik vteřin titulky celého dílu předbíhají řeč (nebo se opožďují): posun, při kterém se nejlíp kryjí."""
    n = int(max([l["do"] for l in L]+[b for _, b in U])*50)+100; t, r = np.zeros(n), np.zeros(n)
    for l in L: t[int(l["od"]*50):int(l["do"]*50)] = 1
    for a, b in U: r[int(a*50):int(b*50)] = 1
    k = [np.dot(np.roll(t, x)-t.mean(), r-r.mean()) for x in range(-75, 76)]; return (int(np.argmax(k))-75)/50
if __name__ == "__main__":
    _l = [{"od": x, "do": x+1.5} for x in (2, 5, 9, 14)]; assert abs(predstih(_l, [(l["od"]+.7, l["do"]+.7) for l in _l])-.7) < .03 and predstih(_l, [(l["od"], l["do"]) for l in _l]) == 0
    assert dolad({"od": 1, "do": 3}, [(1.2, 2), (2.2, 2.9)], .7, 3.3) == (1.2, 2.9) and dolad({"od": 1, "do": 3}, [], .7, 3.3) == (1, 3) and dolad({"od": 1, "do": 3}, [(2, 2.2)], .7, 3.3) == (1, 3) and dolad({"od": 1, "do": 3}, [(.7, 3.29)], .7, 3.3) == (1, 3)
    w = f"work/{sys.argv[1]}/"; J = json.load(open(w+"repliky.json")); L = [l for l in J["repliky"] if "pod" not in l]; v = librosa.load(w+"sep/orig.wav", sr=SR)[0]-librosa.load(w+"sep/podklad.wav", sr=SR)[0]
    p = predstih(L, [u for a in range(0, len(v)//SR, 10) for u in useky(v, a, a+10)]) if len(L) >= 20 and not J.get("posunuto") else 0
    if abs(p) >= .2:  # titulky dělané na čtení začínají dřív, než se otevře pusa, a dolad tak velký rozdíl schválně nechává být
        print(f"titulky jsou vedle o {p:+.2f} s, posouvám celý díl")
        for l in J["repliky"]:
            if "presne" not in l: l["od"], l["do"] = max(0, round(l["od"]+p, 2)), round(l["do"]+p, 2)
    J["posunuto"] = J.get("posunuto", 0) or p
    okno = [(max(l["od"]-.3, L[i-1]["do"] if i else 0), min(l["do"]+.3, L[i+1]["od"] if i+1 < len(L) else 1e9)) for i, l in enumerate(L)]
    N = [(l["od"], l["do"]) if "presne" in l else dolad(l, useky(v, *o), *o) for l, o in zip(L, okno)]
    N = [(a, min(b, n[0])) for (a, b), n in zip(N, N[1:]+[(1e9, 0)])]  # v mezeře mezi replikami má přednost začátek té další
    ticho = [l["text"] for i, l in enumerate(L) if not useky(v, l["od"], l["do"])]; print("bez řeči v originálu (nápisy, nebo chyba v čase):", ticho)
    print("posunuto o víc než 0,2 s:", sum(abs(a-l["od"]) > .2 or abs(b-l["do"]) > .2 for (a, b), l in zip(N, L)), "z", len(L))
    for (a, b), l in zip(N, L): l["od"], l["do"] = round(float(a), 2), round(float(b), 2)
    for a, b in zip(L, L[1:]+[{"od": 1e9}]): a["max"] = round(max(a["do"], min(a["do"]+.25, b["od"])), 2); assert a["do"] <= b["od"]+.01, a
    json.dump(J, open(w+"repliky.json", "w"), ensure_ascii=False, indent=1)
