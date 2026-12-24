"""Gemini poslouchá a hodnotí: poslech.py <video/zvuk> [od do] [model]. Klíč doplňuje síť prostředí, v kódu není. Věty bere z REPLIKY=work/<id>/repliky.json, když je zadané."""
import base64, json, os, subprocess, sys
from gmluv import volej
def mp3(cesta, od=None, do=None):
    a = ["ffmpeg", "-v", "error"]+(["-ss", str(od), "-to", str(do)] if od is not None else [])+["-i", cesta, "-vn", "-ac", "1", "-b:a", "96k", "-f", "mp3", "-"]
    return base64.b64encode(subprocess.run(a, check=True, capture_output=True).stdout).decode()
def zeptej(text, zvuky, model="gemini-3.6-flash", teplota=.2):
    c = [{"text": text}]
    for n, z in zvuky: c += [{"text": n}, {"inlineData": {"mimeType": "audio/mp3", "data": z}}]
    o = volej(f"models/{model}:generateContent", {"contents": [{"role": "user", "parts": c}], "generationConfig": {"temperature": teplota}}, 240)
    return "".join(p.get("text", "") for p in o["candidates"][0]["content"]["parts"])
ZADANI = """Jsi režisér českého dabingu anime. Poslechni si celý zvuk a buď přísný a konkrétní. Hodnoť jen to, co opravdu slyšíš, nic nedomýšlej; když si nejsi jistý, napiš to.
Projdi věty podle seznamu a u každé, která má problém, uveď: číslo, co je špatně (výslovnost, intonace, emoce, umělost, useknutí, hlasitost, prostor, prosvítající japonština) a konkrétní návrh. Pak pořadí pěti nejhorších vět a celkovou známku přirozenosti 1 až 10 (10 = profesionální dabing). Česky, stručně."""
if __name__ == "__main__":
    a = sys.argv[1:]; od, do = (float(a[1]), float(a[2])) if len(a) > 2 else (None, None); L = ""
    if "REPLIKY" in os.environ: L = "\nVěty (číslo, začátek, postava, text):\n"+"\n".join(f'{i}. {l["od"]-(od or 0):.1f}s {l["kdo"]}: {l["text"]}' for i, l in enumerate(json.load(open(os.environ["REPLIKY"]))["repliky"]) if od is None or od <= l["od"] < do)
    print(zeptej(ZADANI+L, [("Zvuk:", mp3(a[0], od, do))], a[3] if len(a) > 3 else "gemini-3.6-flash"))
