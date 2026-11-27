# Rectangular channel CFD | Consolidated scientific report

**Project phase 14 · Evidence through the completed three-grid study**

The OpenFOAM solution converged numerically and conserved mass. It describes developing laminar flow in the specified finite duct. It failed the study's 1% fully developed agreement screen. Across the six matched mid-width profiles, refinement from 20,000 to 160,000 cells changed axial velocity by 1.68–1.86% in relative L₂ norm. The study establishes mesh sensitivity for the reported quantities. A project-wide mesh-independence claim remains inconclusive because no application-specific tolerance was set and the asymptotic regime was not independently established.

## 1. Problem definition and objectives

Water enters a straight, 200 mm long duct with a 20 × 10 mm rectangular cross-section. The model predicts steady three-dimensional velocity, pressure loss and flow development from a uniform inlet speed of 0.02 m/s. Secondary objectives were to verify mass balance, compare the solution against a fully developed rectangular-duct benchmark at matching flow rate, and estimate mesh sensitivity.

## 2. Software and execution environment

| Interface | Recorded version | Executable or environment |
| --- | --- | --- |
| FreeCAD command line | 1.1.4, revision 20260928 | `freecadcmd.exe` |
| Gmsh command line and Python API | 4.15.2 | `gmsh.exe` and `python.exe` |
| ParaView Python | 6.2.1, Python 3.12.10 | `pvpython.exe` |
| OpenFOAM Foundation | 14, build 14-a4867fc914c1 | `openfoam14`, image `microfluidica/openfoam:14` |
| Docker | Client and Engine 29.9.3, Desktop 4.100.1 | `desktop-linux`, Linux amd64 engine |

The read/write mount was verified from `<mount-root>` to `/work`. The container was limited to two CPU equivalents and 4 GiB RAM; `foamRun` used one process. FreeCAD and ParaView emitted roaming-settings warnings during interface tests yet passed functional assertions. Docker engine access needed an approved execution outside the sandbox. [Integration tests and executable locations](../integration_report.md) · [Container limits](../mesh_study/container_limits.log)

## 3. Governing equations and assumptions

With no gravity, constant density, and kinematic gauge pressure p = p_gauge/ρ, the modeled equations are

```text
∇·U = 0
(U·∇)U = −∇p + ν∇²U
```

The model assumes incompressible, isothermal, Newtonian, laminar flow with no slip. All three velocity components are solved. It uses constant viscosity and OpenFOAM's laminar Stokes stress model. These assumptions are consistent with the specified idealized water case at Re = 266.67. They were assessed for internal consistency and have no independent experimental confirmation. [Physics report](../physics_report.json) · [Runtime model selection](../logs/solver.log)

## 4. Geometry and mesh construction

FreeCAD created a solid from the origin to (200, 20, 10) mm. Native and independently reopened STEP checks passed for validity, one solid, six faces, eight vertices, twelve edges, 40,000 mm³ volume and 200 mm² on each end. Inlet and outlet are the X-normal faces. The four remaining faces are walls. [Geometry report](../geometry/geometry_report.json) · [FreeCAD execution log](../logs/geometry_creation.log) · [STEP input](../geometry/channel.step)

The Gmsh Python API imported the FreeCAD STEP, scaled its coordinates by 0.001 to metres, and applied transfinite structured meshing with recombination. The medium mesh has 100 × 20 × 10 cells, 23,331 nodes and 20,000 hexahedra. The export was reopened and verified as ASCII MSH 2.2 with physical groups `fluid`, `inlet`, `outlet`, and `walls`. `gmshToFoam` preserved the SI scale and volume. [Gmsh report](../mesh/mesh_report.json) · [Gmsh log](../logs/mesh_generation.log) · [Conversion log](../logs/mesh_conversion.log)

## 5. Mesh quality

