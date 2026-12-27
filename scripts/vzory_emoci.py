"""Předlohy emocí ze serial.json: vzory_emoci.py zahraj [jméno ...] nechá Gemini zahrát větu do gemini/vzory/ a připraví úkoly pro prevod.py; vzory_emoci.py uloz přidá převlečené hlasy k postavám jako <postava>-g-<emoce>. Hotové přeskočí, denní limit je malý."""
import json, os, sys
from gmluv import zahraj
CESKY = "Rodilý český dabér z Prahy, čistá česká výslovnost, přízvuk vždy na první slabice, bez cizího přízvuku. Každé slovo zřetelné. "
C = CESKY+"Žádné vzdechy ani chrčení. "  # pro jednotlivé věty; ve vzorech hlasu (vzor6.py) jsou nádechy naopak žádoucí
D = os.path.abspath("gemini/vzory")+"/"; H = os.path.abspath("hlasy-postav")+"/"
if __name__ == "__main__":
    V = json.load(open("serial.json"))["emoce"]; os.makedirs(D, exist_ok=True)
    if sys.argv[1] == "uloz":
        import librosa, soundfile as sf; J = json.load(open(H+"postavy.json"))
        for n, v in V.items():
            if not os.path.exists(f"{D}{n}-prevlecena.wav"): continue
            k, e = n.rsplit("-", 1); g = f"{k}-g-{e}"; sf.write(f"{H}{g}.wav", librosa.effects.trim(librosa.load(f"{D}{n}-prevlecena.wav", sr=24000)[0], top_db=45)[0], 24000); J[g] = {"soubor": g+".wav", "text_nahravky": v["text"]}; print("hlas uložen:", g)
        json.dump(J, open(H+"postavy.json", "w"), ensure_ascii=False, indent=1); sys.exit()
    for n in sys.argv[2:] or V:
        if os.path.exists(D+n+".wav"): print(n, "už je"); continue
        for m in ("gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts", "gemini-2.5-flash-preview-tts"):
            try: zahraj(V[n]["hlas"], C+V[n]["styl"], V[n]["text"], D+n+".wav", m); print(n, "ok", m, flush=True); break
            except SystemExit as e: print(n, m, str(e)[-260:].replace("\n", " "), flush=True)
    U = [{"z": f"{D}{n}.wav", "hlas": [f"{H}{n.rsplit('-', 1)[0]}.wav"], "ven": f"{D}{n}-prevlecena.wav", "pul": v.get("pul", 0)} for n, v in V.items() if os.path.exists(f"{D}{n}.wav") and not os.path.exists(f"{D}{n}-prevlecena.wav")]
    json.dump(U, open("ukoly-vzory.json", "w"), ensure_ascii=False); print(len(U), "vzorů k převlečení")
