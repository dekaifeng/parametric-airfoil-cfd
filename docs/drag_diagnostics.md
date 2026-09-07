# Drag diagnostics

## Purpose

The experimental validation showed accurate lift trends but excessive drag.
Phase 3 separates total drag into pressure and viscous contributions and tests
whether trailing-edge geometry and targeted wake refinement explain the error.

## Method

Both comparison cases use Re = 5.95 million, 51 m/s, 0.601 m chord, 10.12
degrees, Spalart--Allmaras, low-Re wall treatment, a 10 micrometre first layer,
and 2000 steady iterations. Gmsh `Box` fields refine a 0.24c trailing-edge zone
and a 4c wake. The only A/B geometry change is the standard finite-thickness
versus mathematically closed NACA0012 trailing edge. A seven-element Gmsh fan
prevents highly skew boundary-layer cells at the closed sharp point.

OpenFOAM's `forces` function object writes pressure and viscous vectors
independently. Each component is projected onto the configured drag direction
and normalized by `0.5 rho U^2 c s`. Values are averaged over the final 10% of
steady iterations, matching the existing coefficient workflow.

The coefficient-of-moment reference point is `0.25c`, not a fixed 0.25 m. This
matters when the configured chord differs from one metre. After correction, the
finite-trailing-edge moment is 0.00677, consistent with the NASA SA reference
near 0.00678.

## Results

| Quantity | Finite TE | Closed TE | NASA SA reference |
|---|---:|---:|---:|
| Cells | 42,338 | 43,904 | - |
| Lift coefficient | 1.09314 | 1.03930 | 1.0913 |
| Pressure drag | 0.01666 | 0.01473 | 0.00601 |
| Viscous drag | 0.00640 | 0.00633 | 0.00620 |
| Total drag | 0.02306 | 0.02106 | 0.01222 |
| Mean y+ | 1.89 | 1.87 | - |
| Maximum y+ | 7.25 | 7.03 | - |

The viscous component agrees to approximately 2--3%, but pressure drag remains
145--177% high. The finite-to-closed change explains roughly 0.002 of total
drag, not the full discrepancy. A substantially more structured C-grid/O-grid,
stronger streamwise trailing-edge resolution, and a formal grid-convergence
study would be required for quantitative drag validation.

## Visualization

`airfoil-cfd visualize` calls `foamToVTK`, extracts the front plane of the
one-cell extrusion, triangulates mixed prism/hexahedron faces, and interpolates
point fields. The PNG shows pressure coefficient, velocity magnitude, and
streamlines. The GIF uses deterministic seeded particles in the same converged
steady velocity field. Particle motion is a visualization device and contains
no transient-flow information.
# Controlled follow-up

Generate five configurations from the same Cp-validation baseline:

```bash
python -m airfoil_cfd.drag_sensitivity --output tmp/drag-plan
# In an OpenFOAM 14 shell, use a different fresh directory to solve:
python -m airfoil_cfd.drag_sensitivity --output tmp/drag-run --run
```

Each variant changes only trailing-edge size, wake size, first wall spacing,
or the three farfield extents as one domain-size factor. Geometry, Reynolds
number, angle, turbulence model and solver settings stay fixed. The manifest
records exact inputs and Git SHA; metrics and logs are retained per case and
partial progress survives later failures. Existing output is never overwritten.

This is sensitivity diagnosis, not a formal uniformly refined grid sequence.
It does not reproduce NASA's point-vortex farfield condition and cannot by
itself establish grid-independent drag. A future matched benchmark must resolve
that boundary-condition difference as well as geometry and discretization.

The OpenFOAM integration workflow solves a baseline on pull requests and can
run the five-case study manually. It retains package versions, solver logs,
fields and metrics as an Actions artifact. Installation follows the
[Foundation Ubuntu package instructions](https://openfoam.org/download/14-ubuntu/).
