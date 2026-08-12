# Verification strategy

Verification is separated into four layers:

1. Unit tests check NACA parsing, geometric closure and symmetry, configuration
   validation, freestream rotation, boundary conversion, and output parsing.
2. Every generated mesh runs `checkMesh -allGeometry -allTopology`.
3. A three-level mesh study reports the observed changes in lift and drag.
4. The attached-flow CFD lift slope is compared with the inviscid thin-airfoil
   prediction of 2 pi per radian as a physics sanity check.

Thin-airfoil theory is not treated as ground truth for viscous RANS. Agreement
in lift slope only confirms the expected trend in the attached regime.
Experimental validation remains out of scope until a traceable public wind
tunnel dataset and matched transition/roughness assumptions are added.
