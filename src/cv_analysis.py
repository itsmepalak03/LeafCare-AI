"""OpenCV leaf analysis: leaf detection, colour, lesion spots, texture, severity.

IMPORTANT: everything here is a simple image-processing estimate based on colour
thresholds. It is NOT a laboratory or agronomist measurement. Shadows, glare,
background colours and camera white balance all change the numbers.
"""
import cv2
import numpy as np
from skimage.feature import graycomatrix, graycoprops

# ---- tunable thresholds (OpenCV HSV: H 0-179, S 0-255, V 0-255) ----
GREEN_H = (30, 95)
GREEN_MIN_S, GREEN_MIN_V = 25, 28
YELLOW_H = (20, 35)
MIN_SPOT_PIXELS = 20                    # ignore specks smaller than this (at 384 px working size)
SEVERITY_LOW, SEVERITY_HIGH = 10.0, 25.0   # affected-area % cut-offs
WORK_SIZE = 384


def _resize(img_bgr: np.ndarray, max_side: int = WORK_SIZE) -> np.ndarray:
    h, w = img_bgr.shape[:2]
    scale = max_side / max(h, w)
    return cv2.resize(img_bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)


def _largest_component(mask: np.ndarray) -> np.ndarray:
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if n <= 1:
        return mask
    biggest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    return np.where(labels == biggest, 255, 0).astype(np.uint8)


