#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
. /opt/openfoam14/etc/bashrc
. .venv/bin/activate

airfoil-cfd operating-envelope --config configs/operating_envelope.yaml
