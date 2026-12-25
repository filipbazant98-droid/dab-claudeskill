"""Uživatel naslepo vybírá, kdo emoci zahraje líp, jestli Gemini, nebo S2 Pro. Skill si to pamatuje ve volby.json („postava|nálada“ → s2 / gemini).
volba.py <id> vety                vypíše větu ke každé emoci, která ještě nemá volbu
volba.py <id> ukazka <ven.mp4>    každá věta dvakrát jako X a Y, náhodně prohozené; klíč je ve work/<id>/volba-klic.json
volba.py <id> zapis 1X 2Y 3=      zapíše výběr (= znamená nastejno, dostane ho S2, nebrzdí ho denní limit)
volba.py <id> zapis zbytek        nezvolené doplní podle toho, co u stejné nálady vyhrává, jinak S2
volba.py <id> s2|gemini           vypíše čísla emočních vět, které má ten model říct"""
import collections, glob, json, os, random, subprocess, sys
V = "volby.json"
def volby(): return json.load(open(V)) if os.path.exists(V) else {}
def podle_nalady(nalada, v):
    """Co u téže nálady zatím vyhrává u ostatních postav."""
    n = collections.Counter(x for k, x in v.items() if k.split("|")[1] == nalada); return "gemini" if n["gemini"] > n["s2"] else "s2"
def emocni(R): return {i: f'{l["kdo"]}|{l["nalada"]}' for i, l in enumerate(R) if l.get("nalada", "").startswith("g-") and "hotovo" not in l}
def vety(R, v):
    """Ke každé nezvolené dvojici větu, na které se emoce pozná: textem nejblíž 35 znakům."""
    d = {}
    for i, k in emocni(R).items():
        if k not in v: d.setdefault(k, []).append(i)
    return {k: min(i, key=lambda j: abs(len(R[j]["text"])-35)) for k, i in d.items()}
assert podle_nalady("x", {"A|x": "gemini", "B|y": "s2"}) == "gemini" and podle_nalady("x", {}) == "s2" and vety([{"kdo": "A", "nalada": "g-x", "text": "a"}, {"kdo": "A", "nalada": "g-x", "text": "a"*30}, {"kdo": "B", "text": "b"}], {}) == {"A|g-x": 1}
if __name__ == "__main__":
    w = f"work/{sys.argv[1]}/"; R = json.load(open(w+"repliky.json"))["repliky"]; K = w+"volba-klic.json"; co = sys.argv[2]
    if co == "vety": print(",".join(map(str, sorted(vety(R, volby()).values()))))
    elif co in ("s2", "gemini"): print(",".join(str(i) for i, k in emocni(R).items() if volby().get(k) == co))
    elif co == "ukazka":
        klic, casti, t = [], [], w+"volba/"; os.makedirs(t, exist_ok=True)
        for k, i in sorted(vety(R, volby()).items(), key=lambda x: x[1]):
            s = sorted(glob.glob(f"{w}kand/{i:02}_s*.wav"))
            g = ([f"{w}omni/{i:02}.wav"] if os.path.exists(f"{w}omni/{i:02}.wav") else [])+sorted(glob.glob(f"{w}kand/{i:02}_[0-9]*.wav"))
            if not s or not g: print("chybí", "S2" if not s else "Gemini", i, k); continue
            p = [("gemini", g[0]), ("s2", s[0])]; random.shuffle(p); klic.append({"kdo": k, "X": p[0][0], "Y": p[1][0]})
            for x, (_, f) in zip("XY", p):
                n = len(casti); ven = f"{t}{n:02}.mp4"; d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))+1.1
                for j, s_ in (("a", f"{len(klic)}{x}"), ("b", R[i]["kdo"]), ("c", R[i]["text"])): open(f"{t}{n:02}{j}.txt", "w").write(s_)
                nap = lambda j, v, y: f"drawtext=textfile={t}{n:02}{j}.txt:fontsize={v}:fontcolor=white:x=(w-tw)/2:y={y}"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-t", str(d), "-i", f"color=c={'0x3a2430' if x == 'X' else '0x1f3a4a'}:s=960x400:r=25", "-i", f, "-filter_complex", f"[0]{nap('a', 90, 60)},{nap('b', 36, 190)},{nap('c', 28, 270)}[v];[1]aresample=48000,loudnorm=I=-16:TP=-1.5,aresample=48000,adelay=350|350,apad,aformat=channel_layouts=stereo[a]", "-map", "[v]", "-map", "[a]", "-t", str(d), "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", ven], check=True); casti.append(f"file '{n:02}.mp4'")
        open(t+"l.txt", "w").write("\n".join(casti)); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", t+"l.txt", "-c", "copy", sys.argv[3]], check=True); json.dump(klic, open(K, "w"), ensure_ascii=False, indent=1); print(len(klic), "emocí ve", sys.argv[3])
    elif co == "zapis":
        v = volby(); zbytek = sys.argv[3] == "zbytek"; klic = [] if zbytek else json.load(open(K))
        if zbytek: v.update({k: podle_nalady(k.split("|")[1], v) for k in vety(R, v)})
        else:
          for x in sys.argv[3:]: q = klic[int(x[:-1])-1]; v[q["kdo"]] = "s2" if x[-1] == "=" else q[x[-1].upper()]; print(x, q["kdo"], "->", v[q["kdo"]])
        json.dump(v, open(V+".n", "w"), ensure_ascii=False, indent=1); os.replace(V+".n", V)
