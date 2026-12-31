#!/bin/sh
# Runs the whole Python pipeline from the kit folder. Usage: sh scripts/run_all.sh
# (00_download_data.py is not run: the kit already contains data/raw.)
set -e
cd "$(dirname "$0")/.."
python scripts/01_prepare_inputs.py
python scripts/02_terrain_and_water.py
python scripts/03_ahp_weights.py
python scripts/04_reclassify_and_overlay.py
python scripts/05_validate.py
python scripts/06_civil_checks.py
python scripts/07_make_maps.py
python scripts/08_check_guide_numbers.py
