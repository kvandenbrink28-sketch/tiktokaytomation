#!/usr/bin/env python3
"""Render a camcorder-style TikTok video from images.
usage: render.py spec.json out.mp4
spec: {"date":"DEC 1 2009","shots":[{"img":"path","text":"caption","sec":2.0}, ...]}
"""
import json, subprocess, sys, os, tempfile, textwrap
spec = json.load(open(sys.argv[1])); out = sys.argv[2]
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FPS = 30
tmp = tempfile.mkdtemp()
parts = []
for i, s in enumerate(spec["shots"]):
    n = int(s["sec"] * FPS)
    txtfile = os.path.join(tmp, f"t{i}.txt")
    open(txtfile, "w").write("\n".join(textwrap.wrap(s.get("text", ""), 26)))
    zin = i % 2 == 0
    z = f"'min(1+0.0009*on,1.15)'" if zin else f"'max(1.15-0.0009*on,1)'"
    date = spec.get("date", "")
    vf = (
        f"scale=1296:2304:force_original_aspect_ratio=increase,crop=1296:2304,"
        f"zoompan=z={z}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps={FPS},"
        "eq=saturation=0.85:contrast=1.05:gamma_r=1.05:gamma_b=0.95,"
        "noise=alls=14:allf=t,vignette=PI/5,"
        f"drawtext=fontfile={MONO}:text='{date}':fontcolor=#ffb347:fontsize=46:x=w-tw-70:y=h-140:shadowcolor=black:shadowx=2:shadowy=2,"
        f"drawtext=fontfile={MONO}:text='▶ PLAY':fontcolor=white:fontsize=40:x=70:y=110:shadowcolor=black:shadowx=2:shadowy=2,"
        f"drawtext=fontfile={FONT}:textfile={txtfile}:fontcolor=white:fontsize=66:line_spacing=14:"
        "x=(w-tw)/2:y=330:borderw=6:bordercolor=black:text_align=center"
    )
    p = os.path.join(tmp, f"p{i}.mp4"); parts.append(p)
    subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-i",s["img"],"-vf",vf,
                    "-frames:v",str(n),"-c:v","libx264","-pix_fmt","yuv420p","-r",str(FPS),p], check=True)
lst = os.path.join(tmp, "l.txt")
open(lst,"w").write("".join(f"file '{p}'\n" for p in parts))
subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",lst,
                "-f","lavfi","-i","anullsrc=r=44100:cl=stereo","-shortest",
                "-c:v","libx264","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",out], check=True)
print("ok", out)
