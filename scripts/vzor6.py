"""Živý hlas postavy: Gemini zahraje 6 až 10 vět v jednom kuse a ostatní modely pak mluví podle nich. vzor6.py [postava | postava-g-nálada | postava-g (všechny nálady) ...]. Základ je v serial.json ve "vzory6", nálady mají stejný hlas i stejné věty, mění se jen hra. Výsledek ukazky-hlasu/<jméno>-g6.wav, po schválení uloz-hlas <jméno> g6. Jeden dotaz na nahrávku, syrová zůstává v gemini/vzor6/."""
import json, os, subprocess, sys
from gmluv import zahraj
from vzory_emoci import C
M = ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-2.5-flash-preview-tts"); J = "Nálada po celou dobu jediná: "
NALADY = {"vztek": "opravdový vztek a zvýšený hlas, ale ne ječení.",
    "agrese": "útočná výhrůžka, mluví přes zuby, tvrdě a zblízka, každou chvíli by se popral.",
    "smutek": "smutek, má knedlík v krku a drží pláč, mluví tišeji a pomaleji.",
    "strach": "strach, zrychlený dech, hlas se mu chvěje, chce rychle pryč.",
    "lek": "ohromený údiv, nevěří vlastním očím.",
    "radost": "upřímná radost, v hlase je slyšet úsměv.",
    "krik": "křik z plných plic přes celou ulici, ze všech sil.",
    "slabe": "zranění a vyčerpání, hlas jde z posledních sil, tiše, ale srozumitelně.",
    "sepot": "naléhavý šepot, nikdo cizí ho nesmí slyšet.",
    "ironie": "suchá ironie, otráveně si dobírá toho druhého."}
def zadani(k, S):
    """Zadání nahrávky; <postava>-g-<nálada> bez vlastního zápisu převezme hlas, věty i rychlost základu. Další nálady přidá serial.json v "nalady_hry"."""
    V = S.get("vzory6", {})
    R = " "+S["rezie"][k] if k in S.get("rezie", {}) else ""  # přesný pokyn podle originálu, viz rezie.py
    if k in V: return {**V[k], "styl": V[k]["styl"]+R}
    p, n = k.rsplit("-g-", 1); v = V[p]; assert J in v["styl"], f"{p}: styl má končit „{J}…“"
    return {**v, "styl": v["styl"].split(J)[0]+"Hlas, věk i barva zůstávají přesně stejné jako v klidu, mění se jen hra. "+J+{**NALADY, **S.get("nalady_hry", {})}[n]+R}
def modely(v): return [v["model"]] if "model" in v else M  # týž hlas zní u každého modelu jinak, schválený se proto dá připnout
assert modely({}) == M and modely({"model": "x"}) == ["x"]
def rozepis(a, S): return [x for k in a for x in ([k+"-"+n for n in {**NALADY, **S.get("nalady_hry", {})}] if k.endswith("-g") else [k])]
def rychlost(v):
    """Rychlejší přehrání omladí hlas a zvýší ho bez kovového zvuku; víc než o pětinu už zní nepřirozeně."""
    r = float(v.get("rychlost", 1)); assert .85 <= r <= 1.2, f"rychlost {r} je mimo 0.85-1.2"; return r
assert rychlost({}) == 1 and rychlost({"rychlost": 1.06}) == 1.06
_S = {"vzory6": {"A": {"hlas": "X", "styl": "Kluk. "+J+"klid.", "text": "Ahoj."}}}; _z = zadani("A-g-vztek", _S); assert zadani("A-g-vztek", {**_S, "rezie": {"A-g-vztek": "Tiše."}})["styl"] == _z["styl"]+" Tiše."
assert _z["hlas"] == "X" and _z["text"] == "Ahoj." and "vztek" in _z["styl"] and "klid." not in _z["styl"] and len(rozepis(["A", "A-g"], _S)) == 1+len(NALADY)
if __name__ == "__main__":
    S = json.load(open("serial.json")); os.makedirs("gemini/vzor6", exist_ok=True); os.makedirs("ukazky-hlasu", exist_ok=True); chybi = []; p = "gemini/vzor6/modely.json"; K = json.load(open(p)) if os.path.exists(p) else {}
    for k in rozepis(sys.argv[1:] or S.get("vzory6", {}), S):
        v = zadani(k, S); r = rychlost(v); z = f"gemini/vzor6/{k}.wav"; prvni = K.get(k.rsplit("-g-", 1)[0])  # stejný hlas zní u každého modelu trochu jinak, nálady proto nejdřív zkusí model základu
        for m in () if os.path.exists(z) else sorted(modely(v), key=lambda x: x != prvni):
            try: zahraj(v["hlas"], C+"Hraje, nečte. Věty jdou v jednom kuse, mezi nimi krátká pauza, pořád stejný hlas. "+v["styl"], v["text"], z, m); K[k] = m; json.dump(K, open(p, "w"), ensure_ascii=False, indent=1); break
            except SystemExit as e: print(k, m, str(e)[-260:].replace("\n", " "), flush=True)
        if not os.path.exists(z): chybi.append(k); continue
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", z, "-af", f"aresample=24000,asetrate={round(24000*r)},aresample=24000", f"ukazky-hlasu/{k}-g6.wav"], check=True); print("k poslechu:", f"ukazky-hlasu/{k}-g6.wav", K.get(k, ""), flush=True)
    if chybi: raise SystemExit("bez nahrávky: "+", ".join(chybi))
