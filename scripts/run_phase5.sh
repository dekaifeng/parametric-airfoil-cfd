#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
. /opt/openfoam14/etc/bashrc
. .venv/bin/activate

airfoil-cfd design-study --config configs/design_study.yaml
