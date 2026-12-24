"""Scénář dílu: sestav.py <id>. work/<id>/preklad.txt + serial.json + nepovinný work/<id>/dil.json → work/<id>/repliky.json. Nic nenamluví; časy pak doladí casuj.py."""
import json, os, sys
def cti(radky, S):
    """Řádky od|do|kdo|nálada|text[|efekt[|hlasitost[|pod]]] na repliky. Věty „pod“ znějí pod cizí řečí a jdou na konec, ať neposunou čísla nahrávek."""
    L = []
    for r in radky:
        if r.startswith("#") or not r.strip(): continue
        od, do, kdo, nal, text, *x = r.rstrip("\n").split("|"); x += ["", "", ""]; n = S.get("nalady", {}).get(f"{kdo}|{nal}")
        assert kdo in S["postavy"], f"neznámá postava {kdo!r}: {r}"; assert n or not nal, f"v serial.json chybí nálada {kdo}|{nal}"; assert float(od) < float(do), r
        L.append({"kdo": kdo, "od": float(od), "do": float(do), "text": text, **({"nalada": n} if n else {}), **({"efekt": x[0]} if x[0] else {}), **({"hlasitost": float(x[1])} if x[1] else {}), **({"pod": 1, "presne": 1} if x[2] else {})})
    A, P = sorted((l for l in L if "pod" not in l), key=lambda l: l["od"]), [l for l in L if "pod" in l]
    for a, b in zip(A, A[1:]+[{"od": 1e9}]):
        if a["do"] > b["od"]: assert a["do"]-b["od"] < .3, ("věty se překrývají", a, b); a["do"] = b["od"]
        a["max"] = round(min(a["do"]+.25, b["od"]), 2)
    for l in P: l["max"] = l["do"]+.15
    return A+P
if __name__ == "__main__":
    s = {"postavy": {"A": {}, "B": {}}, "nalady": {"A|krik": "g-vztek"}}; t = cti(["# x", "3|4|B||Dvě.", "1|3.1|A|krik|Jedna!", "2|5|B||Pod.|televize|-14|pod"], s)
    assert [l["text"] for l in t] == ["Jedna!", "Dvě.", "Pod."] and t[0]["do"] == 3 and t[0]["nalada"] == "g-vztek" and t[2]["hlasitost"] == -14
    S = json.load(open("serial.json")); w = f"work/{sys.argv[1]}/"; D = json.load(open(w+"dil.json")) if os.path.exists(w+"dil.json") else {}; L = cti(open(w+"preklad.txt"), S)
    hl = {k: {"efekt": S["postavy"][k]["efekt"]} if S["postavy"][k].get("efekt") else {} for k in {l["kdo"] for l in L}}
    kr = [{"od": a, "do": b, "kdo": k, "soubor": f} for i, (a, b, k) in enumerate(json.load(open(w+"kriky.json")) if os.path.exists(w+"kriky.json") else []) if os.path.exists(f := os.path.abspath(f"{w}kriky/{i:02}.wav"))]
    for k in kr: assert not any("pod" not in l and l["od"] < k["do"]-.05 and k["od"]+.05 < l["do"] for l in L), ("křik přes repliku", k)
    json.dump({"hlasy": hl, "prostory": D.get("prostory", []), "kriky": kr, "repliky": L}, open(w+"repliky.json", "w"), ensure_ascii=False, indent=1); print(len(L), "replik,", len(kr), "křiků")
    p = "hlasy-postav/postavy.json"; H = json.load(open(p)) if os.path.exists(p) else {}; chybi = sorted({l["kdo"]+("-"+l["nalada"] if "nalada" in l else "") for l in L}-set(H))
    if chybi: print("CHYBÍ HLASY, bez nich se namlouvání zastaví:", ", ".join(chybi))
