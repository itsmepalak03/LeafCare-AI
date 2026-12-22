"""Train the model in resumable chunks.

Phase 1 ("head"):     backbone frozen, only the new classifier is trained.
Phase 2 ("finetune"): last backbone layers unfrozen, small learning rate.

Each run stops after --budget seconds (finishing the current epoch) and saves
its state, so the command can simply be repeated until training reports DONE.
Run:  python -m src.train --head-epochs 3 --ft-epochs 8 --budget 230
"""
import argparse
import json
import time

import numpy as np
import tensorflow as tf
from sklearn.utils.class_weight import compute_class_weight

import config
from src.dataset import load_split
from src.model import build_model, set_finetune

STATE = config.BASE_DIR / "reports" / "training_state.json"
LAST = config.MODELS_DIR / "last_epoch.keras"


class Budget(tf.keras.callbacks.Callback):
    """Stop cleanly once the time budget is used up; log + save after each epoch."""

    def __init__(self, budget, phase, state):
        super().__init__()
        self.deadline, self.phase, self.state = time.time() + budget, phase, state

    def on_epoch_end(self, epoch, logs=None):
        hist = json.loads(config.TRAIN_HISTORY_JSON.read_text()) if config.TRAIN_HISTORY_JSON.exists() else []
        hist.append({"phase": self.phase, **{k: float(v) for k, v in logs.items()}})
        config.TRAIN_HISTORY_JSON.write_text(json.dumps(hist, indent=1))
        self.state["done"][self.phase] += 1
        self.state["best_val"] = max(self.state["best_val"], float(logs["val_accuracy"]))
        STATE.write_text(json.dumps(self.state))
        self.model.save(LAST)
        if time.time() > self.deadline:
            self.model.stop_training = True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--head-epochs", type=int, default=3)
    ap.add_argument("--ft-epochs", type=int, default=8)
    ap.add_argument("--budget", type=int, default=230)
    args = ap.parse_args()

    tf.keras.utils.set_random_seed(config.SEED)
    state = json.loads(STATE.read_text()) if STATE.exists() else {"done": {"head": 0, "finetune": 0}, "best_val": 0.0}
    if state["done"]["head"] >= args.head_epochs and state["done"]["finetune"] >= args.ft_epochs:
        print("DONE"); return

    x_tr, y_tr, df_tr = load_split("train")
    x_va, y_va, _ = load_split("val")
    cw = compute_class_weight("balanced", classes=np.arange(len(config.CLASS_NAMES)), y=y_tr)
    # per-image weights: balance classes, and give scarce real-world PlantDoc photos 2.5x weight
    sample_w = cw[y_tr] * np.where(df_tr["source"].to_numpy() == "plantdoc", 2.5, 1.0)
    print(f"train {x_tr.shape}, val {x_va.shape}, done so far {state['done']}")

    phase = "head" if state["done"]["head"] < args.head_epochs else "finetune"
    model = tf.keras.models.load_model(LAST) if LAST.exists() else build_model()
    if phase == "head":
        epochs_left, lr = args.head_epochs - state["done"]["head"], 1e-3
    else:
        set_finetune(model)
        epochs_left, lr = args.ft_epochs - state["done"]["finetune"], 1e-4
    model.compile(tf.keras.optimizers.Adam(lr), "sparse_categorical_crossentropy", metrics=["accuracy"])

    ckpt = tf.keras.callbacks.ModelCheckpoint(
        config.MODEL_PATH, monitor="val_accuracy", save_best_only=True,
        initial_value_threshold=state["best_val"] if config.MODEL_PATH.exists() else None)
    model.fit(x_tr, y_tr, validation_data=(x_va, y_va), epochs=epochs_left, batch_size=config.BATCH_SIZE,
              sample_weight=sample_w, callbacks=[ckpt, Budget(args.budget, phase, state)], verbose=2)

    finished = state["done"]["head"] >= args.head_epochs and state["done"]["finetune"] >= args.ft_epochs
    print("DONE" if finished else f"PAUSED (run again) - done so far {state['done']}, best val acc {state['best_val']:.4f}")


if __name__ == "__main__":
    main()
