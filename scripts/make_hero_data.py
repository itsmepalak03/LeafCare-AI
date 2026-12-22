"""Compute the REAL model output and lesion pin positions for the example leaves shown in the home-page hero.

Reads the original PlantVillage photo behind a specimen, runs the app's real prediction + OpenCV analysis, finds the
largest lesion patches inside the transparent specimen and writes static/img/hero/hero.json.
Run:  python scripts/make_hero_data.py
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import config  # noqa: E402
from src.cv_analysis import GREEN_H, GREEN_MIN_S, GREEN_MIN_V, analyze_leaf  # noqa: E402
from src.predict import predict_image  # noqa: E402

# specimen file -> (raw class folder, filename prefix of the source photo)
SOURCES = {
    "early-blight-1": ("Tomato___Early_blight", "b2b63d7c-d8f7-44ff"),
    "late-blight-1": ("Tomato___Late_blight", "44728e89-49f7-435e"),
    "septoria-leaf-spot-1": ("Tomato___Septoria_leaf_spot", "bd79204f-eef9-4a77"),
    "healthy-1": ("Tomato___healthy", "92d84132-33f5-4d01"),
}


def lesion_pins(rgba: np.ndarray, k: int = 3):
    """Centres of the k largest non-green patches inside the leaf, as fractions of the image size."""
    bgr, alpha = rgba[..., :3], rgba[..., 3]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    inner = cv2.erode((alpha > 200).astype(np.uint8) * 255, np.ones((15, 15), np.uint8)) > 0
    green = (hsv[..., 0] >= GREEN_H[0]) & (hsv[..., 0] <= GREEN_H[1]) & (hsv[..., 1] >= GREEN_MIN_S) & (hsv[..., 2] >= GREEN_MIN_V)
    les = (inner & ~green).astype(np.uint8) * 255
    les = cv2.morphologyEx(les, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    n, _, st, cen = cv2.connectedComponentsWithStats(les)
    order = sorted(range(1, n), key=lambda i: -st[i, cv2.CC_STAT_AREA])[:k]
    h, w = alpha.shape
    return [{"x": round(float(cen[i][0]) / w * 100, 1), "y": round(float(cen[i][1]) / h * 100, 1),
             "r": round(float(np.sqrt(st[i, cv2.CC_STAT_AREA] / np.pi)) / w * 100, 1)} for i in order]


def main():
    out = {}
    for spec, (folder, prefix) in SOURCES.items():
        src = next((config.RAW_DIR / "plantvillage" / folder).glob(prefix + "*"))
        pil = Image.open(src).convert("RGB")
        pred = predict_image(pil)
        ana = analyze_leaf(cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR))
        rgba = cv2.imread(str(ROOT / "static" / "img" / "specimens" / f"{spec}.webp"), cv2.IMREAD_UNCHANGED)
        out[spec] = {"source": src.name, "prediction": pred["label"], "confidence": pred["confidence"],
                     "affected_percent": ana["affected_percent"], "severity": ana["severity"], "pins": lesion_pins(rgba),
                     "size": [rgba.shape[1], rgba.shape[0]]}
        print(spec, "->", pred["label"], pred["confidence"], "| affected", ana["affected_percent"], ana["severity"], "| pins", len(out[spec]["pins"]), "| size", out[spec]["size"])
    (ROOT / "static" / "img" / "hero" / "hero.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
