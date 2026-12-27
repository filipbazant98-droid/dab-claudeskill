"""Režie nálad podle originálu: rezie.py <id> <Postava-g-nálada> ... | rezie.py <id> kontrola <Postava-g-nálada> ...
Gemini dostane původní nahrávky vět s tou náladou, schválený klidný hlas naší postavy a naše přání a napíše přesný pokyn herci. Uloží ho do serial.json do "rezie", vzor6.py ho použije.
"kontrola" jí po nahrání vzoru pustí všechny tři zvuky: je to pořád tentýž člověk a hraje jako originál?"""
import json, os, sys
import librosa, numpy as np
from herectvi import SR, mp3
from poslech import zeptej
from vzor6 import NALADY
MODELY = os.environ["MODEL"].split(",") if "MODEL" in os.environ else ["gemini-3.8-flash", "gemini-3.6-flash"]
UKOL = """Jsi režisér českého dabingu. Dostaneš schválený klidný hlas naší postavy a pak pro každou náladu původní věty japonského herce, bez hudby.
Z originálu převezmi jen projev, ne hlas: barva, věk a výška zůstávají podle našeho schváleného hlasu. Pro každou náladu napiš přesný pokyn herci, 3 až 5 vět česky: hlasitost, kolik je v hlase dechu, tempo a pauzy, jak se pohybuje výška, kde hlas zesílí, zadrhne nebo se zlomí a jak končí věty. Nic obecného, žádné narážky na nahrávky ani na herce, protože herec je neuslyší.
Naše přání má přednost před originálem. Vrať jen JSON objekt {"název nálady": "pokyn"}."""
KONTROLA = """Porovnej tři nahrávky: náš schválený klidný hlas, původního japonského herce a naši novou náladu. Buď přísný. Vrať jen JSON objekt: {"stejny_clovek": 1 až 5 (nová nálada proti schválenému hlasu: barva, věk), "projev": 1 až 5 (jak se hra blíží originálu a našemu přání), "prizvuk": "cizí výslovnost, nebo nic", "zmenit": "co říct herci příště, nebo nic"}."""
def cti(t): return json.loads(t[t.index("{"):t.rindex("}")+1])
assert cti('```json\n{"a": 1}\n```') == {"a": 1}
def vety(L, k):
    p, n = k.rsplit("-g-", 1); return [i for i, l in enumerate(L) if l["kdo"] == p and l.get("nalada") == "g-"+n]
assert vety([{"kdo": "A", "nalada": "g-x"}, {"kdo": "A"}], "A-g-x") == [0]
def ptej(*a):
    for m in MODELY:
        try: return cti(zeptej(*a, m))
        except (SystemExit, OSError) as e: chyba = str(e)[:300]; print(m, chyba.replace("\n", " "), flush=True)
    raise SystemExit(chyba)
if __name__ == "__main__":
    w = f"work/{sys.argv[1]}/"; K = sys.argv[2:]; kontrola = K[0] == "kontrola"; K = K[kontrola:]
    L = json.load(open(w+"repliky.json"))["repliky"]; S = json.load(open("serial.json")); hra = {**NALADY, **S.get("nalady_hry", {})}
    hlas = librosa.load(w+"sep/orig.wav", sr=SR)[0]-librosa.load(w+"sep/podklad.wav", sr=SR)[0]
    def puvodni(k):
        ticho = np.zeros(SR//2, "float32"); y = [x for i in vety(L, k) for x in (hlas[int(L[i]["od"]*SR):int((L[i]["do"]+.1)*SR)], ticho)]; assert y, f"{k}: ve scénáři není žádná věta s touhle náladou"
        return mp3(np.concatenate(y)[:40*SR])
    schvaleny = lambda p: mp3(librosa.load(f"hlasy-postav/{p}.wav", sr=SR)[0])
    for p in dict.fromkeys(k.rsplit("-g-", 1)[0] for k in K):
        N = [k for k in K if k.rsplit("-g-", 1)[0] == p]; prani = lambda k: f"{k}, naše přání: {hra[k.rsplit('-g-', 1)[1]]}"
        if kontrola:
            for k in N: print(k, json.dumps(ptej(KONTROLA, [("Schválený klidný hlas:", schvaleny(p)), (prani(k)+" Původní herec:", puvodni(k)), ("Nová nálada:", mp3(librosa.load(f"ukazky-hlasu/{k}-g6.wav", sr=SR)[0]))]), ensure_ascii=False), flush=True)
            continue
        o = ptej(UKOL+" Klíče přesně: "+", ".join(N), [(f"Schválený klidný hlas, postava {p}. {S.get('vzory6', {}).get(p, {}).get('styl', '')}", schvaleny(p))]+[(prani(k)+"\nNaše věty: "+" ".join(L[i]["text"] for i in vety(L, k))+"\nPůvodní herec:", puvodni(k)) for k in N])
        assert set(N) <= set(o), f"chybí {set(N)-set(o)}"
        S = json.load(open("serial.json")); S.setdefault("rezie", {}).update({k: o[k] for k in N}); json.dump(S, open("serial.json.nove", "w"), ensure_ascii=False, indent=1); os.replace("serial.json.nove", "serial.json")
        for k in N: print(k, "|", o[k], flush=True)
