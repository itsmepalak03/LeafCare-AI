# 🌿 LeafCare AI – Tomato Leaf Disease Detection

**LeafCare AI** is an AI-powered web application that detects tomato leaf diseases and analyzes leaf health using Deep Learning and Computer Vision.

Upload a tomato leaf image to get disease predictions, confidence scores, estimated severity, prevention tips and treatment recommendations.

## ✨ Key Features

- **10-Class Disease Detection:** Identifies healthy leaves and nine disease or pest-damage categories.
- **Confidence Score:** Displays prediction confidence and alternative results.
- **Leaf Health Analysis:** Uses OpenCV to estimate affected leaf area and severity (Low, Moderate, High).
- **Care Recommendations:** Provides disease information, prevention and management tips.
- **Dashboard & History:** Stores previous scans and displays scan history.
- **Responsive UI:** Clean, modern interface for desktop and mobile devices.

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| AI/ML | TensorFlow, Keras, MobileNetV2 |
| Computer Vision | OpenCV, NumPy |
| Backend | Flask, SQLite |
| Frontend | HTML, CSS, JavaScript |
| Data Analysis | Pandas, Scikit-learn, Matplotlib |

## 📊 Model Performance

Evaluated on 1,414 held-out test images.

| Metric | Result |
|---|---:|
| Test Accuracy | **82.2%** |
| Macro F1-Score | 82.3% |
| PlantVillage Accuracy | 85.6% |
| PlantDoc Accuracy | 40.7% |
| Model Size | 8.81 MB |

**Note:** Performance on real-world field images is significantly lower than on laboratory images.

## 📂 Dataset

The project uses two publicly available datasets:

- **PlantVillage:** Laboratory images of healthy and diseased plant leaves.
- **PlantDoc:** Real-world field images of plant diseases.

Dataset preprocessing includes image cleaning, duplicate removal, resizing, class balancing and train-validation-test splitting.

## ⚠️ Limitations

- Currently supports tomato leaves only.
- Field-image accuracy is limited (40.7%).
- Similar-looking diseases may be confused.
- Severity is an approximate colour-based estimate, not a scientifically confirmed measurement.
- The application is intended as a screening aid, not a substitute for expert agricultural diagnosis.

## 📄 Project Report

The complete project documentation, including methodology, dataset details, model evaluation, screenshots and future improvements, is available in:

`reports/LeafCare_AI_Project_Report.pdf`

## 🙌 Credits

- [PlantVillage Dataset](https://github.com/spMohanty/PlantVillage-Dataset)
- [PlantDoc Dataset](https://github.com/pratikkayal/PlantDoc-Dataset)
- MobileNetV2 – Sandler et al. (2018)

---

**LeafCare AI – Making Plant Health Detection Smarter with AI.** 🌱