def detect_leaf(img_bgr: np.ndarray):
    """Return (mask uint8 0/255, method). GrabCut first, colour fallback if it looks wrong."""
    h, w = img_bgr.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    rect = (int(w * 0.04), int(h * 0.04), int(w * 0.92), int(h * 0.92))
    method = "grabcut"
    try:
        bgd, fgd = np.zeros((1, 65)), np.zeros((1, 65))
        cv2.grabCut(img_bgr, mask, rect, bgd, fgd, 4, cv2.GC_INIT_WITH_RECT)
        leaf = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    except cv2.error:
        leaf = np.zeros((h, w), np.uint8)
    coverage = leaf.mean() / 255
    if coverage < 0.12 or coverage > 0.985:      # GrabCut failed -> use saturation threshold
        method = "saturation"
        sat = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)[:, :, 1]
        _, leaf = cv2.threshold(cv2.GaussianBlur(sat, (5, 5), 0), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        if leaf.mean() / 255 < 0.12:             # still nothing -> treat the whole frame as leaf
            leaf, method = np.full((h, w), 255, np.uint8), "whole-image"
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    leaf = cv2.morphologyEx(leaf, cv2.MORPH_CLOSE, k)
    leaf = _largest_component(leaf)
    # fill holes (lesions can be holes in the colour mask)
    contours, _ = cv2.findContours(leaf, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(leaf)
    cv2.drawContours(filled, contours, -1, 255, thickness=cv2.FILLED)
    return cv2.erode(filled, np.ones((3, 3), np.uint8)), method


def _dominant_colors(pixels_bgr: np.ndarray, k: int = 3):
    data = np.float32(pixels_bgr[:: max(1, len(pixels_bgr) // 4000)])
    if len(data) < k:
        return []
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(data, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    shares = np.bincount(labels.ravel(), minlength=k) / len(labels)
    out = []
    for i in np.argsort(-shares):
        b, g, r = centers[i].astype(int)
        out.append({"hex": f"#{r:02x}{g:02x}{b:02x}", "share": round(float(shares[i]) * 100, 1)})
    return out


def _texture(gray: np.ndarray, leaf_mask: np.ndarray) -> dict:
    ys, xs = np.where(leaf_mask > 0)
    crop = gray[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
    m = leaf_mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1] > 0
    crop[~m] = int(crop[m].mean())                         # neutral fill outside the leaf
    q = (crop // 4).astype(np.uint8)                        # 64 grey levels
    glcm = graycomatrix(q, distances=[2], angles=[0, np.pi / 2], levels=64, symmetric=True, normed=True)
    contrast = float(graycoprops(glcm, "contrast").mean())
    homog = float(graycoprops(glcm, "homogeneity").mean())
    energy = float(graycoprops(glcm, "energy").mean())
    rough = float(cv2.Laplacian(gray, cv2.CV_64F)[leaf_mask > 0].var())
    if homog >= 0.75:
        label = "Smooth and uniform"
    elif homog >= 0.68:
        label = "Moderately mottled"
    else:
        label = "Highly irregular"
    return {"contrast": round(contrast, 2), "homogeneity": round(homog, 3), "energy": round(energy, 3),
            "roughness": round(rough, 1), "label": label}


def analyze_leaf(img_bgr: np.ndarray) -> dict:
    """Run the full analysis. Returns numbers plus 'overlay' / 'mask' images (BGR uint8)."""
    img = _resize(img_bgr)
    leaf, method = detect_leaf(img)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    H, S, V = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    leaf = cv2.erode(leaf, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))   # drop edge shadow band
    inside = leaf > 0
    leaf_px = max(int(inside.sum()), 1)

    green = (H >= GREEN_H[0]) & (H <= GREEN_H[1]) & (S >= GREEN_MIN_S) & (V >= GREEN_MIN_V)
    yellow = (H >= YELLOW_H[0]) & (H < YELLOW_H[1]) & (S >= 50) & (V >= 90)
    lesion = inside & ~green
    lesion = cv2.morphologyEx(lesion.astype(np.uint8) * 255, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))   # removes thin veins
    lesion = cv2.morphologyEx(lesion, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
    lesion &= inside

    n, labels, stats, _ = cv2.connectedComponentsWithStats(lesion.astype(np.uint8), connectivity=8)
    spot_areas = [int(a) for a in stats[1:, cv2.CC_STAT_AREA] if a >= MIN_SPOT_PIXELS]
    keep = np.zeros_like(lesion)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= MIN_SPOT_PIXELS:
            keep |= labels == i
    lesion = keep

    affected = 100.0 * lesion.sum() / max(leaf_px, 1)
    yellow_pct = 100.0 * (yellow & inside & lesion).sum() / max(leaf_px, 1)
    dark_pct = 100.0 * ((V < 70) & inside & lesion).sum() / max(leaf_px, 1)
    brown_pct = max(affected - yellow_pct - dark_pct, 0.0)
    green_pct = 100.0 * (green & inside).sum() / max(leaf_px, 1)

    if affected < SEVERITY_LOW:
        severity = "Low"
    elif affected < SEVERITY_HIGH:
        severity = "Moderate"
    else:
        severity = "High"

    leaf_bgr = img[inside]
    mean_bgr = leaf_bgr.mean(axis=0)
    result = {
        "leaf_detection": method,
        "leaf_area_percent_of_image": round(100.0 * leaf_px / inside.size, 1),
        "affected_percent": round(float(affected), 1),
        "green_percent": round(float(green_pct), 1),
        "yellow_percent": round(float(yellow_pct), 1),
        "brown_percent": round(float(brown_pct), 1),
        "dark_percent": round(float(dark_pct), 1),
        "spot_count": len(spot_areas),
        "mean_spot_percent": round(100.0 * np.mean(spot_areas) / max(leaf_px, 1), 2) if spot_areas else 0.0,
        "largest_spot_percent": round(100.0 * max(spot_areas) / max(leaf_px, 1), 2) if spot_areas else 0.0,
        "severity": severity,
        "mean_rgb": [int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0])],
        "dominant_colors": _dominant_colors(leaf_bgr),
        "texture": _texture(gray, leaf),
    }

    # ---- visual outputs ----
    overlay = img.copy()
    tint = np.zeros_like(img)
    tint[lesion] = (40, 60, 230)                                  # red-ish (BGR)
    overlay = np.where(lesion[..., None], cv2.addWeighted(img, 0.45, tint, 0.55, 0), overlay)
    cnts, _ = cv2.findContours(leaf, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(overlay, cnts, -1, (110, 227, 160), 2)
    mask_vis = np.zeros_like(img)
    mask_vis[inside] = (95, 160, 70)
    mask_vis[lesion] = (40, 60, 230)
    result["overlay"], result["mask"], result["original"] = overlay.astype(np.uint8), mask_vis, img
    return result


SEVERITY_LIMITS = (
    "Severity is estimated only from the share of leaf pixels that are not healthy green. "
    "It is a rough guide, not a confirmed measurement. Shadows, glare, soil or a busy background, "
    "natural ageing and camera colour can raise or lower the number."
)
