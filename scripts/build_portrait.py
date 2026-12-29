"""
Converts Sarthak's GitHub avatar into a crisp GitSkins-style halftone / dot-matrix
portrait JSON payload for pure-vector SVG rendering.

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
    req = urllib.request.Request(AVATAR_URL, headers={"User-Agent": "SarthakProfileBot/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r, open(tmp, "wb") as f:
        f.write(r.read())
    im = Image.open(tmp).convert("RGB")
    try:
        os.remove(tmp)
    except OSError:
        pass
    return im


def build_portrait(im: Image.Image, grid_n: int = 44):
    # Slightly zoom/crop so head & shoulders fill the tactical reticle nicely
    w, h = im.size
    crop_margin_x = int(w * 0.04)
    crop_top = int(h * 0.01)
    crop_bottom = int(h * 0.97)
    im_crop = im.crop((crop_margin_x, crop_top, w - crop_margin_x, crop_bottom))

    # Resize with high-quality resampling to grid_n x grid_n
    small = im_crop.resize((grid_n, grid_n), Image.Resampling.LANCZOS)
    arr = np.array(small, dtype=np.float32)

    # Sample background crimson color from top-left and top-right corners
    bg_samples = np.concatenate([
        arr[:4, :4].reshape(-1, 3),
        arr[:4, -4:].reshape(-1, 3),
    ], axis=0)
    bg_rgb = np.median(bg_samples, axis=0)  # ~[199, 14, 45]

    # Foreground mask: pixels far from flat crimson backdrop
    dist = np.linalg.norm(arr - bg_rgb[None, None, :], axis=2)
    # Also detect strong pure-red background even in slightly shaded bottom corners
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    is_red_bg = (dist < 62.0) | ((r > 135) & (r - g > 95) & (r - b > 75) & (g < 65))
    fg_mask = (~is_red_bg).astype(np.float32)

    # Compute perceptual luminance + local edge boost for glasses/eyes/jawline clarity
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0

    # Normalize luminance across foreground pixels only so skin/eyes/hair have maximum dynamic range
    fg_vals = lum[fg_mask > 0.5]
    p5, p96 = np.percentile(fg_vals, [5, 96])
    lum_norm = np.clip((lum - p5) / max(p96 - p5, 0.01), 0.0, 1.0)
    # Subtle S-curve contrast boost
    lum_norm = np.clip(lum_norm ** 0.92, 0.0, 1.0)

    # Detect edge of foreground silhouette for subtle crimson/cyan tactical rim
    pad = np.pad(fg_mask, 1, mode="constant", constant_values=0)
    neighbors = (
        pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]
    ) / 4.0
    is_rim = (fg_mask > 0.5) & (neighbors < 0.95)

    # Detect cool blue specular glare on the glasses lenses!
    is_glint = (fg_mask > 0.5) & (b > 155) & (b > g * 0.92) & (lum_norm > 0.58)

    # Build circular-chamfered dot matrix (like GitSkins octagonal/circular frame)
    cx = (grid_n - 1) / 2.0
    cy = (grid_n - 1) / 2.0
    max_r = grid_n * 0.505

    dots = []
    for row in range(grid_n):
        for col in range(grid_n):
            dx = col - cx
            dy = row - cy
            radial = math.hypot(dx, dy)
            # Chamfered square / radar frame cut (like Image 3 Anthony Fu frame!)
            if radial > max_r * 1.08:
                continue
            # Also trim extreme corners slightly for sleek HUD octagon silhouette
            if abs(dx) + abs(dy) > grid_n * 0.72:
                continue

            if fg_mask[row, col] < 0.5:
                # Background cyber dot matrix — subtle cool-slate uniform grid fading near rim
                edge_fade = max(0.0, min(1.0, 1.0 - (radial / (max_r * 1.12)) ** 2.2))
                # Keep neat uniform matrix dots in background (signature GitSkins look)
                op = round(0.16 + 0.24 * edge_fade, 2)
                rad = round(0.85 + 0.35 * edge_fade, 2)
                dots.append([col, row, rad, op, 0])  # kind 0 = bg matrix
            else:
                v = float(lum_norm[row, col])
                if is_glint[row, col]:
                    # Bright cyan-white glasses reflection highlight
                    rad = round(1.55 + 0.55 * v, 2)
                    op = round(0.82 + 0.18 * v, 2)
                    dots.append([col, row, rad, op, 2])  # kind 2 = cyan glint
                elif is_rim[row, col]:
                    # Tactical red-team rim highlight on silhouette edge
                    rad = round(1.1 + 0.65 * max(v, 0.35), 2)
                    op = round(0.55 + 0.35 * max(v, 0.3), 2)
                    dots.append([col, row, rad, op, 3])  # kind 3 = crimson rim
                else:
                    # Portrait face/hair/glasses: dark hair/frames drop small & dim,
                    # lit skin/eyes/nose/smile shine crisp bright silver-white!
                    if v < 0.14:
                        # Dark wavy hair / frames / collar -> subtle textured slate dots
                        rad = round(0.75 + v * 2.1, 2)
                        op = round(0.24 + v * 1.1, 2)
                        dots.append([col, row, rad, op, 4])  # kind 4 = deep shadow/hair
                    else:
                        rad = round(0.80 + 1.38 * (v ** 0.85), 2)
                        op = round(0.32 + 0.68 * (v ** 0.8), 2)
                        dots.append([col, row, rad, op, 1])  # kind 1 = portrait light

    payload = {
        "grid": grid_n,
        "dots": dots,
    }
    return payload


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else None
    im = load_avatar(src)
    data = build_portrait(im, grid_n=44)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
    print(f"Wrote {len(data['dots'])} portrait dots to {OUT_PATH} ({os.path.getsize(OUT_PATH)} bytes)")
