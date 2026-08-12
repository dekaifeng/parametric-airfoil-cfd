# Grid convergence and GCI

Phase 4 applies the generalized Grid Convergence Index procedure to the three
Phase 2 boundary-layer meshes at 10.12 degrees and Reynolds number 5.95
million. The refinement ratios are derived from the square root of the 2D cell
count ratios, so the nonuniform sequence is retained rather than replaced by a
nominal refinement factor.

| Quantity | Observed order | Extrapolated value | Fine GCI | Coarse GCI | Asymptotic ratio | Behaviour |
|---|---:|---:|---:|---:|---:|---|
| Lift | 3.195 | 1.06430 | 2.40% | 1.31% | 0.331 | Oscillatory |
| Drag | 2.982 | 0.01907 | 17.98% | 26.46% | 0.921 | Monotonic |

The lift sequence changes sign between refinement steps. Its apparent order
and extrapolated value are therefore reported for transparency, but should not
be interpreted as an asymptotic convergence proof. Drag is monotonic and its
asymptotic ratio is near one, yet its fine-grid uncertainty remains large.

The calculation follows the generalized Celik et al. formulation with a 1.25
safety factor. Reproducible inputs are in `results/validation_mesh_study.csv`,
and the generated metrics are in `results/gci_metrics.csv`.
