#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
. /opt/openfoam14/etc/bashrc
. .venv/bin/activate

airfoil-cfd run --config configs/cp_validation.yaml --case-dir cases/cp_validation
airfoil-cfd case-report --config configs/cp_validation.yaml \
    --case-dir cases/cp_validation --output results/cp_validation_case.csv
airfoil-cfd surface-cp --config configs/cp_validation.yaml \
    --case-dir cases/cp_validation \
    --fun3d data/fun3d_cp_sa.dat --cfl3d data/cfl3d_cp_sa.dat
airfoil-cfd gci-report --csv results/validation_mesh_study.csv
