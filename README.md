# Parametric Airfoil CFD

An automated 2D airfoil CFD pipeline built on analytic NACA four-digit geometry, parameterized Gmsh hybrid meshes, and steady Spalart–Allmaras RANS in OpenFOAM 14. Includes automated angle-of-attack sweeps, mesh-convergence / GCI analysis, NASA benchmark comparisons, and a two-stage parametric camber design study.

![NACA0012 wind-tunnel comparison](results/figures/validation_ladson.png)

![Steady-field particle visualization](results/figures/steady_flow_particles.gif)

## Quick start

Tested on Ubuntu 22.04 with OpenFOAM 14, Gmsh >= 4.8, and Python >= 3.10.

```bash
. /opt/openfoam14/etc/bashrc
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
ruff check .
pytest -q
airfoil-cfd run --config configs/baseline.yaml
```

Run the full workflow end-to-end:

```bash
./scripts/run_all.sh
```

Or run individual studies and report generators:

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

## Validation and verification

### Wind-tunnel polar (NASA TM-4074)

Five operating points for NACA0012 at Re = 5.95 million are compared against Table IX of Ladson (NASA TM-4074, M = 0.15, fixed grit transition at 5% chord). The CFD uses incompressible `incompressibleFluid` with fully turbulent Spalart–Allmaras on a 26,663-cell hybrid boundary-layer mesh (unit chord, 51 m/s freestream).

| Angle | Cells | CFD $C_L$ | Exp $C_L$ | CFD $C_D$ | Exp $C_D$ | Mean $y^+$ |
|---:|---:|---:|---:|---:|---:|---:|
| -0.05 deg | 26,663 | -0.0058 | -0.0126 | 0.01066 | 0.00809 | 1.23 |
| 4.04 deg | 26,663 | 0.4461 | 0.4316 | 0.01284 | 0.00823 | 1.21 |
| 8.30 deg | 26,663 | 0.9078 | 0.8872 | 0.01965 | 0.01050 | 1.18 |
| 10.12 deg | 26,663 | 1.0987 | 1.0707 | 0.02419 | 0.01201 | 1.17 |
| 12.12 deg | 26,663 | 1.3008 | 1.2605 | 0.03051 | 0.01332 | 1.14 |

Lift matches the wind-tunnel data with **1.95%** normalized RMSE and a lift-curve slope **2.38%** above experiment (max $y^+ = 4.48$). Total drag is overpredicted by **81.1%** on average, growing with angle of attack—the drag decomposition and GCI sections below trace this primarily to pressure drag on the unstructured mesh.

### Surface pressure distribution (NASA TMR)

Converged wall $C_p$ for NACA0012 at $\alpha = 10^\circ$, Re = 6 million is compared against the finest-grid NASA Turbulence Modeling Resource FUN3D and CFL3D Spalart–Allmaras benchmarks.

![Surface pressure comparison](results/figures/surface_cp.png)

Over 596 surface points in $0.002 \le x/c \le 0.98$, OpenFOAM agrees with FUN3D to **0.0286** MAE (**0.0548** RMSE). Note that OpenFOAM uses the standard finite-thickness trailing edge and a finite rectangular far field, whereas the NASA benchmark uses a sharp trailing edge and point-vortex outer boundary condition.

| Quantity | OpenFOAM | NASA FUN3D | Difference |
|---|---:|---:|---:|
| Lift coefficient | 1.08184 | 1.09130 | -0.87% |
| Moment about $c/4$ | 0.006826 | 0.006780 | +0.000046 |
| Total drag coefficient | 0.02261 | 0.01222 | +85.0% |

### Drag decomposition and flow fields

To isolate the drag discrepancy, pressure and viscous force components were separated at $\alpha = 10.12^\circ$, Re = 5.95 million ($c = 0.601\text{ m}$) with dedicated trailing-edge and wake refinement boxes, comparing both finite-thickness and closed trailing edges.

![Drag decomposition](results/figures/drag_decomposition.png)

