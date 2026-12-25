"""Najde nahrávky, kde na konci zůstalo pomocné slovo „Dobře“ (DOBRE) nesedí poslední slovo (KONEC?) nebo se něco opakuje (NAVÍC): ocasy.py work/<id>/omni/05.wav ... Text vezme z work/<id>/repliky.json."""
import json, os, sys, librosa
from difflib import SequenceMatcher
from faster_whisper import WhisperModel
from namluv_klid import je_ocas, _holy_slova, vyslov
def stav(prepis, text):
    a, b = _holy_slova(prepis), _holy_slova(text)
    return "DOBRE " if je_ocas(prepis, text) else "NAVÍC " if len("".join(a)) > 1.4*len("".join(b))+2 else "KONEC?" if not a or not b or SequenceMatcher(None, "".join(a)[-8:], "".join(b)[-8:]).ratio() < .6 else "ok    "
assert [stav(*x)[:2] for x in (("a šiny gamy. Drobt.", "A šinigami."), ("oči hnedé, student.", "Oči hnědé. Student..."), ("ani člověka, co by", "ani člověka, co by sám zlomil."), ("Tak dobře.", "Tak dobře."), ("a šiní gamy, a šiní gamy.", "...a šinigami."))] == ["DO", "ok", "KO", "ok", "NA"]
if __name__ == "__main__":
    w = WhisperModel("small", compute_type="int8", cpu_threads=1); R = {}
    for f in sys.argv[1:]:
        s = os.path.dirname(os.path.dirname(os.path.abspath(f)))+"/repliky.json"; R.setdefault(s, json.load(open(s))["repliky"]); c = R[s][int(os.path.basename(f).split(".")[0].split("_")[0])]["text"]
        t = " ".join(x.text for x in w.transcribe(librosa.load(f, sr=16000)[0], language="cs", temperature=0, max_new_tokens=200)[0]).strip()
        print(stav(t, vyslov(c)), f.split("/")[-1], "|", t, "|", c, flush=True)
