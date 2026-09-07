# Parametric Airfoil CFD

Generate NACA geometry, mesh it with Gmsh, and verify OpenFOAM predictions.
[Quick start](#quick-start) · [drag diagnosis](docs/drag_diagnostics.md) ·
[solver CI](https://github.com/dekaifeng/parametric-airfoil-cfd/actions/workflows/openfoam.yml).

The new controlled drag study isolates tail, wake, wall-spacing and farfield
effects. It does not change the published drag-error or grid-independence claims.

## Project timeline and provenance

| Milestone | Date | Scope |
|---|---|---|
| Academic research experience | Feb–Jun 2025 | I completed the parametric airfoil CFD study and related first-author conference-paper work. |
| Public implementation and extension | Aug 2026 | I independently built and released the OpenFOAM/Gmsh workflow, verification cases, automated studies, and documentation. |

The repository builds directly on my academic CFD work; the geometry, meshing, automation, validation, and documentation here are my public engineering implementation.

A reproducible Linux workflow for analytic NACA four-digit geometry,
parameterized Gmsh meshes, steady two-dimensional RANS in OpenFOAM, automated
angle sweeps, and quantitative verification.

![NACA0012 wind-tunnel comparison](results/figures/validation_ladson.png)

![Steady-field particle visualization](results/figures/steady_flow_particles.gif)

> **My contribution and validation boundary:** I implemented the parametric
> geometry, Gmsh/OpenFOAM workflow, automated sweeps, NASA comparisons,
> grid-convergence analysis, operating-envelope study, and visualizations.
> Results are numerical predictions from simplified 2D models; wind-tunnel,
> flight-test, and safety-critical validation are outside the repository scope.

## Multi-condition operating envelope

Phase 6 extends the design comparison to 12 operating points: four selected
airfoils at 0, 4, and 8 degrees, all at Re = 1 million. It reuses the identical
4-degree Phase 5 cases and runs eight additional low-y+ OpenFOAM simulations.

![NACA operating envelope](results/figures/operating_envelope.png)

The decision rule is declared in configuration before analysis: lift at 4
degrees must be at least 0.55, and maximum absolute OpenFOAM moment across the
three angles must not exceed 0.06. Only NACA2412 passes both constraints.

| Airfoil | Lift slope/deg | Lift-fit R-squared | Lift at 4 deg | Max abs moment | Decision |
|---|---:|---:|---:|---:|---|
| NACA0012 | 0.0998 | 0.99987 | 0.4062 | 0.0054 | Lift constraint fails |
| NACA1412 | 0.1002 | 0.99993 | 0.5043 | 0.0225 | Lift constraint fails |
| NACA2412 | 0.0980 | 0.99979 | 0.6040 | 0.0462 | **Passes both** |
| NACA4412 | 0.0969 | 0.99959 | 0.8011 | 0.0914 | Moment constraint fails |

All eight new meshes pass `checkMesh`. Across all 12 points, maximum y+ is
1.374 and the largest final-tail lift standard deviation is 2.34e-5. The
result identifies a transparent balanced candidate for the stated operating
point and constraints; it is not a global optimum and does not use the still
mesh-sensitive drag coefficient as an objective.

## Parametric design-space study

Phase 5 turns the geometry generator into a two-stage design workflow. It
screens 51 discrete NACA four-digit geometries spanning 0--4% camber, four
camber locations, and 9--15% thickness with thin-airfoil theory, then confirms
four representative 12%-thick profiles using independently generated low-y+
OpenFOAM meshes.

![NACA design study](results/figures/design_study.png)

All four RANS cases use 32,947--36,318 cells at 4 degrees and Re = 1 million.
Maximum y+ is 1.073, every mesh passes `checkMesh`, and the largest lift
standard deviation over the final 10% of iterations is 2.03e-6.

| Airfoil | CFD lift | Thin-airfoil lift | CFD moment | Pressure drag | Viscous drag |
|---|---:|---:|---:|---:|---:|
| NACA0012 | 0.4062 | 0.4386 | -0.00213 | 0.00504 | 0.00862 |
| NACA1412 | 0.5043 | 0.5525 | 0.02088 | 0.00622 | 0.00874 |
| NACA2412 | 0.6040 | 0.6664 | 0.04383 | 0.00735 | 0.00874 |
| NACA4412 | 0.8011 | 0.8942 | 0.08935 | 0.01057 | 0.00892 |

CFD lift follows the analytic trend with R-squared = **0.999995**, while
thin-airfoil theory overpredicts lift by 0.059 on average. Increasing camber
from NACA0012 to NACA4412 increases lift by **97.2%**, but pressure drag rises
by **109.9%** and pitching moment magnitude also increases. The study therefore
reports a trade space rather than declaring a single optimum. Drag is retained
as a diagnostic only because earlier phases show that it is not grid-independent.

## Surface-pressure validation and formal grid uncertainty

Phase 4 compares the converged wall-pressure distribution with the finest-grid
NASA Turbulence Modeling Resource FUN3D and CFL3D results for NACA0012 at
10 degrees and Reynolds number 6 million.

![Surface pressure comparison](results/figures/surface_cp.png)

The OpenFOAM case uses the standard finite-thickness NACA trailing edge and a
finite far field, whereas the NASA numerical benchmark uses a sharp trailing
edge and point-vortex boundary condition. Over 596 surface points between
0.002 and 0.98 chord, comparison with FUN3D gives a Cp mean absolute error of
**0.0286** and an RMSE of **0.0548**.

| Quantity | OpenFOAM | NASA FUN3D | Difference |
|---|---:|---:|---:|
| Lift coefficient | 1.08184 | 1.09130 | -0.87% |
| Moment about c/4 | 0.006826 | 0.006780 | +0.000046 |
| Total drag coefficient | 0.02261 | 0.01222 | +85.0% |

The surface-pressure shape, lift, and quarter-chord moment agree closely, but
integrated drag does not. A generalized nonuniform-grid GCI calculation on the
three Phase 2 boundary-layer meshes gives 2.40% fine-grid GCI for lift and
17.98% for drag. Lift convergence is oscillatory and outside a clean
asymptotic range; drag convergence is monotonic with an asymptotic ratio of
0.921. These results support the lift and Cp trends while explicitly rejecting
a grid-independent drag claim.

## Drag diagnosis and flow visualization

Phase 3 adds independent trailing-edge and wake refinement, pressure/viscous
force decomposition, corrected quarter-chord moments, VTK field export, and
deterministic flow visualization.

![Drag decomposition](results/figures/drag_decomposition.png)

At approximately 10 degrees and Re = 5.95 million:

| Model | Cells | Lift | Moment about c/4 | Pressure drag | Viscous drag | Total drag |
|---|---:|---:|---:|---:|---:|---:|
| Finite trailing edge | 42,338 | 1.0931 | 0.00677 | 0.01666 | 0.00640 | 0.02306 |
| Closed trailing edge | 43,904 | 1.0393 | -0.00505 | 0.01473 | 0.00633 | 0.02106 |
| NASA SA reference | - | 1.0913 | 0.00678 | 0.00601 | 0.00620 | 0.01222 |

The finite-trailing-edge viscous drag is only 3.1% above the NASA numerical
reference, while pressure drag is 177% high. Closing the trailing edge reduces
pressure drag by 0.00193 but also moves lift below the experiment. This isolates
pressure recovery, trailing-edge geometry, and unstructured spatial resolution
as the remaining drag problem; it does not justify selecting the geometry that
happens to produce the lower total drag.

![Pressure and velocity fields](results/figures/flow_fields.png)

The GIF advects visualization particles through one converged steady RANS
velocity field. It is explicitly not a time-accurate or unsteady CFD solution.

## Experimental validation

Five cases were run against rows transcribed from Table IX of Ladson's NASA
TM-4074 for NACA0012 at Mach 0.15 and Reynolds number 5.95 million. The wind
tunnel used fixed transition near 5% chord; the CFD uses fully turbulent
Spalart--Allmaras, so this is a traceable comparison rather than a perfectly
matched transition experiment.

The Phase 2 CFD is nondimensionalized with a unit chord and matches Reynolds
number. Its incompressible solver does not model Mach-number effects; 51 m/s is
used to reproduce the test speed, while Mach 0.15 identifies the source data.

| Angle | Cells | CFD lift | Experiment lift | CFD drag | Experiment drag | Mean y+ |
|---:|---:|---:|---:|---:|---:|---:|
| -0.05 deg | 26,663 | -0.0058 | -0.0126 | 0.01066 | 0.00809 | 1.23 |
| 4.04 deg | 26,663 | 0.4461 | 0.4316 | 0.01284 | 0.00823 | 1.21 |
| 8.30 deg | 26,663 | 0.9078 | 0.8872 | 0.01965 | 0.01050 | 1.18 |
| 10.12 deg | 26,663 | 1.0987 | 1.0707 | 0.02419 | 0.01201 | 1.17 |
| 12.12 deg | 26,663 | 1.3008 | 1.2605 | 0.03051 | 0.01332 | 1.14 |

The lift normalized RMSE is **1.95%**, and the computed lift-curve slope is
**2.38% above** the experimental slope. Maximum y+ across all five runs is
4.48. Drag is not validated: its mean relative error is **81.1%**, increasing
with angle of attack. The repository reports this failure explicitly.

## High-Reynolds-number mesh sensitivity

![Boundary-layer mesh sensitivity](results/figures/validation_mesh_study.png)

At 10.12 degrees, three boundary-layer meshes keep the first-layer height at
10 micrometres while refining the profile and outer field:

| Level | Cells | Lift | Drag | Mean y+ |
|---|---:|---:|---:|---:|
| Coarse | 18,877 | 1.0902 | 0.02764 | 1.19 |
| Medium | 26,663 | 1.0987 | 0.02419 | 1.17 |
| Fine | 36,514 | 1.0851 | 0.02228 | 1.16 |

The medium-to-fine changes are 1.25% in lift and 8.60% in drag. Drag decreases
toward the experiment as the grid is refined, but remains 85.5% high on the
fine grid. The standard `checkMesh` criterion passes; the extended diagnostic
flags small cell determinants in the high-aspect-ratio boundary layer. More
trailing-edge and wake refinement is required before making quantitative drag
claims.

![Gmsh boundary-layer mesh](results/figures/boundary_layer_mesh.png)

## Baseline parameter sweep

![NACA0012 polar](results/figures/polar.png)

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

- Analytic NACA four-digit profiles with cosine-spaced points and selectable
  standard finite-thickness or closed trailing edges.
- YAML configuration with validation of geometry, flow, mesh, and solver
  parameters.
- Gmsh far-field geometry, distance-based airfoil refinement, named physical
  groups, and one-cell extrusion for a 2D OpenFOAM case.
- Parameterized Gmsh boundary-layer fields, configurable first-cell height,
  wall treatment, and automated OpenFOAM y+ reporting.
- Independent trailing-edge and rectangular wake-refinement zones, including
  a fan topology for stable boundary-layer meshing at a sharp trailing edge.
- Automatic `gmshToFoam` conversion, patch-type correction, full `checkMesh`,
  and checked solver execution with preserved logs.
- OpenFOAM 14 `incompressibleFluid` with Spalart--Allmaras RANS and integrated
  pressure plus viscous force coefficients.
- Automated five-angle polar and three-level mesh-sensitivity study.
- Five-point comparison against traceable NASA wind-tunnel data and a separate
  three-level high-Reynolds-number boundary-layer mesh study.
- Pressure and viscous force decomposition, quarter-chord moment verification,
  VTK export, contour/streamline plotting, and a 72-frame particle GIF.
- Automated wall-pressure extraction from legacy OpenFOAM VTK, comparison with
  public NASA FUN3D/CFL3D surface data, and Cp error metrics.
- Generalized Richardson extrapolation and Grid Convergence Index reporting
  for nonuniform two-dimensional cell-count ratios.
- Deterministic 51-geometry NACA design-space generation, numerical
  thin-airfoil screening, and four-case low-y+ RANS confirmation.
- Separate `design-study` and `design-report` commands so existing expensive
  CFD cases can be re-analysed without rerunning the solver.
- A 12-point operating-envelope workflow with automatic reuse of identical
  design cases, lift-curve fitting, convergence statistics, and explicit
  lift/moment constraint evaluation.
- Thin-airfoil lift-slope sanity check, CSV summaries, and deterministic PNG
  generation.
- Unit tests for geometry, configuration, transformation, parsing, and
  verification calculations.

![Parameterized profiles](results/figures/naca_geometry.png)

## Repository structure

```text
configs/              Baseline, angle-sweep, and mesh-study inputs
data/                 Traceable public experimental data transcription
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
airfoil-cfd validate --config configs/validation_sweep.yaml
airfoil-cfd mesh-study --config configs/validation_mesh_study.yaml
airfoil-cfd validation-report
./scripts/run_phase3.sh
./scripts/run_phase4.sh
./scripts/run_phase5.sh
./scripts/run_phase6.sh
airfoil-cfd postprocess cases/naca0012_ap4_re1e06
```

## Documentation

- [Methodology](docs/methodology.md)
- [Verification strategy](docs/verification.md)
- [References](docs/references.md)
- [Limitations](docs/limitations.md)
- [Drag diagnostics](docs/drag_diagnostics.md)
- [Surface-pressure validation](docs/surface_pressure.md)
- [Grid convergence and GCI](docs/grid_convergence.md)
- [Parametric design study](docs/design_study.md)
- [Operating-envelope study](docs/operating_envelope.md)

## License

Project source code is released under the MIT License. OpenFOAM, Gmsh, and
their respective assets retain their own licenses. No OpenFOAM or Gmsh source
code is vendored here.