| Model | Cells | $C_L$ | $C_{m,c/4}$ | $C_{D,p}$ | $C_{D,v}$ | $C_D$ |
|---|---:|---:|---:|---:|---:|---:|
| Finite trailing edge | 42,338 | 1.0931 | 0.00677 | 0.01666 | 0.00640 | 0.02306 |
| Closed trailing edge | 43,904 | 1.0393 | -0.00505 | 0.01473 | 0.00633 | 0.02106 |
| NASA SA reference | - | 1.0913 | 0.00678 | 0.00601 | 0.00620 | 0.01222 |

Viscous drag is within 3.1% of the NASA SA reference, while pressure drag accounts for almost the entire excess (+177%). Closing the trailing edge reduces pressure drag by 0.00193 at the cost of lowering lift below experiment, pointing to unstructured pressure-recovery resolution rather than trailing-edge thickness alone.

![Pressure and velocity fields](results/figures/flow_fields.png)

*Note: the animated GIF at the top advects massless tracers through the converged steady RANS velocity field for flow visualization; it is not an unsteady simulation.*

### High-Reynolds-number grid convergence and GCI

Three boundary-layer meshes at $\alpha = 10.12^\circ$, Re = 5.95 million hold the first-layer height at $10\,\mu\text{m}$ while refining the airfoil surface and outer domain:

![Boundary-layer mesh sensitivity](results/figures/validation_mesh_study.png)

| Level | Cells | $C_L$ | $C_D$ | Mean $y^+$ |
|---|---:|---:|---:|---:|
| Coarse | 18,877 | 1.0902 | 0.02764 | 1.19 |
| Medium | 26,663 | 1.0987 | 0.02419 | 1.17 |
| Fine | 36,514 | 1.0851 | 0.02228 | 1.16 |

Medium-to-fine changes are 1.25% in $C_L$ and 8.60% in $C_D$. A generalized nonuniform-grid Celik GCI analysis gives a fine-grid GCI of **2.40%** for lift (oscillatory convergence) and **17.98%** for drag (monotonic, asymptotic ratio 0.921). Standard `checkMesh` passes on all grids; extended diagnostics flag small determinants in high-aspect-ratio near-wall cells.

![Gmsh boundary-layer mesh](results/figures/boundary_layer_mesh.png)

## Parametric design study and operating envelope

### Two-stage camber screening

The design workflow screens 51 NACA four-digit profiles (0–4% camber, four camber locations, 9–15% thickness) using numerical thin-airfoil theory, then runs four representative 12%-thick airfoils in OpenFOAM at $\alpha = 4^\circ$, Re = 1 million (32,947–36,318 cells, max $y^+ = 1.073$, max final-10% $C_L$ std = $2.03 \times 10^{-6}$).

![NACA design study](results/figures/design_study.png)

| Airfoil | CFD $C_L$ | Thin-airfoil $C_L$ | CFD $C_m$ | $C_{D,p}$ | $C_{D,v}$ |
|---|---:|---:|---:|---:|---:|
| NACA0012 | 0.4062 | 0.4386 | -0.00213 | 0.00504 | 0.00862 |
| NACA1412 | 0.5043 | 0.5525 | 0.02088 | 0.00622 | 0.00874 |
| NACA2412 | 0.6040 | 0.6664 | 0.04383 | 0.00735 | 0.00874 |
| NACA4412 | 0.8011 | 0.8942 | 0.08935 | 0.01057 | 0.00892 |

CFD lift tracks thin-airfoil theory with $R^2 = 0.999995$ (thin-airfoil theory overpredicts $C_L$ by 0.059 on average). Increasing camber from NACA0012 to NACA4412 raises lift by **97.2%** while pressure drag increases by **109.9%** and pitching moment magnitude grows substantially.

### Multi-angle operating envelope

Extending the four 12%-thick candidates across $\alpha \in \{0^\circ, 4^\circ, 8^\circ\}$ at Re = 1 million (12 total operating points, reusing the identical $4^\circ$ cases) evaluates two configured constraints: $C_L(4^\circ) \ge 0.55$ and $\max |C_m| \le 0.06$. Drag is excluded from the selection rule because of its remaining mesh sensitivity.

![NACA operating envelope](results/figures/operating_envelope.png)

