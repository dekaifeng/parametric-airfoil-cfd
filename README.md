# Parametric Airfoil CFD

A reproducible Linux workflow for analytic NACA four-digit geometry,
parameterized Gmsh meshes, steady two-dimensional RANS in OpenFOAM, automated
angle sweeps, and quantitative verification.

![NACA0012 polar](results/figures/polar.png)

> The results are numerical predictions from a simplified 2D model. They are
> not wind-tunnel or flight-test data and are not suitable for safety-critical
> design decisions.

## Results at a glance

The baseline is a NACA0012 at Re = 1,000,000 with a 30 m/s freestream. Force
coefficients are averaged over the final 10% of SIMPLE iterations.

| Angle | Cells | Lift coefficient | Drag coefficient |
|---:|---:|---:|---:|
| -4 deg | 4,270 | -0.3954 | 0.01194 |
| 0 deg | 4,270 | 0.0074 | 0.00835 |
| 4 deg | 4,270 | 0.4047 | 0.01162 |
| 8 deg | 4,270 | 0.7581 | 0.02471 |
| 12 deg | 4,270 | 0.7416 | 0.13331 |

Across -4 to 8 degrees, a linear fit gives a lift-curve slope of 5.525 per
radian with R-squared = 0.9991. This is 12.1% below the inviscid thin-airfoil
value of 2 pi per radian. The sharp drag increase at 12 degrees is treated as
qualitative separated-flow behaviour, not a validated stall prediction.

## Mesh sensitivity

![Mesh sensitivity](results/figures/mesh_study.png)

| Level | Cells | Max non-orthogonality | Max skewness | Lift | Drag |
|---|---:|---:|---:|---:|---:|
| Coarse | 2,290 | 37.45 deg | 0.497 | 0.4135 | 0.01382 |
| Medium | 4,270 | 32.87 deg | 0.484 | 0.4047 | 0.01162 |
| Fine | 8,863 | 29.98 deg | 0.489 | 0.4104 | 0.01049 |

All three grids pass `checkMesh -allGeometry -allTopology`. The medium-to-fine
change is 1.38% for lift but 10.70% for drag. The repository therefore makes a
limited claim: lift trends are reasonably stable for this study, while drag is
still mesh-sensitive and should not be presented as a high-accuracy result.

![Baseline mesh](results/figures/baseline_mesh.png)

## What is implemented

- Analytic NACA four-digit profiles with cosine-spaced points and a closed
  trailing edge.
- YAML configuration with validation of geometry, flow, mesh, and solver
  parameters.
- Gmsh far-field geometry, distance-based airfoil refinement, named physical
  groups, and one-cell extrusion for a 2D OpenFOAM case.
- Automatic `gmshToFoam` conversion, patch-type correction, full `checkMesh`,
  and checked solver execution with preserved logs.
- OpenFOAM 14 `incompressibleFluid` with Spalart--Allmaras RANS and integrated
  pressure plus viscous force coefficients.
- Automated five-angle polar and three-level mesh-sensitivity study.
- Thin-airfoil lift-slope sanity check, CSV summaries, and deterministic PNG
  generation.
- Unit tests for geometry, configuration, transformation, parsing, and
  verification calculations.

![Parameterized profiles](results/figures/naca_geometry.png)

## Repository structure

```text
configs/              Baseline, angle-sweep, and mesh-study inputs
docs/                 Methodology, verification, references, limitations
scripts/              One-command verification and experiment runners
src/airfoil_cfd/      Geometry, meshing, solver orchestration, analysis, plots
templates/openfoam/   Version-controlled OpenFOAM 14 case templates
tests/                Fast Python unit tests
results/              Curated CSV summaries and figures
cases/                Generated raw cases, excluded from Git
```

## Environment

- Ubuntu 22.04
- OpenFOAM 14
- Gmsh 4.8 or newer
- Python 3.10 or newer

OpenFOAM 14 is loaded explicitly per shell, so the project does not need to
modify a user's `.bashrc`.

## Quick start

```bash
. /opt/openfoam14/etc/bashrc
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
ruff check .
pytest -q
airfoil-cfd run --config configs/baseline.yaml
```

Run the complete study:

```bash
./scripts/run_all.sh
```

Individual commands:

```bash
airfoil-cfd prepare --config configs/baseline.yaml
airfoil-cfd sweep --config configs/sweep.yaml
airfoil-cfd mesh-study --config configs/mesh_study.yaml
airfoil-cfd postprocess cases/naca0012_ap4_re1e06
```

## Documentation

- [Methodology](docs/methodology.md)
- [Verification strategy](docs/verification.md)
- [References](docs/references.md)
- [Limitations](docs/limitations.md)

## License

Project source code is released under the MIT License. OpenFOAM, Gmsh, and
their respective assets retain their own licenses. No OpenFOAM or Gmsh source
code is vendored here.
