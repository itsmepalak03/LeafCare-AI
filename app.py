"""LeafCare AI - Flask web application.

Run:  python app.py        then open http://127.0.0.1:5000
"""
import base64
import csv
import io
import json
import threading
import uuid
from pathlib import Path

import cv2
import numpy as np
from flask import (Flask, Response, abort, flash, jsonify, redirect, render_template, request, url_for)
from PIL import Image, UnidentifiedImageError

import config
from src import db, knowledge
from src.cv_analysis import SEVERITY_LIMITS, SEVERITY_HIGH, SEVERITY_LOW, analyze_leaf
from src.predict import predict_image

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = config.MAX_UPLOAD_MB * 1024 * 1024
app.secret_key = "leafcare-local-dev-key"      # local use only; change before any public deployment
_predict_lock = threading.Lock()               # TensorFlow predict is not meant for parallel calls


# --------------------------------------------------------------------------- helpers
def load_json(path: Path, default=None):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def model_summary() -> dict:
    """Real numbers from the evaluation run (empty if the model has not been evaluated)."""
    ev = load_json(config.EVAL_JSON, {})
    return {
        "accuracy": round(ev.get("accuracy", 0) * 100, 1),
        "macro_f1": round(ev.get("macro_f1", 0) * 100, 1),
        "test_images": ev.get("test_images", 0),
        "size_mb": ev.get("model_file_mb", 0),
        "per_source": {k: round(v["accuracy"] * 100, 1) for k, v in ev.get("per_source", {}).items()},
        "per_source_n": {k: v["n"] for k, v in ev.get("per_source", {}).items()},
    }


def read_upload() -> Image.Image:
    """Get a PIL image from a file upload or a base64 camera capture. Raises ValueError on bad input."""
    file = request.files.get("image")
    if file and file.filename:
        if Path(file.filename).suffix.lower() not in config.ALLOWED_EXT:
            raise ValueError("Unsupported file type. Please upload a JPG, PNG, WEBP or BMP image.")
        raw = file.read()
    elif request.form.get("image_data"):
        try:
            raw = base64.b64decode(request.form["image_data"].split(",")[-1])
        except Exception:
            raise ValueError("The camera image could not be read. Please try again.")
    else:
        raise ValueError("No image received. Choose a file or take a photo first.")
    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
    except (UnidentifiedImageError, OSError):
        raise ValueError("This file is not a readable image.")
    if min(img.size) < 64:
        raise ValueError("The image is too small. Use a photo at least 64 x 64 pixels.")
    return img


def save_jpg(path: Path, bgr: np.ndarray):
    cv2.imwrite(str(path), bgr, [cv2.IMWRITE_JPEG_QUALITY, 90])


def run_scan(pil_img: Image.Image) -> int:
    """Full pipeline: classify, analyse with OpenCV, store files and a database row."""
    from PIL import ImageOps
    pil_img = ImageOps.exif_transpose(pil_img).convert("RGB")
    pil_img.thumbnail((1024, 1024))
    with _predict_lock:
        prediction = predict_image(pil_img)
    bgr = cv2.cvtColor(np.asarray(pil_img), cv2.COLOR_RGB2BGR)
    analysis = analyze_leaf(bgr)

    stem = uuid.uuid4().hex[:12]
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    files = {"original": f"{stem}.jpg", "overlay": f"{stem}_overlay.jpg", "mask": f"{stem}_mask.jpg"}
    save_jpg(config.UPLOAD_DIR / files["original"], analysis.pop("original"))
    save_jpg(config.UPLOAD_DIR / files["overlay"], analysis.pop("overlay"))
    save_jpg(config.UPLOAD_DIR / files["mask"], analysis.pop("mask"))
    return db.add_scan(files["original"], files["overlay"], files["mask"], prediction, analysis)


