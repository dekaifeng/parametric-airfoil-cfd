#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
. /opt/openfoam14/etc/bashrc
. .venv/bin/activate

airfoil-cfd run --config configs/drag_refined.yaml --case-dir cases/drag_refined_finite_te
airfoil-cfd case-report --config configs/drag_refined.yaml \
    --case-dir cases/drag_refined_finite_te --output results/drag_refined_finite_te.csv
airfoil-cfd run --config configs/drag_refined_closed_te.yaml \
    --case-dir cases/drag_refined_closed_te
airfoil-cfd case-report --config configs/drag_refined_closed_te.yaml \
    --case-dir cases/drag_refined_closed_te --output results/drag_refined_closed_te.csv
airfoil-cfd drag-report \
    --finite results/drag_refined_finite_te.csv \
    --closed results/drag_refined_closed_te.csv \
    --reference data/nasa_tmr_sa_alpha10_reference.csv
airfoil-cfd visualize --config configs/drag_refined.yaml \
    --case-dir cases/drag_refined_finite_te
