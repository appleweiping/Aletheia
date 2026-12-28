#!/usr/bin/env python3
r"""Build publication-ready 300-DPI `assets/aletheia-framework.png` (`19_Aletheia` GitHub README)
from the native AI-generated diagram (`assets/aletheia_native_image_base.jpg`),
applying only the 2 verified surgical micro-arrow polishes from the 200%-zoomed dual audit
while keeping all 9 dashed borders, typography, math, and clean regions 100% untouched:
1. Top middle callout `Hub Flood & Contradiction` 3-node signed-tension triangle:
   add the missing matching arrowhead on the left `+` edge `(533.0, 281.5) -> (524.3, 299.2)`.
2. Stage 2 `Signed Tension & Supersession` (`Audit`) 3-node signed-tension triangle:
   add the missing matching arrowhead on the left `+` edge `(433.5, 531.0) -> (422.3, 549.2)`.
"""

from __future__ import annotations

import math
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


REPO = Path(__file__).resolve().parents[1]
ASSETS_DIR = REPO / "assets"
BASE_IMG = ASSETS_DIR / "aletheia_native_image_base.jpg"
ARTIFACT_SRC = Path(
    r"C:\Users\admin\.gemini\antigravity\brain\e05f6ee8-fddd-49b5-879a-f350b17af9cd\aletheia_github_framework_v3_1798443408729.jpg"
)


def _draw_matching_arrowhead(
    canvas: Image.Image,
    p_start: tuple[float, float],
    p_tip: tuple[float, float],
    head_len: float = 7.6,
    half_w: float = 3.7,
    color: tuple[int, int, int] = (38, 49, 62),
) -> None:
    aa = 4
    pad = 12
    x0 = max(0, int(min(p_start[0], p_tip[0])) - pad)
    y0 = max(0, int(min(p_start[1], p_tip[1])) - pad)
    x1 = min(canvas.width, int(max(p_start[0], p_tip[0])) + pad)
    y1 = min(canvas.height, int(max(p_start[1], p_tip[1])) + pad)
    pw, ph = x1 - x0, y1 - y0

    dx = p_tip[0] - p_start[0]
    dy = p_tip[1] - p_start[1]
    dist = math.hypot(dx, dy)
    ux, uy = dx / dist, dy / dist
    nx, ny = -uy, ux

    tx, ty = (p_tip[0] - x0) * aa, (p_tip[1] - y0) * aa
    bx, by = tx - ux * head_len * aa, ty - uy * head_len * aa
    p1 = (tx, ty)
    p2 = (bx + nx * half_w * aa, by + ny * half_w * aa)
    p3 = (bx - nx * half_w * aa, by - ny * half_w * aa)

    sub = canvas.crop((x0, y0, x1, y1)).resize((pw * aa, ph * aa), Image.Resampling.LANCZOS)
    d = ImageDraw.Draw(sub)
    d.polygon([p1, p2, p3], fill=color)
    canvas.paste(sub.resize((pw, ph), Image.Resampling.LANCZOS), (x0, y0))


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    if not BASE_IMG.exists() and ARTIFACT_SRC.exists():
        shutil.copy2(ARTIFACT_SRC, BASE_IMG)
    if not BASE_IMG.exists():
        raise FileNotFoundError(f"Missing native base image: {BASE_IMG}")

    raw_im = Image.open(BASE_IMG).convert("RGB")
    arr = np.asarray(raw_im).copy()
    mx = arr.max(axis=2).astype(np.int32)
    mn = arr.min(axis=2).astype(np.int32)
    arr[(mn >= 249) & ((mx - mn) <= 4)] = 255

    canvas = Image.fromarray(arr)

    # 1. Top `Hub Flood & Contradiction` triangle left `+` edge arrowhead
    _draw_matching_arrowhead(canvas, (534.5, 281.0), (522.3, 302.6), head_len=7.8, half_w=3.8)

    # 2. Stage 2 `Audit` triangle left `+` edge arrowhead
    _draw_matching_arrowhead(canvas, (434.5, 531.0), (422.0, 552.8), head_len=8.0, half_w=3.9)

    # Clean 2x publication upscale (2688 x 1512 @ 300 DPI)
    out_w, out_h = canvas.width * 2, canvas.height * 2
    hi_im = canvas.resize((out_w, out_h), Image.Resampling.LANCZOS)
    hi_im = hi_im.filter(ImageFilter.UnsharpMask(radius=0.9, percent=75, threshold=3))

    hi_arr = np.asarray(hi_im).copy()
    mx = hi_arr.max(axis=2).astype(np.int32)
    mn = hi_arr.min(axis=2).astype(np.int32)
    hi_arr[(mn >= 250) & ((mx - mn) <= 4)] = 255
    final_im = Image.fromarray(hi_arr)

    dpi = 300
    out_png = ASSETS_DIR / "aletheia-framework.png"
    final_im.save(out_png, format="PNG", optimize=True, dpi=(dpi, dpi))
    print(f"Saved polished native Aletheia 19 GitHub framework: {out_png} ({final_im.size} @ {dpi} DPI)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
