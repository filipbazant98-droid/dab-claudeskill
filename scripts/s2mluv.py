"""Emoční věty modelem Fish Audio S2 Pro: s2mluv.py <id> <věty> [pokusů]. Vzorem je jen vlastní hlas postavy, emoci dostane značkou v textu. Pokusy uloží do work/<id>/kand/<věta>_s<pokus>.wav, hotové přeskočí."""
import json, os, re, subprocess, sys
import librosa, numpy as np, soundfile as sf
S = json.load(open("serial.json")) if os.path.exists("serial.json") else {}; D = os.environ.get("DAB_HOME", os.path.expanduser("~/.dab"))+"/s2/"; H = "hlasy-postav/"
# S2 čte doslova, text musí být tak, jak se říká. Další slova přidá uživatel do serial.json jako "mluvene".
MLUVENE = {"sedm": "sedum", "osm": "osum", "jsem": "sem", "jsi": "si", "jsme": "sme", "jste": "ste", "jsou": "sou", "srdce": "srce", **S.get("mluvene", {})}
ZNACKY = {"g-vztek": "[angry] [shouting]", "g-lek": "[shocked]", "g-strach": "[scared] [shouting]", "g-smutek": "[sad]", "g-radost": "[excited]", **S.get("s2_znacky", {})}
def mluvene(t):
    def z(m): n = MLUVENE.get(m[0]) or MLUVENE.get(m[0].lower()); return m[0] if not n else n[0].upper()+n[1:] if m[0][0].isupper() else n
    return re.sub(r"\w+", z, t)
def vzor(k, J, krik):
    """Nahrávka hlasu a její text. Věta s „!!“ k ní dostane i <postava>-krik, když existuje: křik zesílí vzor, ne delší příkaz v textu."""
    if not krik: return f"{H}{k}.wav", J[k]["text_nahravky"]
    p = f"work/s2-vzor-{k}.wav"; a, b = (librosa.effects.trim(librosa.load(f"{H}{x}.wav", sr=24000)[0], top_db=40)[0] for x in (k, k+"-krik")); sf.write(p, np.concatenate([a, np.zeros(7200, np.float32), b]), 24000); return p, J[k]["text_nahravky"]+" "+J[k+"-krik"]["text_nahravky"]
if __name__ == "__main__":
    from namluv_klid import dojezd, dozneni, srozumitelnost, vyslov
    J = json.load(open(H+"postavy.json")); w = f"work/{sys.argv[1]}/"; R = json.load(open(w+"repliky.json"))["repliky"]; os.makedirs(w+"kand", exist_ok=True)
    for i in map(int, sys.argv[2].split(",")):
        l = R[i]; krik = "!!" in l["text"] and l["kdo"]+"-krik" in J; zvuk, prepis = vzor(l["kdo"], J, krik); znacka = "[angry] [screaming]" if krik else ZNACKY.get(f"{l['kdo']}|{l['nalada']}", ZNACKY.get(l["nalada"], ""))
        for p in range(int(sys.argv[3]) if len(sys.argv) > 3 else 2):
            c = f"{w}kand/{i:02}_s{p}.wav"
            if os.path.exists(c): continue
            r = subprocess.run([D+"s2.cpp/build/s2", "-m", D+"s2-pro-q6_k.gguf", "-t", D+"tokenizer.json", "-pa", zvuk, "-pt", mluvene(vyslov(prepis)), "--text", (znacka+" "+mluvene(vyslov(l["text"]))).strip(), "--threads", "4", "--max-tokens", "300", "--log-level", "error", "-o", c+".n"], capture_output=True, text=True)
            if r.returncode: raise SystemExit(r.stderr[-400:])
            os.replace(c+".n", c); y = librosa.load(c, sr=24000)[0]
            print(i, p, "délka", round(len(y)/24000/(l["do"]-l["od"]), 2), "rozumět", round(srozumitelnost(y, l["text"]), 2), "konec dB", round(float(dozneni(y))), "dojezd", dojezd(y, 24000), l["text"], flush=True)
else: assert mluvene("Jsi doma v sedm? Kdo jsem, nejsem.") == "Si doma v sedum? Kdo sem, nejsem."
