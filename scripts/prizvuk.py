"""Hlídá cizí přízvuk u vzorů hlasu, jinak se přenese do každé věty: prizvuk.py <nahrávka.wav> ... Text bere ze "vzory6" podle jména souboru (<postava>-g6.wav), u nahrávek z herec.py z jejich .json. Měří, jak rozumí Whisper, a nechá Gemini poslechnout konkrétní chyby. Je to síto, rozhoduje sluch uživatele."""
import difflib, json, os, re, sys, librosa
from concurrent.futures import ThreadPoolExecutor
def slova(t): return re.sub(r"[^\w ]", " ", t.lower()).split()
def shoda(a, b):
    """Podíl slov, která přepis slyšel správně, a slova, která slyšel jinak."""
    a, b = slova(a), slova(b); m = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum(x.size for x in m.get_matching_blocks())/max(1, len(a)), [(" ".join(a[i:j]), " ".join(b[k:l])) for t, i, j, k, l in m.get_opcodes() if t != "equal"]
assert shoda("Dám si čaj.", "dám si čaj") == (1, []) and shoda("dám si čaj", "dám si caj")[1] == [("čaj", "caj")]
ZADANI = """Jsi rodilý Čech a fonetik. Poslechni si nahrávku českého dabéra a hledej JEN cizí přízvuk (americký, anglický, ruský, polský). Sleduj: přízvuk na první slabice, délky samohlásek, ř, ch, h, r (české kmitavé, ne americké), nepřidechnuté p t k, čisté a e o bez dvojhlásek, měkké ď ť ň, melodii věty. Nic si nevymýšlej, uveď jen to, co opravdu slyšíš.
Text: %s
Odpověz přesně ve tvaru JSON: {"rodily": 0-10, "chyby": [{"slovo": "...", "co": "..."}]} kde 10 = nerozeznatelné od rodilého Čecha."""
if __name__ == "__main__":
    from faster_whisper import WhisperModel; from poslech import mp3, zeptej; from vzor6 import zadani
    S = json.load(open("serial.json")); w = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", compute_type="int8", cpu_threads=4)
    def text(f): p = f[:-3]+"json"; return " ".join(json.load(open(p))) if os.path.exists(p) else zadani(re.sub(r"(-g6)?(\.\d+)?\.wav$", "", os.path.basename(f)), S)["text"]
    for f in sys.argv[1:]:
        s, i = w.transcribe(librosa.load(f, sr=16000)[0], language=None, temperature=0); p, jinak = shoda(text(f), " ".join(x.text for x in s)); print(f"{f}: jazyk {i.language} {i.language_probability:.2f}, správně slov {p:.0%}, jinak: {jinak}", flush=True)
    def poslech(f):
        for m in ("gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"):
            try: return f"{f} {m} "+re.sub(r"\s+", " ", zeptej(ZADANI % text(f), [("Nahrávka:", mp3(f))], m, 0))
            except (SystemExit, OSError) as e: ch = str(e)[:160].replace("\n", " ")
        return f"{f} poslech nejde: {ch}"
    with ThreadPoolExecutor(3) as t:
        for r in t.map(poslech, sys.argv[1:]): print(r, flush=True)
