"""
Converts Sarthak's GitHub avatar into a high-definition 48x48 GitSkins-style
halftone dot-matrix portrait payload for pure-vector SVG rendering.

Run locally whenever the GitHub avatar changes:
    python scripts/build_portrait.py [path_to_avatar]
"""

import json
import math
import os
import sys
import urllib.request
from PIL import Image, ImageEnhance, ImageFilter
import numpy as np

AVATAR_URL = "https://avatars.githubusercontent.com/u/179834303?v=4"
OUT_PATH = os.path.join(os.path.dirname(__file__), "portrait_dots.json")


def load_avatar(src_path=None):
    if src_path and os.path.exists(src_path):
        return Image.open(src_path).convert("RGB")
    tmp = os.path.join(os.path.dirname(__file__), "_avatar_tmp.jpg")
    req = urllib.request.Request(AVATAR_URL, headers={"User-Agent": "SarthakProfileBot/2.0"})
    with urllib.request.urlopen(req, timeout=20) as r, open(tmp, "wb") as f:
        f.write(r.read())
    im = Image.open(tmp).convert("RGB")
    try:
        os.remove(tmp)
    except OSError:
        pass
    return im


def build_portrait(im: Image.Image, grid_n: int = 48):
    w, h = im.size
    crop_margin_x = int(w * 0.035)
    crop_top = int(h * 0.01)
    crop_bottom = int(h * 0.96)
    im_crop = im.crop((crop_margin_x, crop_top, w - crop_margin_x, crop_bottom))

    # Light micro-sharpening before downsample so glasses frames, eyes & smile read crisply
    im_sharp = im_crop.filter(ImageFilter.UnsharpMask(radius=1.8, percent=115, threshold=3))
    im_sharp = ImageEnhance.Contrast(im_sharp).enhance(1.08)

    small = im_sharp.resize((grid_n, grid_n), Image.Resampling.LANCZOS)
    arr = np.array(small, dtype=np.float32)

    # Sample uniform crimson backdrop from top corners
    bg_samples = np.concatenate([
        arr[:4, :4].reshape(-1, 3),
        arr[:4, -4:].reshape(-1, 3),
    ], axis=0)
    bg_rgb = np.median(bg_samples, axis=0)

    dist = np.linalg.norm(arr - bg_rgb[None, None, :], axis=2)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    is_red_bg = (dist < 60.0) | ((r > 135) & (r - g > 92) & (r - b > 72) & (g < 68))
    fg_mask = (~is_red_bg).astype(np.float32)

    # Perceptual luminance normalized strictly across foreground pixels
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    fg_vals = lum[fg_mask > 0.5]
    p4, p96 = np.percentile(fg_vals, [4, 96])
    lum_norm = np.clip((lum - p4) / max(p96 - p4, 0.01), 0.0, 1.0)
    lum_norm = np.clip(lum_norm ** 0.90, 0.0, 1.0)

    # Foreground silhouette rim detection
    pad = np.pad(fg_mask, 1, mode="constant", constant_values=0)
    neighbors = (
        pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]
    ) / 4.0
    is_rim = (fg_mask > 0.5) & (neighbors < 0.95)

    # Cool blue-violet lens specular highlights on glasses
    is_glint = (fg_mask > 0.5) & (b > 152) & (b > g * 0.90) & (lum_norm > 0.54)

    cx = (grid_n - 1) / 2.0
    cy = (grid_n - 1) / 2.0
    max_r = grid_n * 0.505

    dots = []
    for row in range(grid_n):
        for col in range(grid_n):
            dx = col - cx
            dy = row - cy
            radial = math.hypot(dx, dy)
            if radial > max_r * 1.07:
                continue
            if abs(dx) + abs(dy) > grid_n * 0.72:
                continue

            if fg_mask[row, col] < 0.5:
                edge_fade = max(0.0, min(1.0, 1.0 - (radial / (max_r * 1.12)) ** 2.3))
                op = round(0.14 + 0.24 * edge_fade, 2)
                rad = round(0.75 + 0.35 * edge_fade, 2)
                dots.append([col, row, rad, op, 0])  # bg cyber matrix
            else:
                v = float(lum_norm[row, col])
                if is_glint[row, col]:
                    rad = round(1.42 + 0.52 * v, 2)
                    op = round(0.84 + 0.16 * v, 2)
                    dots.append([col, row, rad, op, 2])  # cyan lens glint
                elif is_rim[row, col]:
                    rad = round(1.02 + 0.58 * max(v, 0.35), 2)
                    op = round(0.58 + 0.35 * max(v, 0.3), 2)
                    dots.append([col, row, rad, op, 3])  # crimson tactical rim
                elif v < 0.15:
                    # Wavy hair & glasses frames -> subtle structured slate texture
                    rad = round(0.72 + v * 2.0, 2)
                    op = round(0.26 + v * 1.1, 2)
                    dots.append([col, row, rad, op, 4])  # shadow/hair
                else:
                    rad = round(0.74 + 1.28 * (v ** 0.85), 2)
                    op = round(0.32 + 0.68 * (v ** 0.8), 2)
                    dots.append([col, row, rad, op, 1])  # bright portrait light

    return {"grid": grid_n, "dots": dots}


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else None
    im = load_avatar(src)
    data = build_portrait(im, grid_n=48)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
    print(f"Wrote {len(data['dots'])} portrait dots ({data['grid']}x{data['grid']}) to {OUT_PATH} ({os.path.getsize(OUT_PATH)} bytes)")
