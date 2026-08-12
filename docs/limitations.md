# Limitations

- Two-dimensional steady RANS cannot reproduce three-dimensional tip effects
  or inherently unsteady separated flow.
- Boundary-layer meshes target y+ near one, but extended `checkMesh` diagnostics
  flag small determinants in high-aspect-ratio cells.
- Drag remains mesh-sensitive and is 81.1% high on average against the selected
  wind-tunnel rows; it is not a validated quantitative output.
- The Spalart--Allmaras model does not explicitly resolve laminar-to-turbulent
  transition.
- The rectangular far field and finite domain introduce modelling error.
- Deep-stall predictions from a steady solver should be interpreted
  qualitatively.
- Public wind-tunnel values from NASA TM-4074 are included as a small,
  attributed transcription. No flight-test, proprietary, or company data are
  included.
- Results are not suitable for aircraft design approval or safety decisions.
