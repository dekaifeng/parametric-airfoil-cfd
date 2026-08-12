# Experimental data

`ladson_1988_table_ix_re5p95m.csv` is a manual transcription of Table IX in
NASA TM-4074 by Charles L. Ladson (1988). It contains the NACA0012 data at
Mach 0.15, Reynolds number 5.95 million, and fixed transition using No. 80-W
grit near 5% chord on both surfaces.

The source model had a 0.6010 m chord and used the standard finite-thickness
NACA0012 trailing edge. Only the four printed columns needed for validation
are reproduced. The repository does not imply that NASA endorses this work.

Primary source: <https://ntrs.nasa.gov/search.jsp?R=19880019495>

`nasa_tmr_sa_alpha10_reference.csv` records the representative grid-converged
values published by the NASA Langley Turbulence Modeling Resource for its
NACA0012 Spalart--Allmaras numerical benchmark at Mach 0.15, Reynolds number
6 million, and 10 degrees. The benchmark uses a sharp trailing edge and is a
numerical reference, not experimental data.

Primary source:
<https://tmbwg.github.io/turbmodels/naca0012numerics_val_sa_withpv.html>

`fun3d_cp_sa.dat` and `cfl3d_cp_sa.dat` are the surface-pressure distributions
published on that same NASA Turbulence Modeling Resource case page for the
finest family-II grid. The files retain their original headers and values. They
are redistributed only as public benchmark inputs; NASA remains the source and
does not endorse this repository.
