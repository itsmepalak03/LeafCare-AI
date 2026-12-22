"""Central configuration for LeafCare AI. Every path and constant lives here."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# ---- data ----
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
METADATA_CSV = BASE_DIR / "data" / "metadata.csv"
DATA_REPORT_JSON = BASE_DIR / "reports" / "dataset_report.json"

IMG_SIZE = 128                 # model input size (pixels)
MAX_PER_CLASS = 1000           # cap per class so CPU training stays fast and balanced
SPLIT_RATIOS = (0.70, 0.15, 0.15)   # train / val / test
SEED = 42

# ---- classes (order = model output order) ----
CLASS_NAMES = [
    "Healthy", "Bacterial Spot", "Early Blight", "Late Blight", "Leaf Mold",
    "Septoria Leaf Spot", "Spider Mite Damage", "Target Spot",
    "Tomato Yellow Leaf Curl Virus", "Tomato Mosaic Virus",
]
# folder-safe names used for processed dataset directories
CLASS_SLUGS = [n.lower().replace(" ", "_") for n in CLASS_NAMES]

# PlantVillage folder name -> class name
PLANTVILLAGE_MAP = {
    "Tomato___healthy": "Healthy",
    "Tomato___Bacterial_spot": "Bacterial Spot",
    "Tomato___Early_blight": "Early Blight",
    "Tomato___Late_blight": "Late Blight",
    "Tomato___Leaf_Mold": "Leaf Mold",
    "Tomato___Septoria_leaf_spot": "Septoria Leaf Spot",
    "Tomato___Spider_mites Two-spotted_spider_mite": "Spider Mite Damage",
    "Tomato___Target_Spot": "Target Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": "Tomato Yellow Leaf Curl Virus",
    "Tomato___Tomato_mosaic_virus": "Tomato Mosaic Virus",
}
# PlantDoc folder name -> class name (PlantDoc has no Target Spot class)
PLANTDOC_MAP = {
    "Tomato leaf": "Healthy",
    "Tomato leaf bacterial spot": "Bacterial Spot",
    "Tomato Early blight leaf": "Early Blight",
    "Tomato leaf late blight": "Late Blight",
    "Tomato mold leaf": "Leaf Mold",
    "Tomato Septoria leaf spot": "Septoria Leaf Spot",
    "Tomato two spotted spider mites leaf": "Spider Mite Damage",
    "Tomato leaf yellow virus": "Tomato Yellow Leaf Curl Virus",
    "Tomato leaf mosaic virus": "Tomato Mosaic Virus",
}

# ---- model ----
MODELS_DIR = BASE_DIR / "models"
MODEL_PATH = MODELS_DIR / "leafcare_mobilenetv2.keras"
WEIGHTS_PATH = BASE_DIR / "weights" / "mnv2_0.5_128_no_top.h5"
MOBILENET_ALPHA = 0.5
TRAIN_HISTORY_JSON = BASE_DIR / "reports" / "training_history.json"
EVAL_JSON = BASE_DIR / "reports" / "evaluation.json"
FIG_DIR = BASE_DIR / "reports" / "figures"
BATCH_SIZE = 32

# ---- web app ----
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
DB_PATH = BASE_DIR / "instance" / "scans.db"
MAX_UPLOAD_MB = 8
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
LOW_CONFIDENCE = 0.60          # below this the UI warns the result is uncertain
