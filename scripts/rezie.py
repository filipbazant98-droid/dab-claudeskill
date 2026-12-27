"""Režie podle originálu: rezie.py <id> <postava-g-nálada | postava> [...]. Gemini si poslechne původní věty i schválený hlas postavy a napíše přesné zadání, jak je zahrát. Uloží se do serial.json jako vzory6/<jméno>, hraj ho pak použije. Z originálu se přebírá jen přednes, hlas zůstává náš."""
import base64, io, json, os, sys
from vzor6 import J, zadani
ZADANI = """Jsi režisér českého dabingu anime. ORIGINÁL jsou původní věty herce za sebou, SCHVÁLENÝ HLAS je náš český hlas téže postavy. Popiš českému dabérovi, jak má věty ZAHRÁT, aby přednes odpovídal originálu a hlas zůstal ten schválený.
Popiš jen to, co opravdu slyšíš: sílu hlasu (šepot, mluva, křik), tempo, kde hlas vyletí a kde spadne, dech, napětí, jak končí věty, proměny mezi větami. Nehodnoť barvu ani výšku původního herce a nežádej ji. Žádný úvod, žádné odrážky, žádné uvozovky, česky, jeden odstavec, nejvýš 90 slov."""
def slozit(base, rez):
    """Povaha a hlas postavy zůstávají ze základu, vymění se jen nálada."""
    return base.split(J)[0]+"Hlas, věk i barva zůstávají přesně stejné jako v klidu, mění se jen hra. "+J+" ".join(rez.split())
assert slozit("Kluk. "+J+"klid.", " řev\n teď ") == "Kluk. Hlas, věk i barva zůstávají přesně stejné jako v klidu, mění se jen hra. "+J+"řev teď"
if __name__ == "__main__":
    import librosa, numpy as np, soundfile as sf
    from poslech import zeptej; from herec import skupiny
    w = f"work/{sys.argv[1]}/"; S = json.load(open("serial.json")); R = json.load(open(w+"repliky.json"))["repliky"]; G = skupiny(R)
    def mp3(y):
        b = io.BytesIO(); sf.write(b, y, 16000, format="MP3"); return base64.b64encode(b.getvalue()).decode()
    for k in sys.argv[2:]:
        I = [i for (j, _), v in G.items() if j == k for i in v]; p = k.split("-g-")[0]; assert I, f"{k}: žádné věty"
        def kus(i):  # hlas = originál minus podklad, ať režisér neposlouchá hudbu
            a, d = R[i]["od"], R[i]["do"]-R[i]["od"]; o, q = (librosa.load(w+f"sep/{x}.wav", sr=16000, offset=a, duration=d)[0] for x in ("orig", "podklad")); n = min(len(o), len(q)); return np.r_[o[:n]-q[:n], np.zeros(8000)]
        nas = next(x for x in (f"hlasy-postav/{p}.wav", f"{w}hra/{p}_1.wav") if os.path.exists(x))
        text = ZADANI+f"\n\nPostava: {zadani(p, S)['styl'].split(J)[0]}\nVěty v pořadí, česky:\n"+"\n".join(R[i]["text"] for i in I)
        z = [("ORIGINÁL:", mp3(np.concatenate([kus(i) for i in I]))), ("SCHVÁLENÝ HLAS:", mp3(librosa.load(nas, sr=16000, duration=20)[0]))]; r = None
        for m in ("gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"):
            try: r = zeptej(text, z, m); break
            except SystemExit as e: print(k, m, str(e)[-160:].replace("\n", " "), flush=True)
        if not r: raise SystemExit(f"{k}: žádný poslechový model neodpověděl, hotová zadání zůstávají uložená")
        S["vzory6"][k] = {**zadani(k, S), "styl": slozit(zadani(p, S)["styl"], r)}; print(f"{k} ({len(I)} vět): {r}\n", flush=True)
        json.dump(S, open("serial.json.n", "w"), ensure_ascii=False, indent=1); os.replace("serial.json.n", "serial.json")
