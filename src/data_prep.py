"""Dataset preparation: raw PlantVillage + PlantDoc  ->  clean, balanced, split dataset.

Steps
  1. Scan every raw image. Reject unreadable / corrupted files.
  2. Remove exact duplicates (MD5) and near duplicates (8x8 difference hash).
  3. Cap each class at MAX_PER_CLASS so classes are balanced and CPU training is fast.
     All PlantDoc (field-photo) images are kept; PlantVillage fills the rest.
  4. Centre-crop to a square, resize to IMG_SIZE and save as JPEG in train/val/test folders.
  5. Write metadata.csv and a dataset_report.json with the real counts.

Raw datasets in data/raw are never modified.
Run:  python -m src.data_prep
"""
import hashlib
import json
import random
import shutil
from collections import defaultdict
from pathlib import Path

import pandas as pd
from PIL import Image

import config

VALID_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def md5_of(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def dhash_of(img: Image.Image) -> int:
    """64-bit difference hash: robust to resizing / small recompression."""
    small = img.convert("L").resize((9, 8), Image.BILINEAR)
    px = list(small.getdata())
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | (px[row * 9 + col] > px[row * 9 + col + 1])
    return bits


def square_resize(img: Image.Image, size: int) -> Image.Image:
    """Centre-crop to a square then resize (same rule is used at prediction time)."""
    img = img.convert("RGB")
    w, h = img.size
    s = min(w, h)
    left, top = (w - s) // 2, (h - s) // 2
    return img.crop((left, top, left + s, top + s)).resize((size, size), Image.LANCZOS)


def list_sources():
    """Yield (source, class_name, path) for every raw image we want to use."""
    for folder, cls in config.PLANTVILLAGE_MAP.items():
        for p in sorted((config.RAW_DIR / "plantvillage" / folder).iterdir()):
            if p.suffix.lower() in VALID_EXT:
                yield "plantvillage", cls, p
    for split in ("train", "test"):          # PlantDoc ships its own train/test folders
        for folder, cls in config.PLANTDOC_MAP.items():
            d = config.RAW_DIR / "plantdoc" / split / folder
            if d.exists():
                for p in sorted(d.iterdir()):
                    if p.suffix.lower() in VALID_EXT:
                        yield "plantdoc", cls, p


def scan_and_clean():
    """Return clean unique records + counters describing what was removed."""
    stats = {s: defaultdict(int) for s in ("plantvillage", "plantdoc")}
    seen_md5, seen_hash = set(), set()
    records = []
    # PlantDoc first so its field photos win when a duplicate exists in both sources
    items = sorted(list_sources(), key=lambda t: (t[0] != "plantdoc",))
    for source, cls, path in items:
        stats[source]["found"] += 1
        try:
            with Image.open(path) as im:
                im.verify()
            with Image.open(path) as im:
                im.draft("RGB", (320, 320))
                im.load()
                if min(im.size) < 32:
                    raise ValueError("image too small")
                h = dhash_of(im)
        except Exception:
            stats[source]["corrupted"] += 1
            continue
        m = md5_of(path)
        if m in seen_md5:
            stats[source]["exact_duplicates"] += 1
            continue
        if h in seen_hash:
            stats[source]["near_duplicates"] += 1
            continue
        seen_md5.add(m)
        seen_hash.add(h)
        stats[source]["clean_unique"] += 1
        records.append({"source": source, "class": cls, "path": path, "md5": m})
    return records, stats


def select_balanced(records):
    rng = random.Random(config.SEED)
    by_class = defaultdict(list)
    for r in records:
        by_class[r["class"]].append(r)
    chosen = []
    for cls in config.CLASS_NAMES:
        items = by_class[cls]
        pd_items = [r for r in items if r["source"] == "plantdoc"]
        pv_items = [r for r in items if r["source"] == "plantvillage"]
        rng.shuffle(pv_items)
        room = max(config.MAX_PER_CLASS - len(pd_items), 0)
        chosen += pd_items + pv_items[:room]
    return chosen


def assign_splits(chosen):
    """Stratified 70/15/15 split per (class, source) group."""
    rng = random.Random(config.SEED)
    groups = defaultdict(list)
    for r in chosen:
        groups[(r["class"], r["source"])].append(r)
    for items in groups.values():
        rng.shuffle(items)
        n = len(items)
        n_val = round(n * config.SPLIT_RATIOS[1])
        n_test = round(n * config.SPLIT_RATIOS[2])
        if n >= 3:                       # make sure tiny groups still reach every split
            n_val, n_test = max(n_val, 1), max(n_test, 1)
        for i, r in enumerate(items):
            r["split"] = "test" if i < n_test else "val" if i < n_test + n_val else "train"


def write_images(chosen):
    if config.PROCESSED_DIR.exists():
        shutil.rmtree(config.PROCESSED_DIR)
    counter = defaultdict(int)
    rows = []
    for r in chosen:
        slug = config.CLASS_SLUGS[config.CLASS_NAMES.index(r["class"])]
        counter[(slug, r["source"])] += 1
        name = f'{slug}_{r["source"][:2]}_{counter[(slug, r["source"])]:04d}.jpg'
        out_dir = config.PROCESSED_DIR / r["split"] / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        with Image.open(r["path"]) as im:
            square_resize(im, config.IMG_SIZE).save(out_dir / name, quality=92)
        rows.append({
            "image_path": str((out_dir / name).relative_to(config.BASE_DIR)),
            "class_label": r["class"],
            "class_id": config.CLASS_NAMES.index(r["class"]),
            "split": r["split"],
            "source": r["source"],
            "original_file": str(r["path"].relative_to(config.BASE_DIR)),
            "md5": r["md5"],
        })
    return pd.DataFrame(rows)


def main():
    print("Scanning raw images ...")
    records, stats = scan_and_clean()
    raw_available = defaultdict(int)
    for r in records:
        raw_available[r["class"]] += 1
    chosen = select_balanced(records)
    assign_splits(chosen)
    print(f"Writing {len(chosen)} processed images ...")
    df = write_images(chosen)
    df.to_csv(config.METADATA_CSV, index=False)

    split_table = (df.groupby(["class_label", "split"]).size().unstack(fill_value=0)
                   .reindex(config.CLASS_NAMES))
    source_table = (df.groupby(["class_label", "source"]).size().unstack(fill_value=0)
                    .reindex(config.CLASS_NAMES))
    report = {
        "image_size": config.IMG_SIZE,
        "max_per_class": config.MAX_PER_CLASS,
        "cleaning": {s: dict(v) for s, v in stats.items()},
        "clean_unique_available_per_class": {c: raw_available[c] for c in config.CLASS_NAMES},
        "selected_total": int(len(df)),
        "per_class_split": split_table.to_dict(orient="index"),
        "per_class_source": source_table.to_dict(orient="index"),
        "notes": [
            "PlantDoc has no Target Spot images; that class is PlantVillage only.",
            "PlantDoc Spider Mite Damage has only 2 genuine images.",
            "PlantVillage images are lab photos on plain backgrounds; PlantDoc are field photos.",
            "PlantVillage has several photos per leaf and leaf IDs are not published, so "
            "train/test images of the same leaf may exist. Test accuracy can be optimistic.",
        ],
    }
    config.DATA_REPORT_JSON.write_text(json.dumps(report, indent=2))
    print(json.dumps(report["cleaning"], indent=2))
    print(split_table.assign(total=split_table.sum(axis=1)))
    print(source_table)


if __name__ == "__main__":
    main()
