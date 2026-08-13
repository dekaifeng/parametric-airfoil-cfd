# Verification strategy

Verification and validation are separated into fourteen layers:

1. Unit tests check NACA parsing, geometric closure and symmetry, configuration
   validation, freestream rotation, boundary conversion, and output parsing.
2. Every generated mesh must pass standard `checkMesh`; extended geometry and
   topology diagnostics are recorded separately.
3. A three-level mesh study reports the observed changes in lift and drag.
4. The attached-flow CFD lift slope is compared with the inviscid thin-airfoil
   prediction of 2 pi per radian as a physics sanity check.
5. Five angles are compared with Ladson's NACA0012 wind-tunnel measurements at
   Mach 0.15 and Re = 5.95 million.
6. A separate three-level boundary-layer mesh study at 10.12 degrees reports
   coefficient sensitivity while holding the first-layer height fixed.
7. Finite and closed trailing-edge cases isolate pressure and viscous drag and
   are compared with the NASA SA numerical component reference.
8. Mixed-cell VTK front-plane extraction and triangulation have a unit test;
   generated PNG and 72-frame GIF artifacts are visually inspected.
9. Wall pressure extracted from the converged OpenFOAM patch is compared with
   finest-grid NASA FUN3D and CFL3D Cp distributions on upper and lower
   surfaces.
10. Generalized Richardson extrapolation and GCI quantify fine-grid uncertainty
    for lift and drag with the actual nonuniform cell-count refinement ratios.
11. Thin-airfoil coefficients are unit-tested against the symmetric 2 pi slope
    and the known NACA2412 zero-lift angle and quarter-chord moment.
12. Four camber levels are independently meshed and solved with low-y+ RANS;
    mesh quality, tail statistics, theory agreement, and force decomposition
    are recorded rather than relying on a single selected design.
13. Eight additional CFD runs extend the four candidates to a 12-point,
    three-angle operating envelope while reusing only cases with identical
    geometry, flow, mesh, and solver configuration.
14. Lift-curve linearity, final-tail coefficient variation, y+, and explicit
    preconfigured lift/moment constraints are reported for every candidate.

Thin-airfoil theory is not treated as ground truth for viscous RANS. Agreement
in lift slope only confirms the expected trend in the attached regime.
The experimental comparison validates the attached-flow lift trend, with a
1.95% normalized RMSE and a 2.38% lift-slope difference. It does not validate
drag: mean relative error is 81.1%, and medium-to-fine drag change is still
8.60%. The fixed grit transition in the experiment is also not reproduced by
the fully turbulent model.

Phase 3 shows that viscous drag is within about 2--3% of the NASA numerical
reference, whereas pressure drag is 145--177% high. This is diagnostic evidence,
not a claim of drag validation.

Phase 4 gives a FUN3D Cp MAE of 0.0286 and RMSE of 0.0548 over 596 points away
from the leading-edge singularity and trailing-edge base. The fine-grid GCI is
2.40% for lift and 17.98% for drag. Lift convergence is oscillatory, while drag
is monotonic with an asymptotic ratio of 0.921. Consequently, surface-pressure
and lift trends are supported, but grid-independent drag is not.

Phase 5 confirms the analytic camber trend with CFD lift R-squared of 0.999995.
All four meshes pass `checkMesh`, maximum y+ is 1.073, and the maximum lift
standard deviation over the final 10% of iterations is 2.03e-6. These checks
support a comparative camber study at the specified operating point, not a
global aerodynamic optimum.

Phase 6 gives a minimum three-angle lift-fit R-squared of 0.99959, maximum y+
of 1.374, and maximum final-tail lift standard deviation of 2.34e-5. All eight
new meshes pass standard `checkMesh`. Under the preconfigured 4-degree lift
threshold of 0.55 and envelope moment limit of 0.06, NACA2412 is the only
candidate that passes both constraints.
