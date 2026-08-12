# Verification strategy

Verification and validation are separated into six layers:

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

Thin-airfoil theory is not treated as ground truth for viscous RANS. Agreement
in lift slope only confirms the expected trend in the attached regime.
The experimental comparison validates the attached-flow lift trend, with a
1.95% normalized RMSE and a 2.38% lift-slope difference. It does not validate
drag: mean relative error is 81.1%, and medium-to-fine drag change is still
8.60%. The fixed grit transition in the experiment is also not reproduced by
the fully turbulent model.
