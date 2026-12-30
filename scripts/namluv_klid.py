"""Hodnocení namluvené věty, společné pro namluv.py a kandidati.py."""
import difflib, json, math, os, re, sys, unicodedata, librosa, numpy as np
from faster_whisper import WhisperModel
from melodie import _f0
from mistr import dojezd, pauza
def nacti():
    """OmniVoice s jazykovou částí v bfloat16: na procesoru s AMX 2,5x rychlejší než float32. Zvukový dekodér bfloat16 neumí, zůstává ve float32."""
    import torch; from omnivoice import OmniVoice
    if torch.cuda.is_available(): return OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cuda:0", dtype=torch.float16)
    m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu", dtype=torch.float32); b = torch.bfloat16
    if "amx_bf16" not in open("/proc/cpuinfo").read(): return m  # bez AMX se bfloat16 jen napodobuje: věta trvala 7 minut místo půl
    m.llm.to(b); m.audio_heads.to(b)
    m.llm.register_forward_pre_hook(lambda _, a, k: (a, {**k, "inputs_embeds": k["inputs_embeds"].to(b)}), with_kwargs=True); return m
def klid(y, stred, d, text, vzor=None, zivy=False):
    """Trest za neklidnou větu: daleko od běžné výšky postavy, velký rozkmit, nedořečený konec, jiná délka. Menší je lepší.
    vzor: změřený projev z jiného podání téže věty, má přednost před obecnými pravidly.
    zivy: hlas je zahraný vzor (vzor6.py), velký rozkmit je u něj žádoucí a plochý pokus špatný."""
    t = librosa.effects.trim(y, top_db=38)[0]; f = _f0(t, 24000) if len(t) > 4800 else None
    if not f: return 99., {}
    s, m = f[1], f[2]; roz = np.percentile(s, 90)-np.percentile(s, 10); kon = np.mean(s[-8:])-m; r = len(t)/24000/d
    volno, malo = (14, 7) if "!" in text else (10, 5)  # pod "malo" to zní jako předčítání, v originále herci kolísají o 5 až 12
    if zivy: volno, malo = 18, 8  # poslechem vyhrál pokus s rozkmitem 14
    delka = math.log(r)/.08 if r > 1 else -math.log(r)/(.25 if d < 1.6 else .08)  # krátké zvolání smí být kratší, delší než záběr ne
    if vzor and d > .9: volno, malo = min(14, vzor["rozkmit"]+3), max(4, min(9, vzor["rozkmit"]-3))
    konec = max(0, abs(kon-vzor["konec"])-3)/2 if vzor and "konec" in vzor and not (text.endswith("?") and vzor["konec"] < 0) else max(0, 3-kon)/1.5 if text.endswith(("?", "?!")) else 0 if text.endswith("...") else max(0, kon+5)/2
    # otázka má na konci stoupnout, oznámení klesnout
    trest = max(m-stred, (stred-m)/1.5) + max(0, roz-volno)/2 + (max(0, malo-roz)/1.5 if d > .9 else 0) + delka + konec  # nahoru přísněji, výš to zní jako fistule
    return float(trest), {"trest": round(float(trest), 1), "od středu": round(m-stred, 1), "rozkmit": round(float(roz), 1), "konec": round(float(kon), 1), "délka": round(r, 2)}
VYSLOVNOST = json.load(open("serial.json")).get("vyslovnost", {}) if os.path.exists("serial.json") else {}  # psaná podoba zůstává ve scénáři, takhle to dostane model
def vyslov(t):
    for a, b in VYSLOVNOST.items(): t = t.replace(a, b)
    return t
REZERVA = .35  # s navíc: když má model délku natěsno, usekne poslední slabiku
CISTE = dict(num_step=32, class_temperature=.5, postprocess_output=False, pad_duration=0., fade_duration=0.)  # bez doběhu, ten by useknutý konec zamaskoval
OCAS = " Dobře."
KRATKY_KONEC = re.compile(r"[,.…?!–] *\w+\W*$")  # poslední slovo za pauzou („…, co?“) vypadá jako přívažek a přepis ho občas neslyší
def mluv(m, text, pr, d, **kw):
    """Větu řekne se slovem navíc a to odstřihne: model řeč dotáhne až na konec okna a poslední slabiku utne, takhle utne ocas."""
    y = m.generate(text=text+OCAS, voice_clone_prompt=pr, language="cs", duration=d+REZERVA+.8, **{**CISTE, **kw})[0]
    y = bez_ocasu(librosa.effects.trim(y, top_db=38)[0]); z = y if KRATKY_KONEC.search(text) else uklid(y, 1.2)
    return z if len(z) == len(y) or srozumitelnost(z, text) >= srozumitelnost(y, text) else y
def je_ocas(prepis, text=""):
    """Končí přepis pomocným slovem „dobře“, které v textu není?"""
    p = lambda t: difflib.SequenceMatcher(None, (_holy_slova(t) or [""])[-1], "dobre").ratio() >= .6 or (_holy_slova(t) or [""])[-1][:3] == "dob"; return p(prepis) and not p(text)  # přepis slyší i „drobt“
