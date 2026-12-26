"""České překlady nápisů v obraze (místo, rok, jména lidí): napisy.py <id> <video> <výstup>. Čte work/<id>/napisy.txt, řádky od|do|text|x|y; x a y je střed nápisu v procentech obrazu, bez nich dole uprostřed. V textu \\n = nový řádek. Zvuk kopíruje beze změny, proto až po mix."""
import os, subprocess, sys, tempfile
def cti(t):
    """[(od, do, text, x, y)]; prázdné řádky a # vynechá."""
    V = []
    for r in t.splitlines():
        if not r.strip() or r.startswith("#"): continue
        p = [x.strip() for x in r.split("|")]; assert len(p) in (3, 5), f"čekám od|do|text nebo od|do|text|x|y: {r}"
        a, b = float(p[0]), float(p[1]); x, y = (float(p[3]), float(p[4])) if len(p) == 5 else (50, 88); assert 0 <= a < b and p[2] and 0 <= x <= 100 and 0 <= y <= 100, r
        V.append((a, b, p[2].replace("\\n", "\n"), x, y))
    assert V, "napisy.txt je prázdný"; return V
def filtr(V, soubory):
    """Kryjící podklad, ať pod překladem neprosvítá původní nápis, a krátké prolnutí na začátku i konci."""
    return ",".join(f"drawtext=textfile={f}:expansion=none:fontsize=h/22:fontcolor=white:box=1:boxcolor=black@0.85:boxborderw=14:line_spacing=6:x=w*{x/100}-tw/2:y=h*{y/100}-th/2:enable='between(t,{a},{b})':alpha='min(1,min((t-{a})/0.3,({b}-t)/0.3))'" for (a, b, _, x, y), f in zip(V, soubory))
assert cti("# pozn\n1|3.5|Berlín\\n1924\n4|5|Major|20|30") == [(1, 3.5, "Berlín\n1924", 50, 88), (4, 5, "Major", 20, 30)] and filtr(cti("1|2|A\n3|4|B"), ["a", "b"]).count("drawtext") == 2
if __name__ == "__main__" and len(sys.argv) > 1:
    i, video, ven = sys.argv[1:]; V = cti(open(f"work/{i}/napisy.txt").read()); assert os.path.abspath(video) != os.path.abspath(ven), "výstup musí být jiný soubor než vstup"
    with tempfile.TemporaryDirectory() as t:
        S = [f"{t}/{n}.txt" for n in range(len(V))]
        for f, v in zip(S, V): open(f, "w").write(v[2])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", filtr(V, S), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", ven], check=True)
    print(len(V), "nápisů →", ven)
