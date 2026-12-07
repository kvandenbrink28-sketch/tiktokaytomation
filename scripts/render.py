#!/usr/bin/env python3
"""Zet de slidetekst op de ruwe AI-beelden.

Gebruik: python3 scripts/render.py posts/2026-12-09
Leest per post: post.json + raw/slide1.jpg ... en schrijft final/slide1.jpg ...
(1080x1920 JPEG, witte tekst met zwarte rand in het bovenste deel, TikTok-stijl).
"""
import json, sys, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "fonts" / "Inter-Bold.otf"
W, H = 1080, 1920

def fit_cover(img):
    return ImageOps.fit(img.convert("RGB"), (W, H), method=Image.LANCZOS, centering=(0.5, 0.5))

def draw_text(img, text):
    d = ImageDraw.Draw(img)
    size = 76
    while size > 44:
        font = ImageFont.truetype(str(FONT), size)
        wrap = max(10, int(900 / (size * 0.55)))
        lines = textwrap.wrap(text, width=wrap)
        widths = [d.textlength(l, font=font) for l in lines]
        if max(widths) <= 940 and len(lines) <= 5:
            break
        size -= 4
    stroke = max(4, size // 12)
    line_h = int(size * 1.22)
    y = int(H * 0.16)
    for l in lines:
        w = d.textlength(l, font=font)
        d.text(((W - w) / 2, y), l, font=font, fill="white", stroke_width=stroke, stroke_fill="black")
        y += line_h
    return img

def render_post(post_dir: Path):
    spec = json.loads((post_dir / "post.json").read_text())
    out = post_dir / "final"
    out.mkdir(exist_ok=True)
    done = 0
    for i, slide in enumerate(spec["slides"], 1):
        raw = None
        for ext in ("jpg", "jpeg", "png", "webp"):
            p = post_dir / "raw" / f"slide{i}.{ext}"
            if p.exists():
                raw = p
                break
        if raw is None:
            print(f"  ontbreekt: {post_dir.name}/raw/slide{i}.*")
            continue
        img = draw_text(fit_cover(Image.open(raw)), slide["text"])
        img.save(out / f"slide{i}.jpg", "JPEG", quality=92)
        done += 1
    print(f"{post_dir.name}: {done}/{len(spec['slides'])} slides klaar")
    return done == len(spec["slides"])

if __name__ == "__main__":
    day = Path(sys.argv[1])
    ok = all(render_post(p) for p in sorted(day.iterdir()) if (p / "post.json").exists())
    sys.exit(0 if ok else 1)
