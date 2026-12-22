"""Build reports/LeafCare_AI_Project_Report.pdf from the real result files and genuine screenshots.

Run:  python scripts/build_report.py
"""
import json
import sys
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import config  # noqa: E402

R = ROOT / "reports"
OUT = R / "LeafCare_AI_Project_Report.pdf"
GREEN, DARK, MINT = colors.HexColor("#2b8a57"), colors.HexColor("#0e2e20"), colors.HexColor("#e8f3ea")

ev = json.loads(config.EVAL_JSON.read_text())
ev1 = json.loads((R / "archive_v1" / "evaluation_v1_cap600.json").read_text())
data = json.loads(config.DATA_REPORT_JSON.read_text())
hist = json.loads(config.TRAIN_HISTORY_JSON.read_text())
cvv = json.loads((R / "cv_validation.json").read_text())
best_epoch = max(range(len(hist)), key=lambda i: hist[i]["val_accuracy"])

ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["BodyText"], fontName="Helvetica", fontSize=10, leading=14.5, spaceAfter=6)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.5, leading=11.5, textColor=colors.HexColor("#4a6355"))
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.5, leading=11, spaceAfter=0)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=16, textColor=DARK, spaceBefore=10, spaceAfter=8)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=12, textColor=GREEN, spaceBefore=8, spaceAfter=4)
CAP = ParagraphStyle("cap", parent=SMALL, alignment=TA_CENTER, spaceAfter=10)
BUL = ParagraphStyle("bul", parent=BODY, leftIndent=14, bulletIndent=2, spaceAfter=3)


def P(t, s=BODY): return Paragraph(t, s)
def bullets(items): return [Paragraph(t, BUL, bulletText="-") for t in items]
def pct(x): return f"{x * 100:.1f}%"


def table(rows, widths, header=True, font=8.5):
    t = Table([[Paragraph(str(c), CELL) for c in r] for r in rows], colWidths=widths, repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#c9dccd")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), MINT)]
    t.setStyle(TableStyle(style))
    return t


def fit_image(path, max_w=16.5 * cm, max_h=21 * cm):
    w, h = PILImage.open(path).size
    s = min(max_w / w, max_h / h)
    return Image(str(path), width=w * s, height=h * s)


def architecture_figure(path):
    fig, ax = plt.subplots(figsize=(10, 4.6)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 4.6)
    def box(x, y, w, h, text, fc="#e8f3ea"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.12", fc=fc, ec="#2b8a57", lw=1.4))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.5, color="#0e2e20")
    def arrow(x1, y1, x2, y2): ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="->", color="#17432f", lw=1.3))
    box(0.1, 1.9, 1.5, 0.9, "Browser\nupload / camera", "#bfe46f")
    box(2.1, 1.9, 1.6, 0.9, "Flask app\n(app.py)")
    box(4.3, 3.3, 2.5, 0.9, "Pre-processing + MobileNetV2\n(TensorFlow / Keras)")
    box(4.3, 1.9, 2.5, 0.9, "OpenCV analysis\nleaf mask, spots, colour,\ntexture, severity")
    box(4.3, 0.5, 2.5, 0.9, "Knowledge base\ndisease info, prevention, care")
    box(7.3, 1.9, 1.3, 0.9, "SQLite\nscan history")
    box(8.8, 1.9, 1.1, 0.9, "Results\ndashboard", "#bfe46f")
    for a in [(1.6, 2.35, 2.1, 2.35), (3.7, 2.55, 4.3, 3.7), (3.7, 2.35, 4.3, 2.35), (3.7, 2.15, 4.3, 0.95),
              (6.8, 3.7, 7.6, 2.8), (6.8, 2.35, 7.3, 2.35), (6.8, 0.95, 7.6, 1.9), (8.6, 2.35, 8.8, 2.35)]:
        arrow(*a)
    ax.text(5, 4.45, "LeafCare AI - system architecture", ha="center", fontsize=11, fontweight="bold", color="#0e2e20")
    fig.savefig(path, dpi=170, bbox_inches="tight"); plt.close(fig)


