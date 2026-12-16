# Parametric NACA design study

The design study separates inexpensive analytic screening from CFD confirmation.
The configured space contains 51 NACA four-digit geometries: camber of 0--4%,
camber positions from 30--60% chord, and thicknesses of 9%, 12%, and 15%.
Symmetric profiles use one canonical camber position, yielding 17 unique camber
lines.

## Analytic screen

The project numerically integrates the Fourier coefficients used in classical
thin-airfoil theory. It reports lift, the standard-sign quarter-chord moment,
and zero-lift angle. Tests recover the 2 pi per-radian lift slope for NACA0012
and approximately -2.08 degrees zero-lift angle for NACA2412.

Thin-airfoil theory is independent of thickness. The three thickness variants
therefore collapse onto each camber-line point in the analytic plot; thickness
is retained in the CSV so it can be used by later viscous or structural stages.

## CFD confirmation

NACA0012, 1412, 2412, and 4412 are solved at 4 degrees and Re = 1 million.
Each case receives a newly generated 32,947--36,318-cell hybrid mesh with a
20 micrometre first layer, low-Re wall treatment, trailing-edge refinement,
and wake refinement.

The RANS lift/theory regression has slope 0.8674, intercept 0.0256, and
R-squared 0.999995. The analytic mean absolute lift error is 0.0590. CFD lift
nearly doubles from NACA0012 to NACA4412, while pressure drag more than doubles
and standard-sign thin-airfoil moment magnitude increases. Viscous drag changes
by only 0.000304 across the four cases.

OpenFOAM and thin-airfoil moment columns retain their native sign conventions;
the latter is explicitly named `cm_c4_theory_standard`. They should not be
compared by sign without transforming conventions.

`design-study` runs all CFD cases and generates reports. `design-report`
regenerates the CSV, metrics, and figure from existing case directories without
rerunning OpenFOAM.
