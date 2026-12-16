# Surface-pressure validation

The surface-pressure validation case uses NACA0012 at 10 degrees, Reynolds
number 6 million, a 0.601 m chord, and 51 m/s freestream speed. Its 42,338-cell
hybrid boundary-layer mesh targets a 10 micrometre first layer and reports mean
y+ of 1.92 and maximum y+ of 6.84.

`foamToVTK` exports the airfoil patch at the latest converged time. The project
parses the legacy ASCII VTK point-pressure field, keeps one spanwise plane,
de-duplicates points, separates the upper and lower surfaces, and converts
OpenFOAM kinematic pressure to Cp using `p / (0.5 U_inf^2)`.

The comparison datasets are the finest family-II FUN3D and CFL3D surface files
published by the NASA Turbulence Modeling Resource. The quantitative metric
uses FUN3D and linearly interpolates its upper and lower surfaces independently.
It excludes x/c below 0.002 and above 0.98 because the leading-edge suction
peak is singular and the NASA sharp trailing edge does not match the finite
NACA trailing-edge base.

| Metric | Result |
|---|---:|
| Comparison points | 596 |
| Cp mean absolute error | 0.02855 |
| Cp root mean square error | 0.05481 |
| Upper-surface Cp MAE | 0.04637 |
| Lower-surface Cp MAE | 0.01074 |

Integrated lift differs from the NASA FUN3D reference by -0.87%, and the
quarter-chord moment differs by +0.000046. Total drag remains 85.0% high,
primarily because pressure drag is excessive. Agreement of a distributed
surface field is stronger evidence than a single integral coefficient, but it
does not remove the geometry, boundary-condition, compressibility, transition,
or grid-convergence limitations.