def footer(canvas, doc):
    canvas.saveState(); canvas.setFont("Helvetica", 8); canvas.setFillColor(colors.HexColor("#7b9185"))
    canvas.drawString(2 * cm, 1.2 * cm, "LeafCare AI - Project report"); canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build():
    arch = R / "figures" / "architecture.png"; architecture_figure(arch)
    s = []
    # ---------------- title ----------------
    s += [Spacer(1, 5 * cm), P("LeafCare AI", ParagraphStyle("t", parent=H1, fontSize=34, leading=42, textColor=DARK, alignment=TA_CENTER)),
          P("Intelligent Plant Disease and Leaf Health Detection", ParagraphStyle("st", parent=H2, fontSize=16, leading=22, alignment=TA_CENTER)),
          Spacer(1, 1 * cm), P("Tomato leaf disease classification with MobileNetV2, OpenCV leaf analysis and a Flask web application",
                               ParagraphStyle("c", parent=BODY, alignment=TA_CENTER, fontSize=12)),
          Spacer(1, 6 * cm), P(f"Project report - {date.today():%d %B %Y}", ParagraphStyle("d", parent=BODY, alignment=TA_CENTER)),
          P("All numbers in this report were produced by the code in this project. Nothing was invented or estimated by hand.",
            ParagraphStyle("n", parent=SMALL, alignment=TA_CENTER)), PageBreak()]

    # ---------------- abstract & intro ----------------
    s += [P("1. Abstract", H1),
          P(f"LeafCare AI is a working web application that classifies a photo of a tomato leaf into one of 10 classes (healthy plus nine "
            f"diseases or pest damage), reports a confidence score, estimates how much of the leaf is affected using OpenCV, and gives "
            f"prevention and care advice. A MobileNetV2 transfer-learning model was trained on {data['selected_total']} genuine images from PlantVillage and "
            f"PlantDoc. On {ev['test_images']} held-out test images it reached <b>{pct(ev['accuracy'])}</b> accuracy (macro F1 {pct(ev['macro_f1'])}). "
            f"Accuracy was {pct(ev['per_source']['plantvillage']['accuracy'])} on lab photos but only {pct(ev['per_source']['plantdoc']['accuracy'])} on the "
            f"{ev['per_source']['plantdoc']['n']} field photos, which is the main limitation of the system."),
          P("2. Introduction and objectives", H1),
          P("Tomato crops lose yield to leaf diseases that are often noticed late. The objective was to build a complete, understandable "
            "student-level system covering the whole pipeline: data collection, data cleaning, model training, evaluation, computer-vision "
            "analysis, a web interface, testing and documentation, using real data and honest metrics."),
          *bullets(["Detect healthy and diseased tomato leaves from an uploaded or camera image.",
                    "Classify 10 categories and show the confidence score and top alternatives.",
                    "Estimate affected area and severity (Low / Moderate / High) with OpenCV and explain its limits.",
                    "Provide disease information, prevention tips and care recommendations.",
                    "Store scan history and show a dashboard."]), PageBreak()]

    # ---------------- architecture ----------------
    s += [P("3. System architecture", H1), fit_image(arch, 17 * cm, 9 * cm),
          P("Figure 1. A scan flows from the browser to Flask. The same image is classified by the neural network and analysed by OpenCV. "
            "The result is combined with the knowledge base, saved to SQLite and displayed.", CAP),
          P("Technology stack", H2),
          P("Python 3.12, TensorFlow/Keras (MobileNetV2), OpenCV, NumPy, Pandas, scikit-learn, scikit-image, Matplotlib, Flask, SQLite, HTML, CSS "
            "and vanilla JavaScript. The code is split into small modules (data preparation, model, training, evaluation, prediction, "
            "OpenCV analysis, knowledge base, database) so each part can be read and tested separately."),
          P("4. Methodology", H1), P("4.1 Dataset creation", H2),
          P("Images came from two public GitHub repositories: <b>PlantVillage</b> (spMohanty/PlantVillage-Dataset, raw colour images) and "
            "<b>PlantDoc</b> (pratikkayal/PlantDoc-Dataset). Original files are kept untouched in <font face='Courier'>data/raw</font>. "
            "The preparation script (<font face='Courier'>src/data_prep.py</font>) performs these steps:"),
          *bullets(["Reads every image and rejects unreadable or corrupted files.",
                    "Removes exact duplicates with an MD5 hash and near duplicates with an 8x8 difference hash.",
                    f"Balances classes by keeping at most {data['max_per_class']} images per class. All PlantDoc field photos are kept; PlantVillage fills the remainder.",
                    f"Centre-crops to a square and resizes to {data['image_size']} x {data['image_size']} pixels.",
                    "Creates a stratified 70 / 15 / 15 train / validation / test split per class and source.",
                    "Writes <font face='Courier'>data/metadata.csv</font> (path, label, class id, split, source, original file, MD5)."]),
          P("Augmentation (flip, rotation, zoom, brightness, contrast) is applied on the fly during training only."), PageBreak()]

    # ---------------- dataset tables ----------------
    cl = data["cleaning"]
    s += [P("5. Dataset details", H1),
          P("Cleaning results", H2),
          table([["Source", "Images found", "Corrupted", "Exact duplicates", "Near duplicates", "Clean and unique"]] +
                [[k, v.get("found", 0), v.get("corrupted", 0), v.get("exact_duplicates", 0), v.get("near_duplicates", 0), v.get("clean_unique", 0)] for k, v in cl.items()],
                [3.2 * cm, 2.6 * cm, 2.2 * cm, 2.9 * cm, 2.9 * cm, 3 * cm]),
          Spacer(1, 8), P("Final dataset per class", H2),
          table([["Class", "Train", "Validation", "Test", "Total", "PlantDoc (field)", "PlantVillage (lab)"]] +
                [[c, data["per_class_split"][c]["train"], data["per_class_split"][c]["val"], data["per_class_split"][c]["test"],
                  sum(data["per_class_split"][c].values()), data["per_class_source"][c].get("plantdoc", 0), data["per_class_source"][c].get("plantvillage", 0)]
                 for c in config.CLASS_NAMES], [5 * cm, 1.6 * cm, 2 * cm, 1.5 * cm, 1.6 * cm, 2.6 * cm, 2.6 * cm]),
          Spacer(1, 8), P("Honest notes about the data", H2),
          *bullets(["<b>Tomato Mosaic Virus</b> has only 427 genuine images (373 PlantVillage + 54 PlantDoc), fewer than the other classes. "
                    "No images were fabricated to fill the gap; class weights are used instead.",
                    "<b>Spider Mite Damage</b> has only 2 PlantDoc field photos and <b>Target Spot</b> has none, because PlantDoc does not include that class.",
                    "PlantVillage photos are taken on plain backgrounds, PlantDoc photos are taken in the field. The two sources are very different.",
                    "PlantVillage contains several photos per leaf and leaf IDs are not published, so train and test sets may share a leaf. "
                    "Test accuracy can therefore be somewhat optimistic."]), PageBreak()]

    # ---------------- model ----------------
    s += [P("6. Model and training", H1),
          P("The classifier is MobileNetV2 (width multiplier 0.5, 128 x 128 input, ImageNet-pretrained backbone) followed by global average pooling, "
            "dropout 0.3 and a 10-way softmax layer. It was chosen because it is accurate for its size: the saved model is "
            f"{ev['model_file_mb']} MB and predicts on a CPU in well under a second. Scaling and augmentation layers are inside the model, "
            "so the web app feeds it plain 0-255 RGB images."),
          P("Training used two phases on a single CPU core:"),
          *bullets(["<b>Phase 1:</b> backbone frozen, only the new classifier trained, 3 epochs, learning rate 1e-3.",
                    "<b>Phase 2:</b> last 100 backbone layers unfrozen (BatchNorm layers kept frozen), 12 epochs, learning rate 1e-4.",
                    "Adam optimiser, batch size 32, class-balanced sample weights, and PlantDoc field photos weighted 2.5x because they are scarce.",
                    f"The checkpoint with the best <i>validation</i> accuracy was kept (epoch {best_epoch + 1} of {len(hist)}, validation accuracy "
                    f"{pct(hist[best_epoch]['val_accuracy'])}). Training accuracy kept rising after that while validation accuracy did not, "
                    "which is overfitting, so the later epochs were not used. The test set was used only once, for the final evaluation."]),
          P("An earlier training run (v1) used up to 600 images per class, 50 unfrozen layers and no field-photo weighting. It scored "
            f"{pct(ev1['accuracy'])} on its own {ev1['test_images']}-image test set ({pct(ev1['per_source']['plantvillage']['accuracy'])} lab, "
            f"{pct(ev1['per_source']['plantdoc']['accuracy'])} field). The final model (v2) uses the larger dataset and settings above. The two test sets are not identical, "
            "so the comparison is indicative only."),
          fit_image(R / "figures" / "training_curves.png", 16.5 * cm, 6.5 * cm),
          P("Figure 2. Training and validation accuracy and loss for all 15 epochs (dashed line: start of fine-tuning).", CAP), PageBreak()]

    # ---------------- results ----------------
    s += [P("7. Evaluation results", H1),
          P(f"All values below come from <font face='Courier'>python -m src.evaluate</font> run on the {ev['test_images']}-image test split."),
          table([["Metric", "Value"], ["Accuracy", pct(ev["accuracy"])], ["Macro precision", pct(ev["macro_precision"])],
                 ["Macro recall", pct(ev["macro_recall"])], ["Macro F1-score", pct(ev["macro_f1"])],
                 [f"Accuracy, PlantVillage lab photos (n={ev['per_source']['plantvillage']['n']})", pct(ev["per_source"]["plantvillage"]["accuracy"])],
                 [f"Accuracy, PlantDoc field photos (n={ev['per_source']['plantdoc']['n']})", pct(ev["per_source"]["plantdoc"]["accuracy"])]],
                [10 * cm, 4 * cm]),
          Spacer(1, 8),
          table([["Class", "Precision", "Recall", "F1-score", "Test images"]] +
                [[c, pct(v["precision"]), pct(v["recall"]), pct(v["f1"]), v["support"]] for c, v in ev["per_class"].items()],
                [6 * cm, 2.6 * cm, 2.6 * cm, 2.6 * cm, 2.6 * cm]),
          Spacer(1, 8), fit_image(R / "figures" / "confusion_matrix.png", 11.5 * cm, 9.2 * cm),
          P("Figure 3. Confusion matrix on the test set.", CAP)]
    worst = sorted(ev["per_class"].items(), key=lambda kv: kv[1]["recall"])[:2]
    s += [P(f"The weakest recall is for {worst[0][0]} ({pct(worst[0][1]['recall'])}) and {worst[1][0]} ({pct(worst[1][1]['recall'])}). "
            "Diseases with similar brown spots (Early Blight, Target Spot, Septoria Leaf Spot, Bacterial Spot) are the most often confused. "
            f"The gap between lab ({pct(ev['per_source']['plantvillage']['accuracy'])}) and field ({pct(ev['per_source']['plantdoc']['accuracy'])}) accuracy shows that the model "
            "does not yet generalise well to real outdoor photos; more field images would be the most useful improvement."), PageBreak()]

    # ---------------- computer vision ----------------
    s += [P("8. Computer vision analysis", H1),
          P("<font face='Courier'>src/cv_analysis.py</font> analyses the leaf with classical OpenCV methods:"),
          *bullets(["<b>Leaf detection:</b> GrabCut segmentation (with a saturation-threshold fallback), the largest region is kept and holes are filled.",
                    "<b>Colour analysis:</b> pixels inside the leaf are classified in HSV space as healthy green or not; the non-green share is split into yellowing, brown and dark tissue. K-means gives the dominant colours.",
                    "<b>Disease spots:</b> connected components of the non-green mask after morphological opening/closing, ignoring tiny specks and thin veins.",
                    "<b>Texture:</b> grey-level co-occurrence matrix (homogeneity, contrast, energy) and Laplacian variance.",
                    "<b>Severity:</b> affected-area percentage below 10% is Low, below 25% Moderate, otherwise High."]),
          P("<b>Limitations.</b> Severity is only a colour-based estimate. It is not a scientifically confirmed measurement. Shadows, glare, soil, "
            "natural ageing and camera colour change the result, and the thresholds were tuned by hand on this dataset. "
            "Because no ground-truth severity labels exist, the estimate was checked for plausibility only, on 20 PlantVillage test images per class:"),
          table([["Class", "Median affected area", "Low", "Moderate", "High"]] +
                [[c, f"{v['median_affected_percent']}%", v["severity_counts"]["Low"], v["severity_counts"]["Moderate"], v["severity_counts"]["High"]] for c, v in cvv.items()],
                [6 * cm, 3.6 * cm, 2 * cm, 2.3 * cm, 2 * cm]),
          Spacer(1, 6),
          P(f"The median affected area is highest for Late Blight ({cvv['Late Blight']['median_affected_percent']}%) and Tomato Mosaic Virus ({cvv['Tomato Mosaic Virus']['median_affected_percent']}%) "
            f"and lowest for Bacterial Spot ({cvv['Bacterial Spot']['median_affected_percent']}%), whose spots are tiny. For Healthy leaves the median is "
            f"{cvv['Healthy']['median_affected_percent']}% and only {cvv['Healthy']['severity_counts']['Low']} of 20 were rated Low, so the estimate is noisy and should be read as a rough guide.")]
    s.append(PageBreak())

    # ---------------- screenshots ----------------
    s += [P("9. Web application (genuine screenshots)", H1),
          P("The screenshots below were captured from the running application with a real browser (Playwright / Chromium). The scans shown "
            "were made with real images from the test split and the screens display the model's real outputs. The interface is an editorial \"field journal\" design: forest green, sage and ivory with clay accents, Newsreader and Hanken Grotesk type, a top navigation (full-screen menu on phones), "
            "hairline-ruled layouts, and real leaf specimen photographs (PlantVillage, background removed). Motion uses GSAP and Lenis (bundled locally): split-word headlines, scroll reveals, parallax and stroke-drawn botanical illustrations, with reduced-motion support. "
            "The design layer is presentation only; the backend, database and APIs are unchanged.")]
    shots = [("01a_home_hero", "Home: hero with real leaf specimens and a live example analysis."),
             ("01_dashboard", "Home and dashboard: field notebook, how it works, the ten conditions, honest accuracy numbers."),
             ("02_scanner_empty", "Leaf image scanner (empty state) with upload, drag-and-drop and camera capture."),
             ("03_scanner_preview", "Scanner after an image has been chosen."),
             ("04_result", "Disease prediction results: class, confidence, top matches, lesion overlay slider and recommendations."),
             ("05_analysis", "Leaf health analysis: segmentation, severity scale, colour breakdown and texture."),
             ("06_disease_guide", "Disease information and care recommendations (guide)."),
             ("07_disease_detail", "Disease detail page with symptoms, causes, prevention and care."),
             ("08_history", "Scan history with filters, export and delete."),
             ("09_about", "About project page with dataset and real model metrics."),
             ("10_mobile_result", "Result page on a phone-sized screen."),
             ("11_mobile_home", "Home page on a phone-sized screen."),
             ("12_mobile_menu", "Full-screen mobile menu.")]
    for name, cap in shots:
        s += [KeepTogether([fit_image(R / "screenshots" / f"{name}.png", 16 * cm, 19.5 * cm), P(cap, CAP)]), PageBreak()]

    # ---------------- testing, limitations, conclusion ----------------
    s += [P("10. Testing", H1),
          P("<font face='Courier'>tests/test_app.py</font> runs 9 end-to-end tests with real test-split images against a temporary database. All 9 passed:"),
          *bullets(["All pages load with an empty database, and all 10 disease pages load.",
                    "Upload of Healthy, Late Blight and Yellow Leaf Curl Virus images returns a valid class, confidence, severity, stored files and probabilities that sum to 100%; at least 2 of 3 clear lab photos are classified correctly.",
                    "Result and analysis pages render; camera (base64) upload works.",
                    "Invalid input is rejected: no file, a non-image file, a wrong extension and a missing scan (404).",
                    "History filtering, CSV export, delete (including image files) and clear-all work; the dashboard reflects the stored scans."]),
          P("11. Limitations", H1),
          *bullets([f"Field-photo accuracy is low ({pct(ev['per_source']['plantdoc']['accuracy'])} on {ev['per_source']['plantdoc']['n']} images) and the field test set is small, so that number is itself uncertain.",
                    "Possible optimistic test score because PlantVillage contains multiple photos of the same leaf.",
                    "Only tomato leaves are supported; other plants or non-leaf images still receive a tomato class.",
                    "Tomato Mosaic Virus has fewer images, Spider Mite Damage has 2 field photos and Target Spot has none.",
                    "Severity is a rough colour-based estimate, not a confirmed measurement.",
                    "Images are processed at 128 x 128 pixels to keep training feasible on one CPU core; fine detail is lost.",
                    "The ImageNet backbone weights came from a community GitHub release rather than the official Keras download.",
                    "The app is meant for local use and has no authentication or CSRF protection."]),
          P("12. Conclusion and future work", H1),
          P(f"LeafCare AI delivers a complete, working pipeline from raw public datasets to a usable web application, with an honest evaluation. "
            f"The model classifies clean tomato leaf images well ({pct(ev['per_source']['plantvillage']['accuracy'])}) but struggles on real field photos "
            f"({pct(ev['per_source']['plantdoc']['accuracy'])}). Future work: collect many more field photos, train at higher resolution on a GPU, split by leaf ID to remove leakage, "
            "add Grad-CAM explanations and an 'unknown / not a tomato leaf' class, and validate severity against expert-scored images."),
          P("13. References", H1),
          *bullets(["Hughes, D. P. and Salathe, M. (2015). An open access repository of images on plant health to enable the development of mobile disease diagnostics. arXiv:1511.08060.",
                    "Singh, D. et al. (2020). PlantDoc: A dataset for visual plant disease detection. CoDS-COMAD 2020.",
                    "Sandler, M. et al. (2018). MobileNetV2: Inverted residuals and linear bottlenecks. CVPR 2018.",
                    "Rother, C., Kolmogorov, V. and Blake, A. (2004). GrabCut: Interactive foreground extraction using iterated graph cuts. SIGGRAPH 2004.",
                    "Haralick, R. M. et al. (1973). Textural features for image classification. IEEE Trans. SMC."])]

    SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2 * cm,
                      title="LeafCare AI - Project Report", author="LeafCare AI project").build(s, onFirstPage=lambda c, d: None, onLaterPages=footer)
    print("wrote", OUT, OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    build()
