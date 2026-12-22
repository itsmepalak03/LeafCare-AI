#!/usr/bin/env bash
# Downloads the original tomato images from the public PlantVillage and PlantDoc GitHub repositories
# into data/raw/ (about 550 MB). Originals are only read, never modified.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data/raw data/_tmp

echo "Downloading PlantVillage (tomato classes only) ..."
git clone --depth 1 --filter=blob:none --sparse https://github.com/spMohanty/PlantVillage-Dataset.git data/_tmp/pv
( cd data/_tmp/pv && git sparse-checkout set \
  "raw/color/Tomato___Bacterial_spot" "raw/color/Tomato___Early_blight" "raw/color/Tomato___Late_blight" \
  "raw/color/Tomato___Leaf_Mold" "raw/color/Tomato___Septoria_leaf_spot" \
  "raw/color/Tomato___Spider_mites Two-spotted_spider_mite" "raw/color/Tomato___Target_Spot" \
  "raw/color/Tomato___Tomato_Yellow_Leaf_Curl_Virus" "raw/color/Tomato___Tomato_mosaic_virus" "raw/color/Tomato___healthy" )
mkdir -p data/raw/plantvillage && cp -r data/_tmp/pv/raw/color/* data/raw/plantvillage/

echo "Downloading PlantDoc (tomato classes only) ..."
git clone --depth 1 --filter=blob:none --sparse https://github.com/pratikkayal/PlantDoc-Dataset.git data/_tmp/pd
( cd data/_tmp/pd && ARGS=(); for s in train test; do for d in "Tomato Early blight leaf" "Tomato Septoria leaf spot" \
  "Tomato leaf bacterial spot" "Tomato leaf late blight" "Tomato leaf mosaic virus" "Tomato leaf yellow virus" \
  "Tomato leaf" "Tomato mold leaf" "Tomato two spotted spider mites leaf"; do ARGS+=("$s/$d"); done; done
  git sparse-checkout set "${ARGS[@]}" )
mkdir -p data/raw/plantdoc && cp -r data/_tmp/pd/train data/_tmp/pd/test data/_tmp/pd/LICENSE.txt data/raw/plantdoc/
rm -rf data/_tmp
echo "Done. Next: python -m src.data_prep"
