"""Create transparent leaf "specimen" images from real PlantVillage photos for the web UI.

For every class it picks the 3 best-framed leaves (whole leaf in frame, solid outline, sharp), removes the
background with the same GrabCut detector the app uses (src/cv_analysis.py), softens the edge and saves a
transparent WebP into static/img/specimens/<class-slug>-<n>.webp.

Source photos: PlantVillage (Hughes & Salathe, 2015). Nothing is generated or painted: these are real leaves.
Run:  python scripts/make_specimens.py        (needs data/raw/plantvillage, see scripts/download_datasets.sh)
"""
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import config  # noqa: E402
from src.cv_analysis import detect_leaf  # noqa: E402
from src.knowledge import slugify  # noqa: E402

OUT = ROOT / "static" / "img" / "specimens"
UPSCALE = 2


def strip_shadow(img_bgr: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Remove the grey photo background fringe and cast shadow that GrabCut keeps on the leaf edge."""
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    S, V = hsv[..., 1], hsv[..., 2]
    shadow = ((V < 95) & (S < 85)) | ((S < 30) & (V > 105))          # dark grey shadow / light grey background
    edge_zone = cv2.dilate(255 - cv2.erode(mask, np.ones((25, 25), np.uint8)), np.ones((3, 3), np.uint8)) > 0
    cleaned = np.where(shadow & edge_zone, 0, mask).astype(np.uint8)  # only strip near the outline, keep dark lesions inside
    cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(cleaned)
    if n > 1:
        cleaned = np.where(lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])), 255, 0).astype(np.uint8)
    cnts, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = np.zeros_like(cleaned)
    cv2.drawContours(out, cnts, -1, 255, cv2.FILLED)                  # fill holes
    return out


def cutout(img_bgr: np.ndarray):
    """Return (RGBA image cropped to the leaf, quality dict) or (None, None) if the leaf is not usable."""
    big = cv2.resize(img_bgr, None, fx=UPSCALE, fy=UPSCALE, interpolation=cv2.INTER_LANCZOS4)
    mask, _ = detect_leaf(big)
    mask = strip_shadow(big, mask)
    h, w = mask.shape
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None, None
    c = max(cnts, key=cv2.contourArea)
    area, hull = cv2.contourArea(c), cv2.contourArea(cv2.convexHull(c))
    x, y, bw, bh = cv2.boundingRect(c)
    hsv = cv2.cvtColor(big, cv2.COLOR_BGR2HSV)                       # residual shadow / background along the outline?
    band = (mask > 0) & (cv2.erode(mask, np.ones((15, 15), np.uint8)) == 0)
    greyish = (hsv[..., 2] < 80) | ((hsv[..., 0] >= 100) & (hsv[..., 0] <= 165) & (hsv[..., 1] > 15))   # near-black shadow or lilac/blue-grey cast
    q = {"coverage": area / (h * w), "solidity": area / max(hull, 1), "margin": min(x, y, w - x - bw, h - y - bh),
         "shadow": float((greyish & band).sum() / max(band.sum(), 1)),
         "sharp": cv2.Laplacian(cv2.cvtColor(big, cv2.COLOR_BGR2GRAY), cv2.CV_64F)[mask > 0].var()}
    alpha = cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))      # drop the grey background halo
    alpha = cv2.GaussianBlur(alpha, (0, 0), 1.6)                                          # soft, natural edge
    rgba = np.dstack([big, alpha])
    pad = 6
    x0, y0, x1, y1 = max(x - pad, 0), max(y - pad, 0), min(x + bw + pad, w), min(y + bh + pad, h)
    return rgba[y0:y1, x0:x1], q


def good(q):
    return q and 0.26 <= q["coverage"] <= 0.72 and q["solidity"] >= 0.80 and q["margin"] >= 6


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[1:])            # optional: class names to (re)build, e.g.  python scripts/make_specimens.py "Late Blight"
    for folder, cls in config.PLANTVILLAGE_MAP.items():
        if only and cls not in only:
            continue
        every = sorted((config.RAW_DIR / "plantvillage" / folder).iterdir())
        files = every[::max(1, len(every) // 40)]
        scored = []
        for f in files:
            img = cv2.imread(str(f))
            if img is None:
                continue
            rgba, q = cutout(img)
            if good(q):
                scored.append((q, f, rgba))
        # keep the sharper half, then prefer the cleanest outline (least leftover photo shadow)
        sharp_cut = np.median([t[0]["sharp"] for t in scored]) if scored else 0
        scored = sorted([t for t in scored if t[0]["sharp"] >= sharp_cut], key=lambda t: t[0]["shadow"])
        # pick 3 that are visually different (skip near-identical shots of the same leaf)
        picked, thumbs = [], []
        for q, f, rgba in scored:
            t = cv2.resize(cv2.cvtColor(rgba[..., :3], cv2.COLOR_BGR2GRAY), (16, 16)).astype(float)
            if all(np.abs(t - o).mean() > 14 for o in thumbs):
                picked.append((f, rgba)); thumbs.append(t)
            if len(picked) == 3:
                break
        for i, (f, rgba) in enumerate(picked, 1):
            name = OUT / f"{slugify(cls)}-{i}.webp"
            cv2.imwrite(str(name), rgba, [cv2.IMWRITE_WEBP_QUALITY, 90])
        print(f"{cls:32s} candidates={len(scored):3d} saved={len(picked)}", [p[0].name[:18] for p in picked])


if __name__ == "__main__":
    main()
