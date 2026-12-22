"""Helpers that load the processed dataset into NumPy arrays."""
import numpy as np
import pandas as pd
from PIL import Image

import config


def load_split(split: str):
    """Return (images uint8 [N,H,W,3], labels int [N], metadata DataFrame) for a split."""
    df = pd.read_csv(config.METADATA_CSV)
    df = df[df["split"] == split].reset_index(drop=True)
    images = np.stack([
        np.asarray(Image.open(config.BASE_DIR / p).convert("RGB")) for p in df["image_path"]
    ])
    return images, df["class_id"].to_numpy(), df
