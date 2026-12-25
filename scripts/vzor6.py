"""Živý hlas postavy: Gemini zahraje šest vět v jednom kuse a OmniVoice pak podle nich mluví klidné věty. vzor6.py [postava ...]. Zadání je v serial.json ve "vzory6", výsledek ukazky-hlasu/<postava>-g6.wav, po schválení uloz-hlas <postava> g6. Jeden dotaz na postavu, syrová nahrávka zůstává v gemini/vzor6/."""
import json, os, subprocess, sys
from gmluv import zahraj
from vzory_emoci import C
def rychlost(v):
    """Rychlejší přehrání omladí hlas a zvýší ho bez kovového zvuku; víc než o pětinu už zní nepřirozeně."""
    r = float(v.get("rychlost", 1)); assert .85 <= r <= 1.2, f"rychlost {r} je mimo 0.85-1.2"; return r
assert rychlost({}) == 1 and rychlost({"rychlost": 1.06}) == 1.06
if __name__ == "__main__":
    V = json.load(open("serial.json")).get("vzory6", {}); os.makedirs("gemini/vzor6", exist_ok=True); os.makedirs("ukazky-hlasu", exist_ok=True); chybi = []
    for k in sys.argv[1:] or V:
        v = V[k]; r = rychlost(v); z = f"gemini/vzor6/{k}.wav"
        for m in () if os.path.exists(z) else ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-2.5-flash-preview-tts"):
            try: zahraj(v["hlas"], C+"Hraje, nečte. Věty jdou v jednom kuse, mezi nimi krátká pauza, pořád stejný hlas. "+v["styl"], v["text"], z, m); break
            except SystemExit as e: print(k, m, str(e)[-260:].replace("\n", " "), flush=True)
        if not os.path.exists(z): chybi.append(k); continue
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", z, "-af", f"aresample=24000,asetrate={round(24000*r)},aresample=24000", f"ukazky-hlasu/{k}-g6.wav"], check=True); print("k poslechu:", f"ukazky-hlasu/{k}-g6.wav", flush=True)
    if chybi: raise SystemExit("bez nahrávky: "+", ".join(chybi))