| Airfoil | $dC_L/d\alpha$ (/deg) | Linear $R^2$ | $C_L$ at $4^\circ$ | Max $|C_m|$ | Constraint status |
|---|---:|---:|---:|---:|---|
| NACA0012 | 0.0998 | 0.99987 | 0.4062 | 0.0054 | Fails lift |
| NACA1412 | 0.1002 | 0.99993 | 0.5043 | 0.0225 | Fails lift |
| NACA2412 | 0.0980 | 0.99979 | 0.6040 | 0.0462 | **Passes both** |
| NACA4412 | 0.0969 | 0.99959 | 0.8011 | 0.0914 | Fails moment |

All eight additional meshes pass `checkMesh`, with max $y^+ = 1.374$ and max tail $C_L$ std = $2.34 \times 10^{-5}$ across the 12 runs.

### CST parameterization and Bayesian surrogate optimization

To move beyond discrete NACA four-digit grids, `airfoil_cfd.bayesian_design` implements Kulfan Class-Shape Transformation (CST) parameterization ($C(x) = x^{0.5}(1 - x)$ times order-5 Bernstein shape polynomials) paired with a physics-informed Matérn-5/2 Gaussian Process (GP) surrogate trained on the 12-point OpenFOAM operating-envelope dataset (`results/operating_envelope.csv`). The GP models the CFD residual over a zero-leakage aerodynamic prior (Glauert thin-airfoil lift and Prandtl–Schlichting / Hoerner form drag), then maximizes Expected Improvement (EI) at $\alpha = 4^\circ$, Re = $10^6$ subject to $t/c \in [10\%, 14\%]$, $m/c \in [0.5\%, 3.5\%]$, and $|C_m| \le 0.06$.

![CST parameterization and GP Bayesian optimization](results/figures/cst_bayesian_design.png)

Least-squares CST fits recover the baseline NACA geometries to **0.00017c** max error on NACA0012 (RMSE 0.00005c) and **0.00173c** on NACA2412 (RMSE 0.00027c). Leave-one-out cross-validation (LOOCV) over all 12 OpenFOAM cases confirms that adding the aerodynamic prior reduces $L/D$ prediction error by **63%** relative to a black-box GP:

| Surrogate model | LOOCV RMSE ($L/D$) | LOOCV MAE ($L/D$) | LOOCV $R^2$ | 95% CI coverage |
|---|---:|---:|---:|---:|
| Physics-informed GP (Matérn 5/2 + prior) | **0.553** | **0.431** | **0.9983** | **91.7%** |
| Black-box GP (Matérn 5/2 only) | 1.509 | 1.105 | 0.9871 | 75.0% |

Constrained EI optimization identifies higher-$L/D$ CST candidates in the unexplored camber gap between NACA2412 (best feasible CFD baseline, $L/D = 37.52$, $|C_m| = 0.0438$) and infeasible NACA4412 ($|C_m| = 0.0893$):

| Rank | Max camber | Max thickness | Predicted $L/D$ ($\pm 1.96\sigma$) | Predicted $C_m$ | Expected Improvement |
|---:|---:|---:|---:|---:|---:|
| 1 | 2.70% | 12.0% | **39.18 $\pm$ 0.96** | 0.0595 | 1.650 |
| 2 | 2.53% | 12.0% | 38.83 $\pm$ 0.95 | 0.0558 | 1.296 |
| 3 | 2.37% | 12.0% | 38.44 $\pm$ 0.94 | 0.0520 | 0.917 |

Regenerate the CST surrogate metrics, candidate table (`results/cst_bayesian_candidates.csv`, `results/cst_bayesian_design.json`), and figure without running OpenFOAM:

```bash
python -m airfoil_cfd.bayesian_design
```

## Baseline polar and mesh sensitivity

At Re = 1,000,000 ($U_\infty = 30\text{ m/s}$, NACA0012, 4,270 cells), force coefficients are averaged over the final 10% of SIMPLE iterations:

![NACA0012 polar](results/figures/polar.png)

