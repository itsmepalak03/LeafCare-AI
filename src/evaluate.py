"""Evaluate the saved model on the held-out test split using real predictions only.

Creates: reports/evaluation.json, confusion matrix and training-curve figures.
Run:  python -m src.evaluate
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             precision_recall_fscore_support)

import config
from src.dataset import load_split


def plot_confusion(cm, path):
    cm_norm = cm / cm.sum(axis=1, keepdims=True)
    fig, ax = plt.subplots(figsize=(9, 7.5))
    im = ax.imshow(cm_norm, cmap="Greens", vmin=0, vmax=1)
    ax.set_xticks(range(len(config.CLASS_NAMES)), config.CLASS_NAMES, rotation=40, ha="right", fontsize=8)
    ax.set_yticks(range(len(config.CLASS_NAMES)), config.CLASS_NAMES, fontsize=8)
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=8,
                    color="white" if cm_norm[i, j] > 0.55 else "#1b3a2a")
    ax.set_xlabel("Predicted class"); ax.set_ylabel("True class")
    ax.set_title("Confusion matrix (test set, counts; colour = row-normalised)")
    fig.colorbar(im, fraction=0.04); fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def plot_history(path):
    hist = json.loads(config.TRAIN_HISTORY_JSON.read_text())
    ep = range(1, len(hist) + 1)
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, key, title in zip(axes, ("accuracy", "loss"), ("Accuracy", "Loss")):
        ax.plot(ep, [h[key] for h in hist], label="train", color="#2f7d4f")
        ax.plot(ep, [h["val_" + key] for h in hist], label="validation", color="#d9822b")
        n_head = sum(h["phase"] == "head" for h in hist)
        ax.axvline(n_head + 0.5, color="grey", ls="--", lw=1)
        ax.text(n_head + 0.7, ax.get_ylim()[0], "fine-tuning starts", fontsize=7, va="bottom", color="grey")
        ax.set_title(title); ax.set_xlabel("epoch"); ax.legend(); ax.grid(alpha=.25)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def main():
    model = tf.keras.models.load_model(config.MODEL_PATH)
    x, y, df = load_split("test")
    pred = model.predict(x, batch_size=64, verbose=0).argmax(1)
    labels = list(range(len(config.CLASS_NAMES)))
    p, r, f, s = precision_recall_fscore_support(y, pred, labels=labels, zero_division=0)
    cm = confusion_matrix(y, pred, labels=labels)
    per_source = {src: {"n": int(m.sum()), "accuracy": float(accuracy_score(y[m], pred[m]))}
                  for src in df["source"].unique() for m in [(df["source"] == src).to_numpy()]}
    macro = precision_recall_fscore_support(y, pred, average="macro", zero_division=0)[:3]
    result = {
        "test_images": int(len(y)),
        "accuracy": float(accuracy_score(y, pred)),
        "macro_precision": float(macro[0]), "macro_recall": float(macro[1]), "macro_f1": float(macro[2]),
        "per_class": {config.CLASS_NAMES[i]: {"precision": float(p[i]), "recall": float(r[i]),
                                              "f1": float(f[i]), "support": int(s[i])} for i in labels},
        "per_source": per_source,
        "confusion_matrix": cm.tolist(),
        "model_file_mb": round(config.MODEL_PATH.stat().st_size / 1e6, 2),
    }
    config.EVAL_JSON.write_text(json.dumps(result, indent=2))
    plot_confusion(cm, config.FIG_DIR / "confusion_matrix.png")
    plot_history(config.FIG_DIR / "training_curves.png")
    print(classification_report(y, pred, target_names=config.CLASS_NAMES, digits=3, zero_division=0))
    print("per source:", per_source, "| model MB:", result["model_file_mb"])


if __name__ == "__main__":
    main()
