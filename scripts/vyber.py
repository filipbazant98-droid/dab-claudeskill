"""Gemini vybere poslechem nejživější pokus každé věty: vyber.py <id> i,j,k. Vítěz jde z work/<id>/kand/ do omni/. Víc vět v jednom dotazu, bezplatný klíč jich má málo; pokusy jsou zamíchané, ať nerozhoduje pozice."""
import glob, json, random, re, shutil, sys
from poslech import mp3, zeptej
from volba import volby
MODELY = ["gemini-3.6-flash", "gemini-3.8-flash", "gemini-flash-latest", "gemini-3.7-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"]
def precti(t):
    """{"3": {"nej": "B", "proč": "..."}} -> {3: ("B", "...")}"""
    return {int(k): (v["nej"].strip().upper()[:1], v.get("proč", "")) for k, v in json.loads(re.search(r"\{.*\}", t, re.S).group()).items()}
if __name__ == "__main__":
    assert precti('```json\n{"3": {"nej": "b", "proč": "živé"}}\n```') == {3: ("B", "živé")}
    w = f"work/{sys.argv[1]}/"; R = json.load(open(w+"repliky.json"))["repliky"]; I = [int(i) for i in sys.argv[2].split(",")]; K = {}
    S2 = lambda i: volby().get(f'{R[i]["kdo"]}|{R[i].get("nalada")}') == "s2"
    for i in I: K[i] = sorted(glob.glob(f"{w}kand/{i:02}_{'s' if S2(i) else '[0-9]'}*.wav")); random.Random(i).shuffle(K[i])
    for i in I:
        if len(K[i]) == 1: shutil.copy(K[i][0], f"{w}omni/{i:02}.wav")
        if len(K[i]) < 2: print(i, "pokusů", len(K[i]), "není z čeho vybírat", flush=True)
    I = [i for i in I if len(K[i]) > 1]
    for d in (I[x:x+7] for x in range(0, len(I), 7)):
        q = 'Jsi režisér českého dabingu anime. U každé věty si poslechni všechny pokusy a vyber ten, který zní nejvíc jako živý herec v dané situaci: přirozený spád, emoce, žádné divné pauzy, správná výslovnost, dořečený konec. Odpověz jen JSON {"číslo věty": {"nej": "písmeno", "proč": "krátce"}}. Věty:\n'+"\n".join(f'{i}. {R[i]["kdo"]} ({R[i].get("nalada", "klid")}), po větě "{R[i-1]["text"] if i else "-"}": "{R[i]["text"]}"' for i in d)
        z = [(f"Věta {i}, pokus {chr(65+j)}:", mp3(k)) for i in d for j, k in enumerate(K[i])]
        for m in MODELY:
            try: o = precti(zeptej(q, z, m)); break
            except (SystemExit, AttributeError, KeyError, TypeError, ValueError, OSError) as e: print(d, m, str(e)[:60].replace("\n", " "), flush=True)
        else: print(d, "Gemini neodpověděl, zůstává původní", flush=True); continue
        for i in d:
            v, proc = o.get(i, ("", "")); j = ord(v)-65 if v else -1
            if not 0 <= j < len(K[i]): print(i, "neplatná volba, zůstává původní", flush=True); continue
            shutil.copy(K[i][j], f"{w}omni/{i:02}.wav"); print(i, "vybrán", K[i][j][-8:-4], "z", len(K[i]), m, "|", proc, flush=True)