| Medium mesh check | Measured value |
| --- | ---: |
| SI bounding box size | 0.200 × 0.020 × 0.010 m |
| Connected regions | 1 |
| Domain volume | 4.0 × 10⁻⁵ m³ |
| Minimum and maximum cell volume | 2.0 × 10⁻⁹ m³ each |
| Maximum non-orthogonality | 0° |
| Maximum skewness | 1.09421 × 10⁻¹³ |
| Maximum aspect ratio | 2.0 |
| Inlet / outlet | 200 faces and 0.0002 m² each, type `patch` |
| Walls | 6,000 faces, type `wall` |

Full topology and geometry checks reported `Mesh OK.` on all three grids. These checks establish mesh integrity and quality. Spatial adequacy is assessed separately in the refinement study. [Medium mesh report](../mesh/openfoam_mesh_report.json) · [Medium checkMesh](../logs/checkMesh.log) · [Coarse checkMesh](../mesh_study/coarse/logs/study_checkMesh.log) · [Fine checkMesh](../mesh_study/fine/logs/study_checkMesh.log)

## 6. Material, boundary and initial conditions

| Item | Velocity or property | Kinematic gauge pressure |
| --- | --- | --- |
| Water | ρ = 1000 kg/m³, μ = 0.001 Pa·s, ν = 1.0 × 10⁻⁶ m²/s | p in m²/s² |
| Inlet at 0 mm | Fixed uniform (0.02, 0, 0) m/s | Zero normal gradient |
| Outlet at 200 mm | Zero normal gradient | Fixed zero |
| Four walls | No slip | Zero normal gradient |
| Internal initial fields | Uniform zero | Uniform zero |

The volumetric target is 4.0 × 10⁻⁶ m³/s and the corresponding mass flow is 0.004 kg/s. Foundation v14's installed tutorials and `foamDictionary` were used to verify the field and transport dictionaries. [Velocity](../0/U) · [Pressure](../0/p) · [Physical properties](../constant/physicalProperties) · [Momentum transport](../constant/momentumTransport) · [Physics verification](../physics_report.json)

## 7. Numerical discretization and solver

`foamRun` used the `incompressibleFluid` module in steady SIMPLE mode with a momentum predictor and zero extra non-orthogonal correctors for the orthogonal mesh. The finite-volume schemes use bounded Gauss linear-upwind for momentum convection, linear gradients and interpolation, and corrected linear diffusion. Linear-upwind reconstruction is formally second order on the structured grid. The observed order depends on the quantity, boundary effects, and reconstruction used for sampling.

| Control | Value and reason |
| --- | --- |
| Pressure and correction solver | GAMG with Gauss–Seidel smoothing for the elliptic pressure system |
| Velocity solver | `smoothSolver` with symmetric Gauss–Seidel |
| Linear tolerance | Absolute normalized residual 10⁻⁹, relative early exit disabled |
| Outer convergence | Initial normalized residual below 10⁻⁶ for p and U |
| Under-relaxation | 0.3 for pressure fields, 0.7 for velocity equations |
| Iteration and output limits | 2,000 iterations and fields every 100 iterations, plus final fields at convergence |

Pressure damping stabilizes the pressure correction, while the larger velocity factor permits faster momentum updates. The linear tolerance controls each matrix solve. SIMPLE convergence compares the initial residuals of the coupled iteration against its separate tolerance. [Schemes](../system/fvSchemes) · [Solution controls](../system/fvSolution) · [Run controls](../system/controlDict) · [Numerical setup checks](../numerical_configuration_report.json)

## 8. Execution and numerical convergence

The medium run passed the pre-simulation mesh check, initialized at time 0, returned exit code 0, and reported `SIMPLE solution converged in 156 iterations`. Written `U`, `p`, and `phi` values were finite. Residuals were non-monotonic earlier and declined throughout the final 20 iterations. Both the solver-exit and residual-convergence tests passed independently.

