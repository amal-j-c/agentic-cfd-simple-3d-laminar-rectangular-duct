# Rectangular duct mesh independence study

All cases use byte-identical geometry, initial conditions, material properties, physical models, and numerical controls. The medium solution was copied after checking its prior execution and convergence reports. Coarse and fine were run sequentially with the existing 2-CPU, 4 GiB Docker limits. Each mesh passed full topology and geometry checks.

| Mesh | Hex cells | Iterations | Execution | Convergence | Relative mass imbalance | CPU s | Wall s | Sampled peak MiB |
|---|---:|---:|---|---|---:|---:|---:|---:|
| coarse | 2,500 | 100 | PASS | PASS | 1.15e-09 | 0.832 | 2 | 138.1 |
| medium | 20,000 | 156 | PASS | PASS | 7.5e-11 | 7.754 | 9 | 160.4 |
| fine | 160,000 | 216 | PASS | PASS | 5.75e-10 | 99.690 | 102 | 332.6 |

Peak memory is the highest sampled Linux process VmHWM at 0.2 s intervals and is a lower bound. New runs used 600 s wall-time and 3 GiB sampled RSS stop guards. Medium timing and memory come from the original run. All times describe the solver, with whole-second wall-time resolution.

## Matched-coordinate differences

ParaView read the written pressure and velocity fields at cell centres. Axial and transverse interpolation use the same physical coordinates on all meshes. Profiles use mid-width and Z = 1–9 mm, inside the centre-sample support of the coarsest mesh. The centreline uses interpolation between the central cells. Cross-sectional pressure is an equal-area average converted to Pascals with the water density. Interval gradients are least-squares fits using the same 1 mm sampling and endpoints on each mesh.

| X (mm) | Coarse → medium profile L₂ change | Medium → fine profile L₂ change |
|---:|---:|---:|
| 20 | 8.509% | 1.864% |
| 50 | 7.003% | 1.679% |
| 100 | 6.555% | 1.710% |
| 150 | 6.508% | 1.746% |
| 180 | 6.507% | 1.762% |
| 190 | 6.502% | 1.767% |

Each L₂ difference is normalized by the finer profile. Scalar changes below are normalized by the absolute finer result.

| Scalar | Coarse | Medium | Fine | Coarse → medium | Medium → fine | GCI |
|---|---:|---:|---:|---:|---:|---|
| centreline Ux 180 mm | 0.035864085 | 0.037374415 | 0.03812365 | 4.041% | 1.965% | 2.418% conditional |
| pressure drop 20 190 mm | 0.644882 | 0.6861684 | 0.70130781 | 6.017% | 2.159% | 1.562% conditional |
| pressure gradient 150 180 mm | -3.333793 | -3.5664127 | -3.6318191 | 6.523% | 1.801% | 0.881% conditional |
| pressure gradient 180 190 mm | -3.2995992 | -3.5299257 | -3.5947451 | 6.525% | 1.803% | 0.883% conditional |

## Richardson extrapolation and GCI

The linear refinement ratio is 2 in each direction. Of 18 scalar sequences, 18 passed the screening for a conditional estimate. For a monotone contracting sequence, the observed order is log₂(|coarse − medium|/|medium − fine|). The extrapolated value is fine + (fine − medium)/(2ᵖ − 1). Fine GCI is 1.25 times the relative medium-to-fine difference divided by (2ᵖ − 1). Estimates are withheld for non-monotonic, non-contracting, or extreme-order sequences, or when a solver did not converge. The apparent-order screen of 0.25–3 is an analysis choice. A previous saved snapshot was compared with each final result where available. Estimates are also withheld when that drift exceeds 25% of the medium-to-fine gap. This is a sensitivity screen, not a bound on the remaining iterative error. A three-grid fit cannot independently establish asymptotic behavior. [Celik et al.](https://doi.org/10.1115/1.2960953)

## Limitations

Mesh sensitivity varies by quantity and location. There is no specified acceptance tolerance for declaring mesh independence. GCI values are conditional discretization estimates for the selected observables, with interpolation and iterative errors unresolved. Refinement comparisons preserve the uniform inlet and pressure outlet, so they do not isolate entrance or outlet model error. Scientific accuracy and fully developed behavior remain separate from residual and mesh convergence.

See [comparison.csv](comparison.csv) for all sampled curves and [gci_report.json](gci_report.json) for per-quantity estimates and exclusions.
