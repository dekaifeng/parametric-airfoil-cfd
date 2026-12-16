# Limitations

- Two-dimensional steady RANS cannot reproduce three-dimensional tip effects
  or inherently unsteady separated flow.
- The solver is incompressible. The Mach 0.15 label comes from the reference
  dataset; compressibility effects are not represented.
- Boundary-layer meshes target y+ near one, but extended `checkMesh` diagnostics
  flag small determinants in high-aspect-ratio cells.
- Drag remains mesh-sensitive and is 81.1% high on average against the selected
  wind-tunnel rows; it is not a validated quantitative output.
- Targeted wake refinement and trailing-edge closure reduce but do not resolve
  excessive pressure drag. Formal GCI still gives 17.98% fine-grid uncertainty
  for drag; a validated structured-grid solution remains future work.
- The NASA numerical Cp benchmark uses a sharp trailing edge and point-vortex
  outer boundary condition. The delivered OpenFOAM comparison instead uses the
  standard finite-thickness trailing edge and a finite rectangular far field.
- Cp error metrics exclude x/c below 0.002 and above 0.98 to avoid the
  leading-edge singular region and unmatched trailing-edge base geometry.
- The Spalart--Allmaras model does not explicitly resolve laminar-to-turbulent
  transition.
- The rectangular far field and finite domain introduce modelling error.
- Deep-stall predictions from a steady solver should be interpreted
  qualitatively.
- Public wind-tunnel values from NASA TM-4074 are included as a small,
  attributed transcription. No flight-test, proprietary, or company data are
  included.
- Results are not suitable for aircraft design approval or safety decisions.
- The particle GIF visualizes advection through a converged steady field; it is
  not a time-accurate transient simulation.
- The 51-design screen uses inviscid thin-airfoil theory: thickness has no
  aerodynamic effect in that model, and separation and viscous drag are absent.
- The camber confirmation study runs four profiles at one angle and Reynolds
  number and does not validate cambered profiles against wind-tunnel data.
- The design study does not optimize total drag because pressure drag remains
  mesh-sensitive; drag is reported as a comparative diagnostic.
- The NACA0012 design mesh has maximum non-orthogonality of 78.2 degrees,
  although standard `checkMesh` passes and coefficient tails are stable.
  Higher-quality structured grids remain desirable.
- The operating envelope covers 0, 4, and 8 degrees at one Reynolds number
  (attached-flow regime only; stall, transition, and Reynolds-number effects
  are not included).
- Selecting NACA2412 depends on the two configured lift and moment thresholds;
  different constraints would select a different profile.
- OpenFOAM moment values use the repository's configured sign convention;
  only absolute moment enters the envelope constraint.
