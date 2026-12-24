"""Najde nahrávky, kde na konci zůstalo pomocné slovo „Dobře“: ocasy.py soubor.wav ... (text ve vedlejším argumentu není potřeba, vypíše poslední slova přepisu)."""
import sys, librosa
from faster_whisper import WhisperModel
if __name__ == "__main__":
    w = WhisperModel("small", compute_type="int8", cpu_threads=1)
    for f in sys.argv[1:]:
        t = " ".join(x.text for x in w.transcribe(librosa.load(f, sr=16000)[0], language="cs", temperature=0, max_new_tokens=200)[0]).strip()
        print(("DOBRE " if "dob" in t.lower().split(" ")[-1][:4] else "ok    ")+f.split("/")[-1], "|", t, flush=True)