| Angle | Cells | $C_L$ | $C_D$ |
|---:|---:|---:|---:|
| -4 deg | 4,270 | -0.3954 | 0.01194 |
| 0 deg | 4,270 | 0.0074 | 0.00835 |
| 4 deg | 4,270 | 0.4047 | 0.01162 |
| 8 deg | 4,270 | 0.7581 | 0.02471 |
| 12 deg | 4,270 | 0.7416 | 0.13331 |

Over $-4^\circ$ to $8^\circ$, a linear fit gives $dC_L/d\alpha = 5.525\text{ rad}^{-1}$ ($R^2 = 0.9991$, 12.1% below inviscid $2\pi$).

Three-level baseline mesh sensitivity at $\alpha = 4^\circ$ (all passing `checkMesh -allGeometry -allTopology`):

![Mesh sensitivity](results/figures/mesh_study.png)

| Level | Cells | Max non-orthogonality | Max skewness | $C_L$ | $C_D$ |
|---|---:|---:|---:|---:|---:|
| Coarse | 2,290 | 37.45 deg | 0.497 | 0.4135 | 0.01382 |
| Medium | 4,270 | 32.87 deg | 0.484 | 0.4047 | 0.01162 |
| Fine | 8,863 | 29.98 deg | 0.489 | 0.4104 | 0.01049 |

Medium-to-fine changes are 1.38% for $C_L$ and 10.70% for $C_D$.

![Baseline mesh](results/figures/baseline_mesh.png)

![Parameterized profiles](results/figures/naca_geometry.png)

## Features

- Analytic NACA four-digit profile generator with cosine spacing and selectable finite or closed trailing edge.
- Parameterized Gmsh `.geo` writer with distance-based refinement, quad boundary-layer extrusion, sharp-TE fan topology, and trailing-edge/wake refinement boxes.
- Automated `gmsh` -> `gmshToFoam` -> patch correction -> `checkMesh` -> `foamRun` execution with preserved logs.
- Force-coefficient and pressure/viscous force decomposition parsers, $y^+$ log extraction, VTK wall-$C_p$ extraction, and Celik GCI calculation.
- Two-stage design screening (thin-airfoil Fourier integration + OpenFOAM RANS), 12-point operating-envelope evaluation (`design-report`, `envelope-report`), and Kulfan CST + physics-informed GP/EI Bayesian design optimization (`python -m airfoil_cfd.bayesian_design`).

## Repository layout

```text
configs/              YAML inputs for baseline, sweeps, mesh studies, and design runs
data/                 NASA TM-4074 (Ladson) and NASA TMR FUN3D/CFL3D reference files
docs/                 Technical notes on methodology, verification, GCI, and limitations
scripts/              End-to-end and per-study shell runners
src/airfoil_cfd/      Geometry, meshing, OpenFOAM orchestration, analysis, and plotting
templates/openfoam/   OpenFOAM 14 case templates
tests/                Unit tests for geometry, config, parsing, and analysis
results/              Generated CSV summaries and figures
cases/                Generated OpenFOAM run directories (ignored by Git)
```

## Limitations

- Steady 2D incompressible RANS with fully turbulent Spalart–Allmaras cannot capture 3D tip effects, compressibility, laminar–turbulent transition, or unsteady stall dynamics.
- Total drag remains mesh-sensitive (17.98% fine-grid GCI) with excessive pressure drag on the unstructured hybrid grids; a structured C-grid/O-grid would be needed for quantitative drag validation.
- See [docs/limitations.md](docs/limitations.md) for the complete list of modeling assumptions.

## Documentation

- [Methodology](docs/methodology.md)
- [Verification strategy](docs/verification.md)
- [Drag diagnostics](docs/drag_diagnostics.md)
- [Surface-pressure validation](docs/surface_pressure.md)
- [Grid convergence and GCI](docs/grid_convergence.md)
- [Parametric design study](docs/design_study.md)
- [Operating-envelope study](docs/operating_envelope.md)
- [References](docs/references.md)
- [Limitations](docs/limitations.md)

## License

Source code is released under the MIT License. OpenFOAM, Gmsh, and third-party benchmark datasets retain their respective licenses.
