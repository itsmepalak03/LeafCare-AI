"""Sanity-check the OpenCV severity estimate on real test images (no ground truth exists for severity).

For each class it reports the median "affected area" and how severity labels are distributed. A useful
estimate should be low for Healthy leaves and higher for strongly symptomatic classes.
Run:  python -m src.cv_validation
"""
import json

import cv2
import pandas as pd

import config
from src.cv_analysis import analyze_leaf

PER_CLASS = 20


def main():
    df = pd.read_csv(config.METADATA_CSV)
    df = df[(df.split == "test") & (df.source == "plantvillage")]
    rows = []
    for cls in config.CLASS_NAMES:
        for _, r in df[df.class_label == cls].sample(PER_CLASS, random_state=7, replace=False).iterrows():
            a = analyze_leaf(cv2.imread(str(config.BASE_DIR / r.original_file)))
            rows.append({"class": cls, "affected": a["affected_percent"], "severity": a["severity"], "spots": a["spot_count"]})
    d = pd.DataFrame(rows)
    out = {}
    for cls in config.CLASS_NAMES:
        g = d[d["class"] == cls]
        out[cls] = {"n": len(g), "median_affected_percent": round(float(g.affected.median()), 1),
                    "mean_spots": round(float(g.spots.mean()), 1),
                    "severity_counts": {s: int((g.severity == s).sum()) for s in ("Low", "Moderate", "High")}}
    (config.BASE_DIR / "reports" / "cv_validation.json").write_text(json.dumps(out, indent=2))
    print(pd.DataFrame(out).T[["median_affected_percent", "mean_spots", "severity_counts"]])


if __name__ == "__main__":
    main()