def _holy_slova(t): return re.sub("[^a-z ]", " ", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()).split()
def bez_ocasu(y):
    """Najde pomocné „dobře“ přepisem a řízne v nejtišším místě před ním. Když tam ticho není, nechá ho být a větu vyřadí srozumitelnost()."""
    srozumitelnost(np.zeros(24000), "a"); W = [x for q in _w.transcribe(librosa.resample(y, orig_sr=24000, target_sr=16000), language="cs", temperature=0, word_timestamps=True)[0] for x in q.words]
    if len(W) < 2 or not je_ocas(W[-1].word): return y
    a, b = int((W[-2].end-.03)*24000), int((W[-1].start+W[-1].end)/2*24000)  # ne už od půlky slova: ticho uvnitř „t“ by z „cesty“ udělalo „ces“
    e = np.convolve(y**2, np.ones(480)/480, "same"); c = a+int(np.argmin(e[a:b])) if b > a else 0
    if not c or e[c] > e.max()*10**(-2): return y
    z = y[:c].copy(); z[-240:] *= np.linspace(1, 0, 240); return z
def dozneni(y):
    """Hladina posledních 60 ms proti nejhlasitějšímu místu (dB). Dořečená věta končí tichem, useknutá skoro naplno."""
    e = lambda x: 20*np.log10(np.sqrt(np.mean(x**2))+1e-6)
    return e(y[-1440:])-max(e(y[a:a+480]) for a in range(0, max(1, len(y)-480), 240))
def uklid(y, nejvic=.6):
    """Odstřihne zvuk, který model přidá po dořečené větě: krátký úsek za posledním tichem (aspoň 80 ms). Slova v něm nejsou, ověřuje volající přepisem."""
    h = 480; e = np.array([np.sqrt(np.mean(y[i:i+h]**2)) for i in range(0, len(y)-h+1, h)]); t = e < e.max()*10**(-45/20)
    if len(t) < 8: return y
    k = b = np.flatnonzero(~t)[-1]  # za přívažkem může být ještě ticho
    while b > 0 and not t[b]: b -= 1
    a = b
    while a > 0 and t[a]: a -= 1
    return y[:(b+1)*h] if b-a >= 4 and a > 5 and (k-b)*h/24000 <= nejvic else y
_w = None
def _holy(t): return re.sub("[^a-z]", "", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode())
def srozumitelnost(y, text):
    """Shoda přepisu s textem 0-1; pozná polknuté věty a nesmyslná slova, která výška neodhalí."""
    global _w
    _w = _w or WhisperModel("small", compute_type="int8", cpu_threads=4)
    t = "".join(q.text for q in _w.transcribe(librosa.resample(np.asarray(y, np.float32), orig_sr=24000, target_sr=16000), language="cs", temperature=0, max_new_tokens=200)[0])
    if je_ocas(t, text): return 0.  # neodstřižené „Dobře“; samotná shoda ho v delší větě nepozná
    return difflib.SequenceMatcher(None, _holy(text), _holy(t)).ratio()
def znamka(y, stred, d, text, vzor=None, zivy=False):
    """Celková známka pokusu (menší je lepší) a z čeho se skládá."""
    q = klid(y, stred, d, text, vzor, zivy); c = srozumitelnost(y, text) if q[1] else 0
    u = dozneni(y); z = dojezd(y, 24000); p = pauza(y, 24000, text); return q[0]+8*(1-c)+5*((1-c)*len(text) > 4)+20*(u > -35)+6*(z < 40)+10*p+50*(c == 0), {**q[1], "rozumět": round(c, 2), "konec dB": round(float(u)), "dojezd": z, "pauza": round(p, 2)}
if __name__ == "__main__":
    assert KRATKY_KONEC.search("Chtěl jsem po vás hodně, co?") and not KRATKY_KONEC.search("dojdeme do země zaslíbené!")
    veta = lambda r: np.sin(np.cumsum(2*np.pi*220*2**(r/24*np.sin(np.arange(48000)/6000))/24000)); z_ = lambda r, ziv: klid(veta(r), 12*np.log2(2.2), 2, "Věta...", zivy=ziv)[0]; assert z_(14, True) < z_(2, True) and z_(14, True) < z_(14, False)  # živý vzor chce melodii
    s = np.sin(np.arange(24000)/20); assert dozneni(s) > -5 and dozneni(np.r_[s, np.zeros(2400)]) < -60
    v = np.r_[s, np.zeros(4800), s[:4800]]; assert len(uklid(v)) <= 28800 and len(uklid(np.r_[v, np.zeros(2400)])) <= 28800 and len(uklid(s)) == len(s) and len(uklid(np.r_[s, np.zeros(480), s[:4800]])) == 29280  # přívažek pryč, souvislá řeč a krátká mezera zůstávají
    assert je_ocas("Podle svědků dobře.", "Podle svědků") and not je_ocas("Tak dobře.", "Tak dobře.") and not je_ocas("", "a") and je_ocas("a šiny gamy. Drobt.", "A šinigami.")
    VYSLOVNOST.update({"Joe": "Džou"}); assert vyslov("Ahoj Joe") == "Ahoj Džou"
