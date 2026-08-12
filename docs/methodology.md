# Methodology

## Geometry

The profile generator implements the analytic NACA four-digit camber and
thickness equations. Cosine spacing concentrates points near the leading edge,
and the closed-trailing-edge thickness coefficient is used. Geometry is
generated from parameters rather than stored coordinate files.

## Mesh

Gmsh creates an unstructured triangular plane mesh with distance-based
refinement around the airfoil. The plane is extruded through one cell to form
an OpenFOAM-compatible two-dimensional mesh. The airfoil, far field, and front
and back surfaces are explicit physical groups. After conversion,
`frontAndBack` is changed to `empty` and the airfoil to `wall`.

The current mesh is wall-modelled and does not target y+ approximately 1. The
three-level study therefore evaluates observed coefficient sensitivity but is
not a claim of formal grid convergence.

## Flow model

- Steady, incompressible, two-dimensional RANS
- OpenFOAM 14 `incompressibleFluid` solver
- Spalart--Allmaras turbulence model
- Freestream velocity boundary condition on the rectangular far field
- No-slip airfoil wall
- Reynolds number imposed through kinematic viscosity, `nu = U c / Re`

The baseline uses NACA0012, Re = 1,000,000, a unit chord, and a 30 m/s
freestream. Lift and drag directions rotate with angle of attack, while the
geometry remains fixed.

## Coefficients

OpenFOAM integrates pressure and viscous forces on the airfoil. Reported
coefficients are averages over the final 10% of SIMPLE iterations. The
reference area is chord times the artificial extrusion span, so coefficients
remain two-dimensional.
