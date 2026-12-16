# Multi-condition operating envelope

The operating-envelope study evaluates NACA0012, 1412, 2412, and 4412 at 0, 4,
and 8 degrees and Re = 1 million. The 4-degree cases are reused from the
parametric design study because all geometry, flow, mesh, wall-treatment, and
solver settings are identical. Eight other points are independently meshed and
solved.

## Decision rule

The configuration states two constraints before the results are processed:

- lift coefficient at 4 degrees must be at least 0.55;
- maximum absolute quarter-chord moment over 0--8 degrees must be at most 0.06.

This rule deliberately excludes drag, since the validation and GCI studies show
that pressure drag is not yet grid-independent on these unstructured meshes.

NACA0012 and NACA1412 fail the lift threshold. NACA4412 exceeds the moment
limit. NACA2412 gives lift 0.6040 at 4 degrees and maximum absolute moment
0.0462, so it is the only balanced candidate under these two requirements.

## Numerical checks

All eight new meshes pass standard `checkMesh`. The complete matrix has maximum
y+ of 1.374 and maximum lift standard deviation of 2.34e-5 over the final 10%
of solver iterations. Three-point lift-curve R-squared values range from
0.99959 to 0.99993, consistent with attached near-linear behavior.

`operating-envelope` runs the missing 0- and 8-degree cases, reuses the four
existing 4-degree cases, and writes reports. `envelope-report` regenerates the
CSV metrics and figure without rerunning CFD.
