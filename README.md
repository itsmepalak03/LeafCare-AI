# LeafCare AI - Tomato Leaf Disease and Leaf Health Detection

A complete AI web app that looks at a photo of a tomato leaf and tells you:

- which of **10 classes** it is (Healthy, Bacterial Spot, Early Blight, Late Blight, Leaf Mold, Septoria Leaf Spot,
  Spider Mite Damage, Target Spot, Tomato Yellow Leaf Curl Virus, Tomato Mosaic Virus),
- how confident the model is,
- how much of the leaf looks affected (OpenCV colour, spot and texture analysis) with a Low / Moderate / High estimate,
- prevention tips and care recommendations,
- and it keeps a scan history with a dashboard.

Built with Python, TensorFlow/Keras (MobileNetV2 transfer learning), OpenCV, Flask, SQLite, HTML, CSS and JavaScript.

## Results (real, measured on held-out test images)

| Metric | Value |
|---|---|
| Test images | 1414 |
| Accuracy | **82.2%** |
| Macro F1 | 82.3% |
| Accuracy on PlantVillage (lab) test images | 85.6% |
| Accuracy on PlantDoc (field) test images | **40.7%** (only 108 images) |
| Model file size | 8.81 MB |

Please read the **limitations** below. Accuracy on real outdoor photos is much lower than on lab photos.
Per-class precision / recall / F1, the confusion matrix and the training curves are in `reports/` and on the
app's *About project* page. The full write-up is `reports/LeafCare_AI_Project_Report.pdf`.

## Quick start (use the included model and dataset)

```bash
# 1. create a virtual environment (Python 3.10 - 3.12)
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. install dependencies
pip install -r requirements.txt

# 3. start the web app
python app.py
```

Open http://127.0.0.1:5000 in your browser. The first scan takes a few seconds while TensorFlow loads the model.

## Project structure

```
leafcare/
|-- app.py                     Flask application (all routes)
|-- config.py                  Paths, class names, constants
|-- requirements.txt           Dependencies
|-- src/
|   |-- data_prep.py           Clean, de-duplicate, balance, resize, split the dataset
|   |-- dataset.py             Loads the processed images into NumPy arrays
|   |-- model.py               MobileNetV2 transfer-learning model
|   |-- train.py               Resumable two-phase training
|   |-- evaluate.py            Test-set metrics, confusion matrix, curves
|   |-- predict.py             Prediction pipeline used by the web app
|   |-- cv_analysis.py         OpenCV leaf detection, spots, colour, texture, severity
|   |-- cv_validation.py       Sanity check of the severity estimate on real images
|   |-- knowledge.py           Disease information and care recommendations
|   `-- db.py                  SQLite scan history
|-- templates/  static/        HTML, CSS, JavaScript (static/vendor and static/fonts are bundled)
|-- tests/test_app.py          End-to-end tests
|-- scripts/                   download_datasets.sh, take_screenshots.py, build_report.py
|-- data/
|   |-- raw/                   Original datasets, never modified (download with the script below)
|   |-- processed/             train / val / test folders, one sub-folder per class
|   |-- metadata.csv           image path, class label, class id, split, source, original file, md5
|-- models/                    Trained model (.keras)
|-- weights/                   Pretrained ImageNet backbone weights
`-- reports/                   metrics JSON, figures, screenshots, dataset report, PDF report
```

## Frontend design and motion layer

The interface is an editorial "field journal": forest green, soft sage and warm ivory, with clay, ochre and bark as earthy
accents. It uses a top navigation (a full-screen menu on phones), hairline-ruled layouts instead of stacked cards,
serif display type, and real leaf specimen photographs. It is plain HTML, CSS and JavaScript on top of Flask templates,
so there is no build step and no `npm install`.

| File | Role |
|---|---|
| `static/css/style.css` | Design tokens, layout, components and animation start-states |
| `static/js/motion.js` | Smooth scroll, split-word headlines, scroll reveals, parallax, stroke drawing, count-up numbers, page transitions, mobile menu |
| `static/vendor/` | GSAP 3.12.5 + ScrollTrigger and Lenis 1.1.13 (bundled, so the app works offline) |
| `static/fonts/` | Newsreader and Hanken Grotesk (variable fonts, SIL Open Font License) |
| `static/img/specimens/` | 30 real tomato-leaf photographs (3 per class) with the background removed |
| `static/img/hero/hero.json` | The real model output and lesion positions used by the home-page example |
| `templates/_botanical.html` | Reusable stroke-drawn botanical illustration |

How it behaves:

