#!/usr/bin/env python3
"""Maak een 'product met callouts'-video, zoals de Hismile-mondspoeling-ad.

Een zwevend product op een rustige achtergrond. Om de beurt springen er
callouts uit: een stip op het product, een lijntje, een korte tekst en een
klein beeld-tegeltje. Optioneel met voice-over, muziek en ondertitels.

Gebruik:
    python3 scripts/callout_ad.py pad/naar/spec.json

Alle paden in de spec zijn relatief aan de map van spec.json.

Spec (JSON):
{
  "output": "video.mp4",
  "duration": 12,
  "fps": 30,
  "accent": "#d7263d",                 # kleur van stip, lijn en tegelrand
  "background": "bg.jpg",              # optioneel, anders lichtgrijs verloop
  "product": "product.png",            # PNG met transparante achtergrond
  "product_width": 0.50,               # breedte als deel van 1080
  "product_center_y": 0.50,            # midden van product als deel van 1920
  "callouts": [
    {"t": 2.0, "label": "REMOVES HIDDEN GUNK",
     "anchor": [0.62, 0.18],           # punt op het product (0-1, 0-1)
     "side": "right", "y": 0.20,       # waar het tegeltje komt (deel van 1920)
     "tile": "tile1.jpg"}              # optioneel
  ],
  "captions": [{"start": 0.2, "end": 1.6, "text": "Meet the gift", "highlight": "gift"}],
  "voiceover": "vo.mp3",               # optioneel
  "music": "music.mp3",                # optioneel, zachter onder de voice-over
  "end_card": {"t": 9.5, "text": "Tap the basket"}   # optioneel, tekst onderin
}
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H = 1080, 1920
ROOT = Path(__file__).resolve().parent.parent
FONT_BOLD = str(ROOT / "fonts" / "Inter-Bold.otf")


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = min(max(x, 0.0), 1.0)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def make_background(spec, base):
    if spec.get("background"):
        return ImageOps.fit(Image.open(base / spec["background"]).convert("RGB"), (W, H), Image.LANCZOS)
    # lichtgrijs studio-verloop met een zachte lichtvlek
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(-1, 1, W)[None, :]
    glow = np.exp(-((x * 0.9) ** 2 + ((y - 0.42) * 2.2) ** 2))
    val = 214 + 30 * glow - 10 * y
    arr = np.clip(np.repeat(val[..., None], 3, axis=2), 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def make_tile(path, size, accent):
    img = ImageOps.fit(Image.open(path).convert("RGB"), (size, size), Image.LANCZOS)
    pad = 6
    tile = Image.new("RGBA", (size + 2 * pad, size + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.rounded_rectangle([0, 0, size + 2 * pad - 1, size + 2 * pad - 1], radius=18, fill=(255, 255, 255, 255),
                        outline=accent + (255,), width=3)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=14, fill=255)
    tile.paste(img, (pad, pad), mask)
    # zachte schaduw
    sh = Image.new("RGBA", (tile.width + 40, tile.height + 40), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([20, 26, tile.width + 20, tile.height + 26], radius=18, fill=(0, 0, 0, 70))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    sh.alpha_composite(tile, (20, 20))
    return sh


def make_label(text, max_w=220):
    font = ImageFont.truetype(FONT_BOLD, 27)
    words, lines, cur = text.upper().split(), [], ""
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    for w in words:
        test = (cur + " " + w).strip()
        if probe.textlength(test, font=font) > max_w and cur:
            lines.append(cur)
            cur = w
        else:
            cur = test
    lines.append(cur)
    lh = 33
    img = Image.new("RGBA", (max_w + 10, lh * len(lines) + 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        d.text((0, i * lh), l, font=font, fill=(25, 25, 25, 255))
    return img


def scaled(img, s):
    if s >= 0.999:
        return img
    w, h = max(1, int(img.width * s)), max(1, int(img.height * s))
    return img.resize((w, h), Image.BILINEAR)


def with_alpha(img, a):
    if a >= 0.999:
        return img
    out = img.copy()
    out.putalpha(out.getchannel("A").point(lambda v: int(v * a)))
    return out


def caption_image(text, highlight, accent_text=(255, 214, 0)):
    font = ImageFont.truetype(FONT_BOLD, 64)
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    words = text.split()
    hl = {w.strip(".,!?") for w in (highlight or "").lower().split()}
    widths = [probe.textlength(w + " ", font=font) for w in words]
    total = int(sum(widths)) + 20
    img = Image.new("RGBA", (min(total, W - 40), 100), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = 10
    for w, ww in zip(words, widths):
        fill = accent_text if w.lower().strip(".,!?") in hl else (255, 255, 255)
        d.text((x, 10), w, font=font, fill=fill, stroke_width=6, stroke_fill=(0, 0, 0))
        x += ww
    return img


def main(spec_path):
    spec_path = Path(spec_path).resolve()
    base = spec_path.parent
    spec = json.loads(spec_path.read_text())
    fps = spec.get("fps", 30)
    dur = float(spec["duration"])
    accent = hex_rgb(spec.get("accent", "#d7263d"))
    bg = make_background(spec, base).convert("RGBA")

    prod = Image.open(base / spec["product"]).convert("RGBA")
    bbox = prod.getchannel("A").getbbox()
    prod = prod.crop(bbox)
    pw = int(W * spec.get("product_width", 0.5))
    ph = int(prod.height * pw / prod.width)
    prod = prod.resize((pw, ph), Image.LANCZOS)
    cy = int(H * spec.get("product_center_y", 0.5))

    # schaduw onder het product
    shadow = Image.new("RGBA", (pw + 200, 120), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([100, 30, pw + 100, 90], fill=(0, 0, 0, 90))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))

    callouts = []
    for c in spec.get("callouts", []):
        tile = make_tile(base / c["tile"], 180, accent) if c.get("tile") else None
        callouts.append({**c, "tile_img": tile, "label_img": make_label(c["label"])})
    caps = [(c["start"], c["end"], caption_image(c["text"], c.get("highlight"))) for c in spec.get("captions", [])]
    end_card = spec.get("end_card")
    end_img = caption_image(end_card["text"], end_card.get("highlight")) if end_card else None

    out = base / spec.get("output", "video.mp4")
    tmp = out.with_suffix(".silent.mp4")
    enc = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
        "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", str(tmp)],
        stdin=subprocess.PIPE)

    n = int(dur * fps)
    for i in range(n):
        t = i / fps
        frame = bg.copy()
        intro = ease_out(t / 1.2)
        s = 0.88 + 0.12 * intro
        bob = math.sin(t * 2.0) * 14
        cur = scaled(prod, s)
        px = (W - cur.width) // 2
        py = int(cy - cur.height / 2 + bob + (1 - intro) * 60)
        sh_s = 1.0 - bob / 200
        sh = scaled(shadow, s * sh_s)
        frame.alpha_composite(with_alpha(sh, intro), ((W - sh.width) // 2, int(cy + ph * s / 2 + 40 - sh.height / 2)))
        frame.alpha_composite(with_alpha(cur, intro), (px, py))

        d = ImageDraw.Draw(frame)
        for c in callouts:
            k = t - c["t"]
            if k < 0:
                continue
            ax = px + c["anchor"][0] * cur.width
            ay = py + c["anchor"][1] * cur.height
            right = c.get("side", "right") == "right"
            ty = int(H * c["y"])
            tw = c["tile_img"].width if c["tile_img"] is not None else 240
            tile_x = (W - tw + 4) if right else -16
            elbow_x = (tile_x + 26) if right else (tile_x + tw - 36)
            # stip
            r = 11 * ease_back(k / 0.25)
            d.ellipse([ax - r, ay - r, ax + r, ay + r], outline=accent, width=4, fill=(255, 255, 255))
            # lijn: van stip schuin naar hoogte van label, dan horizontaal
            lp = ease_out((k - 0.1) / 0.35)
            if lp > 0:
                ly = ty - 18
                p1 = (ax + (12 if right else -12), ay)
                p2 = (ax + (40 if right else -40), ly)
                p3 = (elbow_x, ly)
                seg1 = math.dist(p1, p2)
                seg2 = math.dist(p2, p3)
                L = (seg1 + seg2) * lp
                if L <= seg1:
                    f = L / seg1
                    d.line([p1, (p1[0] + (p2[0] - p1[0]) * f, p1[1] + (p2[1] - p1[1]) * f)], fill=accent, width=3)
                else:
                    f = (L - seg1) / max(seg2, 1)
                    d.line([p1, p2, (p2[0] + (p3[0] - p2[0]) * f, ly)], fill=accent, width=3)
            # label en tegel
            pk = ease_back((k - 0.35) / 0.3)
            if pk > 0:
                lab = c["label_img"]
                lx = tile_x + 26 if right else max(8, tile_x + tw - 36 - lab.width + 10)
                frame.alpha_composite(with_alpha(lab, min(1, pk)), (lx, ty - lab.height - 26))
                if c["tile_img"] is not None:
                    tl = scaled(c["tile_img"], max(0.05, min(pk, 1.0)))
                    cx_ = tile_x + tw // 2
                    frame.alpha_composite(tl, (cx_ - tl.width // 2, ty - 10 + (c["tile_img"].height - tl.height) // 2))
                d = ImageDraw.Draw(frame)

        for st, en, img in caps:
            if st <= t < en:
                frame.alpha_composite(img, ((W - img.width) // 2, int(H * 0.80)))
        if end_img is not None and t >= end_card["t"]:
            a = ease_out((t - end_card["t"]) / 0.3)
            frame.alpha_composite(with_alpha(end_img, a), ((W - end_img.width) // 2, int(H * 0.86)))

        enc.stdin.write(frame.convert("RGB").tobytes())
    enc.stdin.close()
    enc.wait()

    # geluid erbij
    inputs, filters = [], []
    if spec.get("voiceover"):
        inputs += ["-i", str(base / spec["voiceover"])]
    if spec.get("music"):
        inputs += ["-i", str(base / spec["music"])]
    if not inputs:
        tmp.replace(out)
    else:
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(tmp)] + inputs
        if spec.get("voiceover") and spec.get("music"):
            cmd += ["-filter_complex", "[2:a]volume=0.18[m];[1:a][m]amix=inputs=2:duration=first[a]", "-map", "0:v", "-map", "[a]"]
        else:
            cmd += ["-map", "0:v", "-map", "1:a"]
        cmd += ["-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", str(dur), "-shortest", str(out)]
        subprocess.run(cmd, check=True)
        tmp.unlink()
    print(out)


if __name__ == "__main__":
    main(sys.argv[1])
