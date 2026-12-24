"""Kontrola hotového dabingu: kontrola.py <id> <video.mp4> [bez-prepisu]. Useknuté konce, překryvy, stálost efektů, hlasitost a přepis zpátky na text; slabé věty vypíše jako seznam čísel na předělání."""
import difflib, json, re, subprocess, sys, unicodedata, librosa, numpy as np
from mistr import dojezd, pauza
SR = 16000; e = lambda x: 20*np.log10(np.sqrt(np.mean(x**2))+1e-6)
cisty = lambda t: re.sub(r"[^a-z ]", "", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()).strip()
def zisk(o, n, mimo, h=SR//5):
    """O kolik dB se liší hotový zvuk od originálu tam, kde se nemluví; má to být všude stejně."""
    d = [(i/SR, e(n[i:i+h])-e(o[i:i+h])) for i in range(0, min(len(o), len(n))-h, h) if mimo[i:i+h].all() and e(o[i:i+h]) > -46]
    return d
if __name__ == "__main__":
    t = np.arange(SR)/SR; s = np.sin(2*np.pi*200*t).astype(np.float32); z = zisk(s, s*.5, np.ones(SR, bool)); assert z and all(abs(g+6) < .1 for _, g in z)
    w = f"work/{sys.argv[1]}/"; J = json.load(open(w+"repliky.json")); R, K = J["repliky"], J.get("kriky", []); h = librosa.load(w+"hlasy.wav", sr=SR)[0]; spatne = {}
    for i, l in enumerate(R):
        if "pod" in l: continue  # televize pod rozhovorem, ve společné stopě se nedá posoudit
        lim = min([x["od"] for x in R[i+1:i+2] if "pod" not in x]+[k["od"] for k in K if k["od"] >= l["do"]-.02]+[l["do"]+1.2]); l["_y"] = h[int(l["od"]*SR):int(max(lim, l["od"]+.3)*SR)]
        if not np.any(np.abs(l["_y"]) > 1e-4): spatne[i] = "TICHO"; continue
        if (z := dojezd(l["_y"], SR)) < 40: spatne[i] = f"náhlý konec {z} ms"
        if (z := pauza(l["_y"], SR, l["text"])) > .2: spatne[i] = (spatne.get(i, "")+f" pauza o {z:.1f} s delší").strip()
    V = sorted([(l["od"], l["do"], "věta "+str(i)) for i, l in enumerate(R) if "pod" not in l]+[(k["od"], k["do"], "křik "+k.get("kdo", "")) for k in K]); print("překryvy v čase:", [(a[2], b[2], round(a[1]-b[0], 2)) for a, b in zip(V, V[1:]) if a[1] > b[0]+.01])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", sys.argv[2], "-ar", str(SR), "-ac", "1", w+"_k.wav"], check=True)
    n = librosa.load(w+"_k.wav", sr=SR)[0]; o = librosa.load(w+"sep/orig.wav", sr=SR)[0]; mimo = np.ones(len(o), bool)
    for l in R+K: mimo[max(0, int((l["od"]-.7)*SR)):int((l["do"]+1.3)*SR)] = 0
    d = zisk(o, n, mimo); g = np.array([x[1] for x in d]); m = np.median(g) if len(g) else 0; print("efekty: není kde měřit" if not len(g) else "efekty: oken %d, zesílení medián %.1f, p5 %.1f, p95 %.1f dB" % (len(g), m, *np.percentile(g, [5, 95]))); print("nejhorší místa:", sorted({(int(a), round(float(b-m), 1)) for a, b in d if abs(b-m) > 3})[:25])
    f = subprocess.run(["ffmpeg", "-hide_banner", "-i", sys.argv[2], "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr[-900:]; print("hlasitost:", re.findall(r"I:\s+\S+ LUFS|Peak:\s+\S+ dBFS", f), "délka", round(len(n)/SR, 1), "originál", round(len(o)/SR, 1))
    if len(sys.argv) < 4:
        from faster_whisper import WhisperModel
        wh = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", compute_type="int8", cpu_threads=4)
        for i, l in enumerate(R):
            if "pod" in l: continue
            p = " ".join(x.text for x in wh.transcribe(np.r_[np.zeros(8000, np.float32), l["_y"], np.zeros(8000, np.float32)], language="cs", temperature=0)[0]).strip(); r = difflib.SequenceMatcher(None, cisty(l["text"]), cisty(p)).ratio()
            if cisty(p)[-6:].split(" ")[-1][:3] == "dob" and "dob" not in cisty(l["text"]).split(" ")[-1]: r = 0.  # zbylé pomocné „Dobře“ z namluv_klid.py
            if r < .8: spatne[i] = (spatne.get(i, "")+f" shoda {r:.2f} -> {p}").strip()
    for i, x in spatne.items(): print(i, R[i]["kdo"], R[i].get("nalada", "klid"), "|", R[i]["text"], "|", x)
    print("na předělání:", ",".join(map(str, spatne)))
