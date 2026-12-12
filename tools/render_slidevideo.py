#!/usr/bin/env python3
"""Maak een slideshow-video (9:16) van een post: tekst bovenin zoals render.py, zachte zoom, korrel.
gebruik: render_slidevideo.py <postmap> <out.mp4> [sec_per_slide]
Leest post.json + raw/slideN.(png|jpg). Stil audiospoor: sound kies je in TikTok."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from render import fit_cover, draw_text
from PIL import Image
post = Path(sys.argv[1]); out = sys.argv[2]; sec = float(sys.argv[3]) if len(sys.argv) > 3 else 2.6
spec = json.loads((post / "post.json").read_text())
FPS = 30; tmp = tempfile.mkdtemp(); parts = []
for i, s in enumerate(spec["slides"], 1):
    raw = next(p for e in ("png", "jpg", "jpeg", "webp") if (p := post / "raw" / f"slide{i}.{e}").exists())
    img = draw_text(fit_cover(Image.open(raw)), s["text"])
    still = os.path.join(tmp, f"s{i}.png"); img.save(still)
    n = int(sec * FPS) + (int(0.8 * FPS) if i == len(spec["slides"]) else 0)
    # zoom op het hele beeld incl. tekst, heel subtiel (max 4%)
    z = "'min(1+0.0005*on,1.04)'" if i % 2 else "'max(1.04-0.0005*on,1)'"
    vf = (f"scale=2160:3840,zoompan=z={z}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps={FPS},"
          "noise=alls=6:allf=t")
    p = os.path.join(tmp, f"p{i}.mp4"); parts.append(p)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", still, "-vf", vf,
                    "-frames:v", str(n), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS), p], check=True)
lst = os.path.join(tmp, "l.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest", "-c:v", "libx264", "-crf", "23",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", out], check=True)
print("ok", out)
