"""Prediction pipeline: image -> class probabilities. The model is loaded once and reused."""
import threading

import numpy as np
from PIL import Image, ImageOps

import config

_model = None
_lock = threading.Lock()


def get_model():
    global _model
    with _lock:
        if _model is None:
            import tensorflow as tf
            _model = tf.keras.models.load_model(config.MODEL_PATH, compile=False)
    return _model


def preprocess(pil_img: Image.Image) -> np.ndarray:
    """Same rule as dataset preparation: fix rotation, centre-crop to a square, resize."""
    img = ImageOps.exif_transpose(pil_img).convert("RGB")
    w, h = img.size
    s = min(w, h)
    left, top = (w - s) // 2, (h - s) // 2
    img = img.crop((left, top, left + s, top + s)).resize((config.IMG_SIZE, config.IMG_SIZE), Image.LANCZOS)
    return np.asarray(img, dtype="float32")


def predict_image(pil_img: Image.Image, top_k: int = 3) -> dict:
    """Return the predicted class, confidence and the top-k alternatives.

    Probabilities are averaged over the image and its mirror (simple test-time augmentation).
    """
    x = preprocess(pil_img)
    batch = np.stack([x, x[:, ::-1]])
    probs = get_model().predict(batch, verbose=0).mean(axis=0)
    order = np.argsort(-probs)[:top_k]
    top = [{"label": config.CLASS_NAMES[i], "probability": round(float(probs[i]) * 100, 1)} for i in order]
    return {
        "label": top[0]["label"],
        "confidence": top[0]["probability"],
        "top": top,
        "all": {config.CLASS_NAMES[i]: round(float(p) * 100, 2) for i, p in enumerate(probs)},
        "low_confidence": float(probs[order[0]]) < config.LOW_CONFIDENCE,
    }
