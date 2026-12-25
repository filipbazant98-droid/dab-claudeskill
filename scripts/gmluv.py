"""Gemini zahraje větu: gmluv.py <hlas> "<jak to zahrát>" "<věta>" <ven.wav> [model]. Věta se čte doslova, režie patří jen do stylu; zvuky v <gasp> <sigh> <laugh>. Klíč doplňuje síť prostředí."""
import base64, json, os, subprocess, sys, time, urllib.request, urllib.error
URL = "https://generativelanguage.googleapis.com/v1beta/"
KLIC = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]} if os.environ.get("GEMINI_API_KEY") else {}  # mimo cloud; v cloudu ho doplní síť
def volej(cesta, telo, cekej=100):
    """Přímé volání Gemini; při přetížení zkusí znovu."""
    for pokus in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(URL+cesta, json.dumps(telo).encode(), {"Content-Type": "application/json", **KLIC}), timeout=cekej))
        except urllib.error.HTTPError as e:
            t = e.read().decode()[:600]
            if e.code in (429, 500, 503) and pokus < 2 and "limit: 0" not in t and "per day" not in t: time.sleep(15*(pokus+1)); continue
            raise SystemExit(f"{cesta}: HTTP {e.code} {t}")
def zvuk(o):
    """Najde v odpovědi zvuk, ať je zanořený kdekoli."""
    if isinstance(o, dict):
        if isinstance(o.get("data"), str) and len(o["data"]) > 1000: return base64.b64decode(o["data"])
        o = list(o.values())
    for x in o if isinstance(o, list) else []:
        z = zvuk(x)
        if z: return z
def zahraj(hlas, styl, veta, ven, model="gemini-3.8-flash-tts"):
    if "2.5" in model: o = volej(f"models/{model}:generateContent", {"contents": [{"parts": [{"text": f"{styl} Řekni přesně tohle: {veta}"}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": hlas}}}}})  # starší model nezná styl v anotaci
    else: o = volej("interactions", {"model": model, "input": [{"type": "text", "text": veta, "annotations": [{"type": "speech_metadata", "style": styl}]}], "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": hlas}]}})
    b = zvuk(o)
    if not b: raise SystemExit("bez zvuku "+json.dumps(o)[:500])
    vstup = [] if b[:4] == b"RIFF" else ["-f", "s16le", "-ar", "24000", "-ac", "1"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *vstup, "-i", "-", "-ar", "24000", "-ac", "1", ven], input=b, check=True)
if __name__ == "__main__":
    assert zvuk({"a": [{"data": base64.b64encode(b"x"*900).decode()}]}) == b"x"*900 and zvuk({"data": "kratke"}) is None
    zahraj(*sys.argv[1:]); print("hotovo", sys.argv[4])
