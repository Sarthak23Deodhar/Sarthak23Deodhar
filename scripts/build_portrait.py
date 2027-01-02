"""
Converts Sarthak's GitHub avatar into a crisp 58x58 monochromatic printmaking
stipple engraving payload for pure-vector dual-theme SVG rendering.

Outputs pure foreground tonal luminance [col, row, v] in [0.0, 1.0]:
- Dark mode renders positive silverpoint luminance (bone dots on matte carbon).
- Light mode renders inverted printmaking ink halftone (carbon dots on archival paper).

Run locally whenever the GitHub avatar changes:
    python scripts/build_portrait.py [path_to_avatar]
"""

import json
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
    req = urllib.request.Request(AVATAR_URL, headers={"User-Agent": "SarthakProfileBot/4.0"})
    with urllib.request.urlopen(req, timeout=20) as r, open(tmp, "wb") as f:
        f.write(r.read())
    im = Image.open(tmp).convert("RGB")
    try:
        os.remove(tmp)
    except OSError:
        pass
    return im


def build_portrait(im: Image.Image, grid_n: int = 58):
    w, h = im.size
    crop_x0 = int(w * 0.04)
    crop_x1 = int(w * 0.96)
    crop_y0 = int(h * 0.01)
    crop_y1 = int(h * 0.96)
    im_crop = im.crop((crop_x0, crop_y0, crop_x1, crop_y1))

    # Crisp facial feature edge definition (glasses rims, eyes, eyebrows, smile, hair locks)
    im_sharp = im_crop.filter(ImageFilter.UnsharpMask(radius=2.0, percent=135, threshold=2))
    im_sharp = ImageEnhance.Contrast(im_sharp).enhance(1.10)

    small = im_sharp.resize((grid_n, grid_n), Image.Resampling.LANCZOS)
    arr = np.array(small, dtype=np.float32)

    # Sample flat crimson backdrop from top corners
    bg_samples = np.concatenate([
        arr[:4, :4].reshape(-1, 3),
        arr[:4, -4:].reshape(-1, 3),
    ], axis=0)
    bg_rgb = np.median(bg_samples, axis=0)

    dist = np.linalg.norm(arr - bg_rgb[None, None, :], axis=2)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    is_red_bg = (dist < 64.0) | ((r > 132.0) & ((r - g) > 88.0) & ((r - b) > 68.0) & (g < 70.0))
    fg_raw = (~is_red_bg).astype(np.int32)

    # Morphological boundary cleanup: drop isolated pixels with < 2 orthogonal foreground neighbors
    # to eliminate any residual red background halo on the silhouette edge
    pad = np.pad(fg_raw, 1, mode="constant", constant_values=0)
    ortho_neighbors = pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]
    fg_mask = (fg_raw == 1) & (ortho_neighbors >= 2)

    # Perceptual luminance normalized across foreground pixels only
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    fg_vals = lum[fg_mask]
    p4, p96 = np.percentile(fg_vals, [4, 96])
    lum_norm = np.clip((lum - p4) / max(p96 - p4, 0.01), 0.0, 1.0)
    lum_norm = np.clip(lum_norm ** 0.92, 0.0, 1.0)

    cx = (grid_n - 1) / 2.0
    cy = (grid_n - 1) / 2.0

    dots = []
    for row in range(grid_n):
        for col in range(grid_n):
            if abs(col - cx) > 27.0 or abs(row - cy) > 27.0:
                continue
            if not fg_mask[row, col]:
                continue
            v = round(float(lum_norm[row, col]), 3)
            dots.append([col, row, v])

    return {"grid": grid_n, "dots": dots}


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else None
    im = load_avatar(src)
    data = build_portrait(im, grid_n=58)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
    print(f"Wrote {len(data['dots'])} monochrome stipple dots ({data['grid']}x{data['grid']}) to {OUT_PATH} ({os.path.getsize(OUT_PATH)} bytes)")