| Field | Final iteration initial residual | Final linear residual |
| --- | ---: | ---: |
| p | 5.09804 × 10⁻⁷ | 7.45544 × 10⁻¹⁰ |
| Ux | 5.07933 × 10⁻⁹ | 3.92847 × 10⁻¹⁰ |
| Uy | 3.71071 × 10⁻⁷ | 2.50375 × 10⁻¹⁰ |
| Uz | 9.26777 × 10⁻⁷ | 6.46627 × 10⁻¹⁰ |

![Medium SIMPLE residual history and convergence target](../results/residuals.png)

[Complete solver log](../logs/solver.log) · [Pre-run checkMesh](../logs/pre_simulation_checkMesh.log) · [Residual history](../results/residuals.csv) · [Convergence report](../results/convergence_report.json)

## 9. Mass conservation

| Medium result | Value |
| --- | ---: |
| Signed inlet flow, outward-positive | −4.0000000000 × 10⁻⁶ m³/s |
| Signed outlet flow, outward-positive | +3.9999999997 × 10⁻⁶ m³/s |
| Absolute mass imbalance | 3.0 × 10⁻¹³ kg/s |
| Relative mass imbalance | 7.5 × 10⁻¹¹ |
| Final local / global / cumulative continuity error | 1.750 × 10⁻¹⁰ / −6.539 × 10⁻¹² / 1.791 × 10⁻⁹ |

The patch imbalance uses saved monitor precision. Independent integration of written face fluxes on all 99 internal axial planes matched the target within 2.37 × 10⁻¹⁰ relative. The cell-centre velocity quadrature differed by up to 1.41% near the inlet because it is a separate sampled estimate rather than the conservative face flux. [Mass conservation analysis](../results/mass_conservation.json) · [Internal face-flux check](../results/validation_report.json)

## 10. ParaView analysis

The OpenFOAM reader and Cell Centers filter loaded the 20,000 cells at time 156. Section samples at 20, 50, 100, 150, 180 and 190 mm were linearly interpolated in X. The full medium cross-section data include 200 samples per station. A four-cell centreline estimate was compared with the analytical solution at the same sample locations. Equal-area pressure averages were converted to gauge Pascals with p_Pa = 1000 p. Interior speed magnitude spanned 0.00192846–0.0376561 m/s. Interior gauge pressure spanned 0.00348385–0.997274 Pa. Prescribed wall speed and outlet gauge pressure are zero.

![Axial velocity contours at 20 and 180 mm](../results/velocity_contour.png)

![Mid-width gauge pressure contour](../results/pressure_contour.png)

[ParaView case marker](../result.foam) · [Profile data](../results/velocity_profiles.csv) · [Post-processing code](../scripts/postprocess.py) · [Validation data](../results/validation_report.json)

## 11. Analytical validation

For fully developed u(y,z), the axial momentum equation is μ(∂²u/∂y² + ∂²u/∂z²) = −G with G = −dp_Pa/dx and no slip. Expanding the forcing in sine modes across H gives odd coefficients 4/(nπ); enforcing the side-wall conditions supplies the hyperbolic-cosine correction across W.

```text
u(y,z) = 4 G H²/(μπ³) Σ[n odd] sin(nπz/H)/n³
         × [1 − cosh(nπ(y−W/2)/H)/cosh(nπW/(2H))]
Q = G W H³/(12μ) × [1 − 192H/(π⁵W) Σ[n odd] tanh(nπW/(2H))/n⁵]
```

