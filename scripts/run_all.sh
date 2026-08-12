#!/usr/bin/env bash
set -eo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
. /opt/openfoam14/etc/bashrc
set -u
. .venv/bin/activate
airfoil-cfd figures
airfoil-cfd sweep --config configs/sweep.yaml
airfoil-cfd mesh-study --config configs/mesh_study.yaml
airfoil-cfd validate --config configs/validation_sweep.yaml
airfoil-cfd mesh-study --config configs/validation_mesh_study.yaml
airfoil-cfd mesh-figure cases/naca0012_ap4_re1e06/mesh/airfoil.msh
