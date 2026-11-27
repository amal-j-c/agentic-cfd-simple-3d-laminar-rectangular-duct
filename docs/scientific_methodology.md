# Scientific methodology

| Step | Method and evidence |
| --- | --- |
| 1. Interface discovery and verification | Independent smoke tests, versions and bind access. [Integration](../integration_report.md) |
| 2. CAD geometry | FreeCAD Part box with boundary tags. [Native model](../geometry/channel.FCStd) |
| 3. STEP export and verification | Export reopened in a separate FreeCAD process. [Verification](../geometry/geometry_report.json) |
| 4. Structured mesh generation | STEP import, mm-to-m scaling, transfinite hexahedra. [Gmsh evidence](../mesh/mesh_report.json) |
| 5. Mesh conversion | `gmshToFoam`, physical groups to patches and cell zone. [Conversion log](../logs/mesh_conversion.log) |
| 6. Mesh quality | Full geometry/topology checks, patch counts, shape and volume. [checkMesh](../logs/checkMesh.log) |
| 7. Physical model | Isothermal Newtonian water with laminar transport. [Physics](../physics_report.json) |
| 8. Boundary and initial conditions | Fixed inlet U, fixed outlet pressure, no slip, zero initial internal fields. [Initial fields](../0/) |
| 9. Numerical discretization | Steady finite volume, bounded linear-upwind convection and corrected diffusion. [Schemes](../system/fvSchemes) |
| 10. Solver configuration | SIMPLE, GAMG pressure, smoothSolver velocity, per-solve 1e-9, outer 1e-6. [Controls](../system/fvSolution) |
| 11. CFD simulation | `foamRun` with `incompressibleFluid`. [Complete log](../logs/solver.log) |
| 12. Numerical convergence | Reanalyzed residuals, termination and field finiteness. [Report](../results/convergence_report.json) |
| 13. Mass conservation | Signed patch monitors and internal face-flux sums. [Mass report](../results/mass_conservation.json) |
| 14. ParaView post-processing | Cell centres, axial interpolation and equal-area pressure average. [Code](../scripts/postprocess.py) |
| 15. Analytical derivation | Fully developed rectangular duct Poisson equation and odd Fourier modes. [Derivation](../scientific_validation_report.md) |
| 16. Quantitative comparison | Six common axial stations, matched samples, centreline and pressure fits. [Validation](../results/validation_report.json) |
| 17. Grid study | 2,500/20,000/160,000 hex cells, common physics and coordinates. [Study](../mesh_study/mesh_independence_report.md) |
| 18. Richardson extrapolation | Conditional estimates for monotone, contracting sequences at r=2. [Estimates](../mesh_study/gci_report.json) |
| 19. Grid Convergence Index | Safety factor 1.25 with explicit screening and asymptotic caveats. [GCI](../mesh_study/gci_report.json) |
| 20. Computational performance | Solver wall and CPU times and sampled process RSS. [Performance](../mesh_study/computational_performance.png) |
| 21. Scientific reporting and reproducibility | Cross-referenced findings, failure criteria, scripts, and file checksums. [Final report](../reports/FINAL_CFD_REPORT.md) |

SIMPLE residual stopping criteria, the 1% fully developed screen, and the proposed 1% mesh-sensitivity screen answer different questions. No one of these substitutes for physical validation. The numerical results are retained from the original run and subsequent grid study.