def remove_files(row):
    for key in ("original_file", "overlay_file", "mask_file"):
        if row and row.get(key):
            (config.UPLOAD_DIR / row[key]).unlink(missing_ok=True)


@app.template_filter("pct")
def pct(value):
    return f"{value:.1f}%"


@app.context_processor
def inject_globals():
    return {"disclaimer": knowledge.GENERAL_DISCLAIMER, "sev_low": SEVERITY_LOW, "sev_high": SEVERITY_HIGH}


# --------------------------------------------------------------------------- pages
@app.route("/")
def dashboard():
    stats = db.dashboard_stats()
    recent = db.list_scans(limit=5)
    max_class = max([c["count"] for c in stats["by_class"]], default=1)
    max_day = max([d["count"] for d in stats["per_day"]] + [1])
    return render_template("dashboard.html", page="dashboard", stats=stats, recent=recent,
                           max_class=max_class, max_day=max_day, model=model_summary())


@app.route("/scan")
def scan():
    return render_template("scan.html", page="scan", max_mb=config.MAX_UPLOAD_MB)


@app.post("/api/scan")
def api_scan():
    try:
        scan_id = run_scan(read_upload())
    except ValueError as err:
        return jsonify(error=str(err)), 400
    return jsonify(id=scan_id, url=url_for("result", scan_id=scan_id))


@app.route("/result/<int:scan_id>")
def result(scan_id):
    scan = db.get_scan(scan_id) or abort(404)
    info = knowledge.DISEASES[scan["predicted"]]
    return render_template("result.html", page="scan", scan=scan, info=info,
                           slug=knowledge.slugify(scan["predicted"]),
                           advice=knowledge.severity_advice(scan["predicted"], scan["severity"]),
                           model=model_summary())


@app.route("/analysis/<int:scan_id>")
def analysis(scan_id):
    scan = db.get_scan(scan_id) or abort(404)
    return render_template("analysis.html", page="scan", scan=scan, a=scan["analysis"],
                           limits=SEVERITY_LIMITS, slug=knowledge.slugify(scan["predicted"]))


@app.route("/diseases")
def diseases():
    return render_template("diseases.html", page="diseases", items=knowledge.all_diseases())


@app.route("/diseases/<slug>")
def disease_detail(slug):
    d = knowledge.get_disease(slug) or abort(404)
    seen = len(db.list_scans(label=d["name"]))
    return render_template("disease_detail.html", page="diseases", d=d, seen=seen, items=knowledge.all_diseases())


@app.route("/history")
def history():
    label, severity = request.args.get("label") or None, request.args.get("severity") or None
    return render_template("history.html", page="history", scans=db.list_scans(label=label, severity=severity),
                           label=label, severity=severity, classes=config.CLASS_NAMES)


@app.post("/history/<int:scan_id>/delete")
def delete_scan(scan_id):
    remove_files(db.delete_scan(scan_id))
    flash("Scan deleted.")
    return redirect(request.referrer or url_for("history"))


@app.post("/history/clear")
def clear_history():
    for row in db.clear_all():
        remove_files(row)
    flash("Scan history cleared.")
    return redirect(url_for("history"))


@app.route("/history/export.csv")
def export_csv():
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["id", "date", "prediction", "confidence_percent", "severity", "affected_percent"])
    for s in db.list_scans():
        writer.writerow([s["id"], s["created_at"], s["predicted"], s["confidence"], s["severity"], s["affected_percent"]])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=leafcare_scans.csv"})


@app.route("/about")
def about():
    return render_template("about.html", page="about", model=model_summary(),
                           ev=load_json(config.EVAL_JSON, {}), data=load_json(config.DATA_REPORT_JSON, {}),
                           classes=config.CLASS_NAMES)


@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", page="", code=404, message="That page or scan does not exist."), 404


@app.errorhandler(413)
def too_large(_):
    return jsonify(error=f"The file is larger than {config.MAX_UPLOAD_MB} MB."), 413


db.init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