- Only `transform`, `opacity` and `clip-path` are animated, so scrolling stays smooth.
- Users with "reduce motion" turned on get a calm, static page. If JavaScript or the animation libraries fail, a safety
  timer reveals all content, so nothing stays hidden.
- The animation layer only adds visual effects. It never touches forms, uploads, API calls or the database.
- To switch all motion off, delete the four `<script>` lines at the bottom of `templates/base.html`.
- The specimen images were made from PlantVillage photos by `scripts/make_specimens.py` (needs `data/raw`, see
  `scripts/download_datasets.sh`). `scripts/make_hero_data.py` recomputes the home-page example from the real model.
  To use your own photographs, replace the files in `static/img/specimens/` (transparent WebP, same names).
- Check the UI in a real browser with `python scripts/check_ui.py` (needs `requirements-dev.txt` and
  `playwright install chromium`).
- GSAP is used under its standard no-charge licence (https://gsap.com/standard-license). Lenis is MIT licensed.
  The fonts are SIL OFL 1.1 (licence files are in `static/fonts/`).

## Rebuilding everything from scratch (optional)

```bash
bash scripts/download_datasets.sh      # PlantVillage + PlantDoc tomato images (~550 MB) into data/raw
python -m src.data_prep                # clean + split  ->  data/processed, data/metadata.csv
python -m src.train --head-epochs 3 --ft-epochs 12 --budget 3000   # train (resumes if stopped)
python -m src.evaluate                 # real test metrics + figures
python -m src.cv_validation            # check the OpenCV severity estimate
python -m unittest tests.test_app -v   # tests
```

Training on a CPU takes roughly 20-30 minutes. `--budget` is a time limit in seconds per run; training stops
cleanly and you can run the same command again to continue.

The ImageNet backbone weights in `weights/` were downloaded from a community GitHub release
(`JonathanCMitchell/mobilenet_v2_keras`, MobileNetV2 alpha 0.5, 128 px) because the official Keras download host
was not reachable when this project was built. SHA-256: `5c9415fd2486b2d10cd66a8406449fe72163597c085fba245d6e3107be0a564b`.
If you have normal internet access you can switch `weights=None` in `src/model.py` to `weights="imagenet"` for
the official file.

## How the dataset was built

- **Sources:** PlantVillage (lab photos, plain backgrounds) and PlantDoc (field photos). PlantDoc has no Target Spot
  class, and only 2 Spider Mite photos.
- **Cleaning:** unreadable files, exact duplicates (MD5) and near duplicates (difference hash) are removed.
- **Balancing:** at most 1000 images per class. All PlantDoc images are kept; PlantVillage fills the rest. Tomato
  Mosaic Virus has only 427 genuine images, so it stays smaller and is handled with class weights.
- **Processing:** centre-crop to square, resize to 128 x 128, stratified 70 / 15 / 15 split.
- **Training-time augmentation:** flips, rotation, zoom, brightness and contrast (inside the model).
- Nothing is generated or invented. Exact counts are in `reports/dataset_report.json` and `data/metadata.csv`.

## Limitations (please read)

- **Lab vs field photos.** Most training images are PlantVillage lab photos. On the small PlantDoc field test set
  accuracy was only 40.7%. Do not rely on this app for outdoor, cluttered or poor-light photos.
- **Possible optimistic test score.** PlantVillage contains several photos of the same leaf and leaf IDs are not
  published, so a leaf may appear in both train and test.
- **Tomato only.** Other plants or non-leaf objects still get a tomato answer. Check the confidence.
- **Severity is an estimate.** It is the share of leaf pixels that are not healthy green. It is not a
  confirmed measurement, and shadows, glare and background change it. On the sanity check only 12 of 20 healthy test
  leaves were rated Low.
- **Similar diseases** (Early Blight, Target Spot, Septoria) are often confused.
- **Spider mites are a pest, not a disease**, and are included as a class because PlantVillage labels them that way.
- Training kept the checkpoint with the best validation accuracy (fine-tuning epoch 2); later epochs overfit.
- This is a screening aid, not a diagnosis. Check with a local agriculture expert before spraying.
- The app is meant for local use. Before putting it on the internet, add authentication, CSRF protection and a
  real secret key.

## Credits

PlantVillage: Hughes & Salathe (2015), https://github.com/spMohanty/PlantVillage-Dataset (the leaf specimen photographs shown in the interface come from here).
PlantDoc: Singh et al. (2020), https://github.com/pratikkayal/PlantDoc-Dataset (see `data/raw/plantdoc/LICENSE.txt`
after download). MobileNetV2: Sandler et al. (2018).
