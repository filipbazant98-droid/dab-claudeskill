"""Jak větu hraje původní herec: herectvi.py <id> [číslo věty ...]. Gemini poslechne oddělený původní hlas věty po větě a popíše projev; naši náladu nezná, ať není ovlivněný.
Výsledek je ve work/<id>/herectvi.json, hotové věty se přeskočí. Vypíše věty, kde projev nesedí s naší náladou."""
import base64, json, os, subprocess, sys
import librosa
from poslech import zeptej
SR, DAVKA, MODEL = 16000, 25, os.environ.get("MODEL", "gemini-3.8-flash"); KLIDNE = {"klidný", "věcný", "šeptaný"}; SILNE = {"křik", "volání", "hněv", "zděšení", "pláč", "panika"}
PROJEVY = sorted(KLIDNE | SILNE | {"rozkaz", "nejistý", "nadšený", "úžas", "výhružný", "sarkastický", "smutný", "prosebný", "odhodlaný"})
ZADANI = f"""Jsi režisér dabingu. Dostaneš očíslované krátké nahrávky japonských herců z anime, bez hudby. Posuzuj jen to, jak hlas zní, ne co slova znamenají.
Vrať jen JSON pole, pro každou nahrávku jeden objekt: {{"c": číslo, "projev": jedno z {json.dumps(PROJEVY, ensure_ascii=False)}, "sila": 1 až 5 (1 šepot, 3 běžná řeč, 5 plný křik), "radio": true když hlas zní jako z vysílačky nebo telefonu, "jistota": 1 až 5, "popis": "česky do 12 slov, jak to herec říká"}}."""
def cti(t): return {int(x["c"]): x for x in json.loads(t[t.index("["):t.rindex("]")+1]) if x["projev"] in PROJEVY}
def nesedi(l, x):
    """Klidná věta, kterou herec křičí, nebo naopak."""
    e = l.get("nalada", "").startswith("g-"); return (not e and (x["projev"] in SILNE or x["sila"] >= 4)) or (e and x["projev"] in KLIDNE and x["sila"] <= 3)
def mp3(y):
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-b:a", "64k", "-f", "mp3", "-"], input=y.astype("float32").tobytes(), check=True, capture_output=True); return base64.b64encode(p.stdout).decode()
if __name__ == "__main__":
    k = {"c": 1, "projev": "křik", "sila": 5}; assert nesedi({}, k) and not nesedi({"nalada": "g-krik"}, k) and cti(f"```json\n[{json.dumps(k)}]\n```")[1] == k
    w = f"work/{sys.argv[1]}/"; L = json.load(open(w+"repliky.json"))["repliky"]; f = w+"herectvi.json"; H = {int(i): x for i, x in json.load(open(f)).items()} if os.path.exists(f) else {}
    jen = [int(i) for i in sys.argv[2:]] or range(len(L)); chce = [i for i in jen if i not in H or sys.argv[2:]]
    if chce: hlas = librosa.load(w+"sep/orig.wav", sr=SR)[0]-librosa.load(w+"sep/podklad.wav", sr=SR)[0]
    for a in range(0, len(chce), DAVKA):
        V = chce[a:a+DAVKA]; o = cti(zeptej(ZADANI, [(f"Nahrávka {i}, postava {L[i]['kdo']}:", mp3(hlas[max(0, int((L[i]['od']-.05)*SR)):int((L[i]['do']+.1)*SR)])) for i in V], MODEL))
        H |= {i: o[i] for i in V if i in o}; json.dump(dict(sorted(H.items())), open(f, "w"), ensure_ascii=False, indent=1); print(f"{len(o)}/{len(V)} vět", flush=True)
    for i in jen:
        if i in H and nesedi(L[i], H[i]): x = H[i]; print(f'{i:3} {L[i]["kdo"]} [{L[i].get("nalada", "klid")}] herec: {x["projev"]} {x["sila"]}/5, jistota {x["jistota"]}: {x["popis"]} | {L[i]["text"]}')
