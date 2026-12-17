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

The baseline study uses distance-based refinement. The validation configuration
adds a Gmsh boundary-layer field with a 10 micrometre first layer, geometric
growth ratio 1.2, and 0.04 m total layer thickness. OpenFOAM calculates y+ at
write times; the five validation cases have mean y+ from 1.14 to 1.23 and a
maximum of 4.48.

The standard `checkMesh` acceptance criterion passes for the validation grids.
The extended geometry/topology diagnostic is also preserved and flags cells
with small determinants in the high-aspect-ratio near-wall layers. These
warnings and the remaining drag sensitivity prevent a formal grid-convergence
claim.

The drag-diagnostic configurations optionally combine the airfoil-distance field with two Gmsh `Box`
fields: a compact trailing-edge zone and a longer wake strip. Closed trailing
edges use a boundary-layer fan at the sharp point to avoid collapsed, highly
skew cells.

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

The wind-tunnel validation cases use the standard finite-thickness NACA0012 trailing
edge, Re = 5.95 million, 51 m/s, and a nondimensional unit chord. The physical
Ladson model chord was 0.6010 m; matching Reynolds number makes the continuum
coefficient problem geometrically similar, while the unit chord keeps the
workflow simple. The incompressible solver does not reproduce compressibility,
so Mach 0.15 identifies the source condition rather than a solved variable. The
experimental grit transition at 5% chord is not modelled explicitly; the CFD
Spalart--Allmaras solution is fully turbulent.

The drag-diagnostic cases use the physical 0.6010 m chord and scale the
moment reference point to `0.25c`.

## Coefficients

OpenFOAM integrates pressure and viscous forces on the airfoil. Reported
coefficients are averages over the final 10% of SIMPLE iterations. The
reference area is chord times the artificial extrusion span, so coefficients
remain two-dimensional.

The separate `forces` output is projected onto the same drag direction to
report pressure and viscous contributions. Moment coefficients use a reference
point of `0.25 * chord`; the earlier literal 0.25 m assumption was corrected
for non-unit-chord validation cases.
