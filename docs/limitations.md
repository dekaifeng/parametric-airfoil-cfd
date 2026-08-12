# Limitations

- Two-dimensional steady RANS cannot reproduce three-dimensional tip effects
  or inherently unsteady separated flow.
- The current mesh is wall-modelled and drag remains more mesh-sensitive than
  lift; it is intended for comparative trends, not certification-quality drag.
- The Spalart--Allmaras model does not explicitly resolve laminar-to-turbulent
  transition.
- The rectangular far field and finite domain introduce modelling error.
- Deep-stall predictions from a steady solver should be interpreted
  qualitatively.
- No wind-tunnel, flight-test, proprietary, or company data are included.
- Results are not suitable for aircraft design approval or safety decisions.
