"""Navrhne nové hlasy postav podle popisu v serial.json: hlasy.py navrhni <postava> ... → ukazky-hlasu/<postava>-1.wav a -2.wav. Vybraný uloží: hlasy.py uloz <postava> <1|2|g6>, g6 je živý vzor z vzor6.py. Nekopíruje skutečné lidi."""
import json, os, sys
import numpy as np, soundfile as sf
from vzor6 import zadani
def uloz(k, text, soubor, zivy=False):
    os.makedirs("hlasy-postav", exist_ok=True); p = "hlasy-postav/postavy.json"; J = json.load(open(p)) if os.path.exists(p) else {}
    y, r = sf.read(soubor); y[-r//25:] *= np.linspace(1, 0, len(y[-r//25:])); sf.write(f"hlasy-postav/{k}.wav", np.r_[y, np.zeros(int(.4*r))], r)  # ticho na konci: useknutou poslední souhlásku OmniVoice opakoval na začátku každé věty
    J[k] = {"soubor": k+".wav", "text_nahravky": text, **({"zivy": 1} if zivy else {})}; json.dump(J, open(p, "w"), ensure_ascii=False, indent=1); print("hlas uložen:", k)
if __name__ == "__main__":
    S = json.load(open("serial.json")); P = S["postavy"]
    if sys.argv[1] == "uloz":
        k, n = sys.argv[2:4]; g = n == "g6"; f = f"ukazky-hlasu/{k}-{n}"; j = f+".json"; assert not g or os.path.exists(j) or "-g-" not in k, f"{j} chybí: nahrávka je ze starší verze, zapiš do něj její text jako [\"...\"]"  # špatný text by OmniVoice naučil jiná slova
        uloz(k, " ".join(json.load(open(j))) if g and os.path.exists(j) else (zadani(k, S) if g else P[k])["text"], f+".wav", g); sys.exit()
    import torch; from namluv_klid import nacti
    torch.set_num_threads(4); m = nacti(); os.makedirs("ukazky-hlasu", exist_ok=True)
    for k in sys.argv[2:] or P:
        for s in (1, 2): torch.manual_seed(s); sf.write(f"ukazky-hlasu/{k}-{s}.wav", m.generate(text=P[k]["text"], instruct=P[k]["popis"], language="cs", num_step=32)[0], 24000); print(k, s, flush=True)
