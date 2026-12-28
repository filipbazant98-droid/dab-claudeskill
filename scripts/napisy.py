"""České překlady nápisů v obraze (místo, rok, jména lidí): napisy.py <id> <video> <výstup>. Čte work/<id>/napisy.txt, řádky od|do|text|x|y|šířka; x a y je střed nápisu v procentech obrazu, bez nich dole uprostřed, šířka podkladu v procentech je nepovinná (když má zakrýt delší původní nápis). V textu \\n = nový řádek. Zvuk kopíruje beze změny, proto až po mix."""
import os, subprocess, sys, tempfile
def cti(t):
    """[(od, do, text, x, y, šířka nebo 0)]; prázdné řádky a # vynechá."""
    V = []
    for r in t.splitlines():
        if not r.strip() or r.startswith("#"): continue
        p = [x.strip() for x in r.split("|")]; assert len(p) in (3, 5, 6), f"čekám od|do|text, od|do|text|x|y nebo od|do|text|x|y|šířka: {r}"
        a, b = float(p[0]), float(p[1]); x, y = (float(p[3]), float(p[4])) if len(p) > 3 else (50, 88); s = float(p[5]) if len(p) == 6 else 0; assert 0 <= a < b and p[2] and 0 <= x <= 100 and 0 <= y <= 100 and 0 <= s <= 100, r
        V.append((a, b, p[2].replace("\\n", "\n"), x, y, s))
    assert V, "napisy.txt je prázdný"; return V
def filtr(V, soubory, sirka=1280):
    """Kryjící podklad, ať pod překladem neprosvítá původní nápis, a krátké prolnutí na začátku i konci."""
    return ",".join(f"drawtext=textfile={f}:expansion=none:fontsize=h/22:fontcolor=white:box=1:boxcolor=black@0.85:boxborderw=14:line_spacing=6:{f'boxw={round(sirka*s/100)}:text_align=C:' if s else ''}x=w*{x/100}-{round(sirka*s/200) if s else 'tw/2'}:y=h*{y/100}-th/2:enable='between(t,{a},{b})':alpha='min(1,min((t-{a})/0.3,({b}-t)/0.3))'" for (a, b, _, x, y, s), f in zip(V, soubory))
assert cti("# pozn\n1|3.5|Berlín\\n1924\n4|5|Major|20|30") == [(1, 3.5, "Berlín\n1924", 50, 88, 0), (4, 5, "Major", 20, 30, 0)] and filtr(cti("1|2|A\n3|4|B"), ["a", "b"]).count("drawtext") == 2 and "boxw=640:text_align=C:x=w*0.5-320" in filtr(cti("1|2|A|50|80|50"), ["a"])
if __name__ == "__main__" and len(sys.argv) > 1:
    i, video, ven = sys.argv[1:]; V = cti(open(f"work/{i}/napisy.txt").read()); assert os.path.abspath(video) != os.path.abspath(ven), "výstup musí být jiný soubor než vstup"
    with tempfile.TemporaryDirectory() as t:
        W = int(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width", "-of", "csv=p=0", video], text=True).strip().strip(","))
        S = [f"{t}/{n}.txt" for n in range(len(V))]
        for f, v in zip(S, V): open(f, "w").write(v[2])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", filtr(V, S, W), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", ven], check=True)
    print(len(V), "nápisů →", ven)
