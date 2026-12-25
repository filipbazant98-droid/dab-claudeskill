"""Odhad věku postavy z původního hlasu, když se o ní nic nenajde: vek.py <id> [postava [čas záběru ...] ...] → work/<id>/vek.json. Gemini dostane oddělený hlas a z clips/<id>.mp4 i záběry z jejích vět, beze jména, ať nehádá podle toho, že postavu zná. Když při větách není v obraze (vyprávění, záběr na jiného), zadej za jméno vteřiny, kdy vidět je. Samotný hlas nestačí: děti i mladíky v anime hrají dospělí. Bez Gemini zbude hrubý odhad z výšky hlasu. Věk je ten, na který postava zní, ne věk herce."""
import base64, json, os, re, subprocess, sys, numpy as np
def podle_vysky(hz):
    """Jen hrubé pásmo; u anime hrají děti i mladíky dospělé ženy, proto má poslech přednost."""
    return ("muž", 30, 60) if hz < 130 else ("muž", 18, 35) if hz < 180 else ("neurčeno", 14, 50) if hz < 230 else ("žena", 14, 35) if hz < 300 else ("dítě nebo dívka", 6, 18)
def cti(t):
    """Vytáhne z odpovědi JSON a odmítne nesmyslný věk."""
    o = json.loads(re.search(r"\{.*\}", t, re.S)[0]); a, b = int(o["vek_od"]), int(o["vek_do"]); assert 1 <= a <= b <= 110, o; return {**o, "vek_od": a, "vek_do": b}
assert podle_vysky(110)[0] == "muž" and podle_vysky(330)[1] == 6 and cti('```json\n{"vek_od": 15, "vek_do": "18"}\n```')["vek_do"] == 18
def rozdel(a):
    """["Viša", "46", "28", "Táňa"] → {"Viša": [46.0, 28.0], "Táňa": []}"""
    V = {}
    for x in a:
        if re.fullmatch(r"[\d.]+", x): V[k].append(float(x))
        else: k = x; V[k] = []
    return V
assert rozdel(["Viša", "46", "28.5", "Táňa"]) == {"Viša": [46, 28.5], "Táňa": []}
ZADANI = """Dostaneš hlas jedné postavy z animovaného seriálu (japonsky, oddělený od hudby, může mít zbytky ruchu) a případně záběry z chvil, kdy mluví. Na záběru může být i někdo jiný, mluvčího poznej podle toho, kdo se opakuje a ke komu hlas sedí. Neřeš, kdo ji hraje ani o jaký seriál jde. Odhadni věk POSTAVY, ne herce. Přednost má vzhled (postava, obličej, výška proti ostatním), protože děti i mladíky namlouvají dospělí. Vysoký hlas ani křik samy o sobě neznamenají dítě a hluboký hlas neznamená dospělého.
Odpověz jen JSON: {"pohlavi": "muž|žena|chlapec|dívka", "vek_od": číslo, "vek_do": číslo, "jistota": 0-10, "videt": true když je mluvčí na záběrech poznat, "popis": "jedna česká věta pro herce: barva, síla a způsob mluvy"}"""
if __name__ == "__main__" and len(sys.argv) > 1:
    import librosa, parselmouth, soundfile as sf; from poslech import mp3; from gmluv import volej
    w = f"work/{sys.argv[1]}/"; R = json.load(open(w+"repliky.json"))["repliky"]; p = w+"vek.json"; V = json.load(open(p)) if os.path.exists(p) else {}; SR = 24000
    v = librosa.load(w+"sep/orig.wav", sr=SR)[0]-librosa.load(w+"sep/podklad.wav", sr=SR)[0]; os.makedirs(w+"vek", exist_ok=True)
    for k, casy in (rozdel(sys.argv[2:]) or {l["kdo"]: [] for l in R}).items():
        L = [l for l in R if l["kdo"] == k]; assert L, f"{k} ve scénáři není"
        L = sorted(L, key=lambda l: ("nalada" in l, l["od"]-l["do"]))[:6]  # klidné a dlouhé věty první, křik věk zkresluje
        y = np.concatenate([np.r_[v[int(l["od"]*SR):int(l["do"]*SR)], np.zeros(SR//3)] for l in L]); f = f"{w}vek/{k}.wav"; sf.write(f, y/max(1e-6, abs(y).max())*.8, SR)
        h = parselmouth.Sound(y.astype(float), SR).to_pitch_ac(time_step=.01, pitch_floor=75, pitch_ceiling=600).selected_array["frequency"]; h = h[h > 0]; hz = float(np.median(h)) if len(h) else 0; o = None
        Z = []
        for t in casy or [(l["od"]+l["do"])/2 for l in L[:4]] if os.path.exists(f"clips/{sys.argv[1]}.mp4") else []: Z.append({"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", f"clips/{sys.argv[1]}.mp4", "-frames:v", "1", "-vf", "crop=iw:ih*.8:0:0,scale=640:-2", "-f", "mjpeg", "-"], check=True, capture_output=True).stdout).decode()}})  # spodek pryč, titulky by prozradily jméno
        for m in ("gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"):
            try: o = {**cti("".join(x.get("text", "") for x in volej(f"models/{m}:generateContent", {"contents": [{"role": "user", "parts": [{"text": ZADANI}, {"inlineData": {"mimeType": "audio/mp3", "data": mp3(f)}}, *Z]}], "generationConfig": {"temperature": 0}}, 240)["candidates"][0]["content"]["parts"])), "zdroj": m}; break
            except (SystemExit, OSError, ValueError, TypeError, KeyError, AssertionError) as e: print("  ", m, str(e)[:120].replace("\n", " "), flush=True)
        if not o: a = podle_vysky(hz); o = {"pohlavi": a[0], "vek_od": a[1], "vek_do": a[2], "jistota": 1, "popis": "", "zdroj": "jen výška hlasu"}
        if "lite" in o["zdroj"]: o["jistota"] = min(int(o.get("jistota", 0)), 3)  # flash-lite tipl u šestnáctileté dívky chlapce 10-13 a věřil si na 9
        V[k] = {**o, "hz": round(hz), "sekund": round(sum(l["do"]-l["od"] for l in L), 1)}; json.dump(V, open(p, "w"), ensure_ascii=False, indent=1); print(k, V[k], "" if V[k]["jistota"] > 5 else "NEJISTÉ, zeptej se uživatele", flush=True)
