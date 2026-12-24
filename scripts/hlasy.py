"""Navrhne nové hlasy postav podle popisu v serial.json: hlasy.py navrhni <postava> ... → ukazky-hlasu/<postava>-1.wav a -2.wav. Vybraný uloží: hlasy.py uloz <postava> <1|2>. Nekopíruje skutečné lidi."""
import json, os, shutil, sys
def uloz(k, text, soubor):
    os.makedirs("hlasy-postav", exist_ok=True); p = "hlasy-postav/postavy.json"; J = json.load(open(p)) if os.path.exists(p) else {}
    shutil.copy(soubor, f"hlasy-postav/{k}.wav"); J[k] = {"soubor": k+".wav", "text_nahravky": text}; json.dump(J, open(p, "w"), ensure_ascii=False, indent=1); print("hlas uložen:", k)
if __name__ == "__main__":
    P = json.load(open("serial.json"))["postavy"]
    if sys.argv[1] == "uloz": uloz(sys.argv[2], P[sys.argv[2]]["text"], f"ukazky-hlasu/{sys.argv[2]}-{sys.argv[3]}.wav"); sys.exit()
    import soundfile as sf, torch; from namluv_klid import nacti
    torch.set_num_threads(4); m = nacti(); os.makedirs("ukazky-hlasu", exist_ok=True)
    for k in sys.argv[2:] or P:
        for s in (1, 2): torch.manual_seed(s); sf.write(f"ukazky-hlasu/{k}-{s}.wav", m.generate(text=P[k]["text"], instruct=P[k]["popis"], language="cs", num_step=32)[0], 24000); print(k, s, flush=True)
