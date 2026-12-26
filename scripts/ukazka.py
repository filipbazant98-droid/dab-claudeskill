"""Ukázka kusu dílu stejným mixem jako celý díl: ukazka.py <id> <video> <od> <do> <výstup.mp4>. Vyrobí work/<id>-ukazka a pustí dabuj.py."""
import json, os, shutil, subprocess, sys, soundfile as sf
vid, video, A, B, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
z, c = f"work/{vid}", f"work/{vid}-ukazka"; J = json.load(open(z+"/repliky.json")); shutil.rmtree(c, ignore_errors=True); os.makedirs(c+"/sep"); os.makedirs(c+"/omni")
uvnitr = lambda l: l["od"] < B and l["do"] > A
for l in J["repliky"]+J.get("kriky", []): assert not uvnitr(l) or (A <= l["od"] and l["do"] <= B), f"řez prochází větou {l}"
posun = lambda l: {**l, **{k: round(l[k]-A, 3) for k in ("od", "do", "max") if k in l}}
L = []
for i, l in enumerate(J["repliky"]):
    if uvnitr(l): shutil.copy(f"{z}/omni/{i:02}.wav", f"{c}/omni/{len(L):02}.wav"); L.append(posun(l))
J.update(repliky=L, kriky=[posun(k) for k in J.get("kriky", []) if uvnitr(k)], prostory=[[p[0]-A, *p[1:]] for p in J.get("prostory", [])])
json.dump(J, open(c+"/repliky.json", "w"), ensure_ascii=False)
for f in ("orig", "podklad"):
    r = sf.info(f"{z}/sep/{f}.wav").samplerate; y = sf.read(f"{z}/sep/{f}.wav", start=int(A*r), stop=int(B*r))[0]; sf.write(f"{c}/sep/{f}.wav", y, r)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(A), "-t", str(B-A), "-i", video, "-vf", "scale=960:-2", "-c:v", "libx264", "-crf", "23", "-an", c+"/klip.mp4"], check=True)
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "dabuj.py"), f"{vid}-ukazka", c+"/klip.mp4", out], check=True)