The 256-term reference sets Q from the prescribed inlet and solves for G. It gives D_h = 13.3333 mm, Re = 266.667, maximum speed 0.0398359 m/s, dp/dx = −3.49831 Pa/m, Darcy friction factor 0.233221 and 200 mm developed pressure drop 0.699663 Pa. The matched four-cell centreline reference is 0.0393990 m/s. [Analytical derivation and methods](../scientific_validation_report.md) · [Reference calculation](../results/analytical_reference.json) · [Spiga and Morini, 1994](https://doi.org/10.1016/0735-1933%2894%2990046-9)

| X (mm) | CFD centreline (m/s) | Difference from matched reference | Sectional relative L₂ difference | Mean gauge pressure (Pa) |
| ---: | ---: | ---: | ---: | ---: |
| 20 | 0.0270574 | −31.32% | 22.58% | 0.721330 |
| 50 | 0.0317473 | −19.42% | 12.48% | 0.567061 |
| 100 | 0.0351868 | −10.69% | 6.39% | 0.362184 |
| 150 | 0.0368012 | −6.59% | 3.85% | 0.177468 |
| 180 | 0.0373744 | −5.14% | 3.02% | 0.070461 |
| 190 | 0.0375237 | −4.76% | 2.81% | 0.035161 |

The 150–180 mm fit gave −3.56635 Pa/m and apparent Darcy factor 0.237756, 1.94% above the developed benchmark in magnitude. The 190–200 mm slope was within 0.50%, but the velocity continued developing. The 1% screen required agreement in the 180 mm profile, the 150–180 mm pressure slope, and the change in velocity profile from 150 to 180 mm. Only the profile-change test passed at 0.887%. The CFD pressure drop between its first and last cell-centre planes, X = 1 and 199 mm, was 0.914246 Pa. The inlet and outlet conditions differ from the ideal developed reference, so that drop includes developing-flow contributions.

![Six matched mid-width velocity profiles](../results/velocity_profiles.png)

![Centreline velocity development against the sampled analytical reference](../results/centreline_velocity.png)

![Cross-sectional mean pressure and outlet-anchored analytical gradient](../results/pressure_distribution.png)

## 12. Mesh independence and discretization uncertainty

The coarse and fine meshes were generated from the same STEP geometry. All cases used byte-identical physical and numerical inputs. The medium solution was reused after independent convergence checks. ParaView interpolated mid-width profiles at common physical coordinates on all grids and used the same axial coordinates and intervals for pressure comparison. The three study meshes are 50 × 10 × 5, 100 × 20 × 10 and 200 × 40 × 20, with a factor of two in each linear spacing. Mid-width profiles changed by 6.50–8.51% from coarse to medium and 1.68–1.86% from medium to fine, relative to the finer profile.

| Observable | Coarse | Medium | Fine | Medium-to-fine change | Observed order | Conditional fine GCI |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Centreline Ux at 180 mm (m/s) | 0.0358641 | 0.0373744 | 0.0381237 | 1.97% | 1.011 | 2.42% |
| Pressure drop, 20–190 mm (Pa) | 0.644882 | 0.686168 | 0.701308 | 2.16% | 1.447 | 1.56% |
| Pressure gradient, 150–180 mm (Pa/m) | −3.33379 | −3.56641 | −3.63182 | 1.80% | 1.830 | 0.88% |

The gradient values here use a common interpolated coordinate grid, which accounts for the slight difference from the Phase 12 native-layer fit. Conditional Richardson and GCI estimates assume a dominant power-law error term with a safety factor of 1.25. The study screened for monotonicity, contraction, apparent order, and saved-iterate drift. All 18 scalars passed that screen. The largest observed saved-iterate drift was 0.153% of its corresponding medium-to-fine gap where prior snapshots existed. One trio of meshes is insufficient to establish the asymptotic regime independently. Conditional GCI estimates include effects of sampling and cannot quantify inlet or outlet modelling uncertainty. [Mesh study report](../mesh_study/mesh_independence_report.md) · [Comparison data](../mesh_study/comparison.csv) · [GCI and extrapolation data](../mesh_study/gci_report.json) · [Celik et al., 2008](https://doi.org/10.1115/1.2960953)

![Velocity and centreline comparison across meshes](../mesh_study/velocity_comparison.png)

![Pressure comparison on common coordinates](../mesh_study/pressure_comparison.png)

![Refinement trends and conditional extrapolation](../mesh_study/mesh_convergence.png)

## 13. Computational performance

| Grid | Hex cells | SIMPLE iterations | CPU seconds | Wall seconds | Sampled peak RSS | Relative mass imbalance |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Coarse | 2,500 | 100 | 0.832 | 2 | 138.1 MiB | 1.15 × 10⁻⁹ |
| Medium | 20,000 | 156 | 7.754 | 9 | 160.4 MiB | 7.50 × 10⁻¹¹ |
| Fine | 160,000 | 216 | 99.690 | 102 | 332.6 MiB | 5.75 × 10⁻¹⁰ |

The coarse and fine solves ran sequentially. Neither reached the 600 s guard or the 3 GiB sampled solver RSS guard. Wall times have whole-second resolution. Linux VmHWM was sampled at 0.2 s intervals and is a lower bound on process peak, with container-wide consumption outside this measurement. These are solver times and exclude CAD, meshing and post-processing.

![Solver time and sampled peak memory by grid](../mesh_study/computational_performance.png)

[Coarse solver log](../mesh_study/coarse/logs/solver.log) · [Medium execution report](../results/execution_report.json) · [Fine solver log](../mesh_study/fine/logs/solver.log)

## 14. Scientific limitations

- **Entrance development.** The uniform inlet forms boundary layers, so the upstream difference from a fully developed Fourier solution cannot be assigned to discretization.
- **Outlet influence.** The fixed-pressure, zero-gradient-velocity condition can affect the terminal flow. The available cases change mesh resolution while preserving duct length and outlet treatment, leaving outlet influence unresolved.
- **Spatial error.** Refinement reduces the measured changes but yields observable-dependent order and conditional uncertainty. Point and profile reconstruction also contribute. A converged linear or SIMPLE residual, acceptable mesh quality, and a small mass imbalance do not bound spatial error.
- **Physical scope.** Real-duct roughness, temperature variations, three-dimensional inflow disturbances, and measurement uncertainty were outside the idealized model. No experimental comparison was performed.
- **Replay evidence.** Each production phase has logs and artifacts. The new PowerShell workflow passed syntax and host preflight checks. Its Docker gate, fresh FreeCAD export, Gmsh generation, conversion, solve, and post-processing were exercised in the historical phases but have not been tested together through the new wrapper. The wrapper covers the medium reference simulation. It does not recreate the original resource sampling or launch the coarse/fine study.

## 15. Independent verdicts

| Category | Verdict | Basis |
| --- | --- | --- |
| Software integration | **PASS** | FreeCAD, Gmsh CLI/API, ParaView, and Docker/OpenFOAM passed functional checks. |
| Geometry validity | **PASS** | Native and independently reopened STEP topology, dimensions, faces and volume agreed. |
| Mesh quality | **PASS** | All three grids passed full geometry and topology checks. The medium grid has one region, positive volumes and negligible skewness. |
| Physical model validity | **PASS** | Equations, properties and boundary conditions are consistent with the specified idealized developing laminar-water problem. Experimental validation remains outside scope. |
| Numerical convergence | **PASS** | All runs completed and met the common pressure and velocity residual thresholds. |
| Mass conservation | **PASS** | All runs had relative boundary imbalance below 1.2 × 10⁻⁹ at the recorded precision. Medium internal face planes independently verified the flux. |
| Analytical agreement | **FAIL** | The medium result failed the declared fully developed agreement screen. The benchmark describes a different flow state near the entrance, and the velocity profile still evolves downstream. |
| Mesh independence | **INCONCLUSIVE** | Medium-to-fine differences are measurable. No application-specific tolerance was set, and asymptotic behavior remains unconfirmed. |
| Reproducibility | **INCONCLUSIVE** | Inputs, sources, logs and hashes are available. The consolidated workflow has not been replayed end to end. |

**Final scientific verdict.** The retained data support a numerically converged, mass-conserving simulation of developing laminar water flow in the specified duct. They do not support treating the result as fully developed, experimentally validated or demonstrably mesh-independent. No simulation was rerun for this report. [Replay guide](../README.md) · [File inventory and hashes](project_manifest.json)
