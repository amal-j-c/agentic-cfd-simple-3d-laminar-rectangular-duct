# Scientific validation of rectangular duct flow

The saved OpenFOAM v14 solution conserves mass and approaches the fully developed laminar reference. **The velocity field does not meet the fully developed screening criteria within the 200 mm duct.** At 180 mm the sectional axial-velocity discrepancy is 3.02% and the centreline estimate is 5.14% below the matched reference. The section continues to develop through 190 mm. Pressure gradients approach the reference faster than the velocity profile does.

The analysis used ParaView's OpenFOAM reader and cell centres at saved time 156. It extracted 20,000 cells with finite velocity and pressure values. The geometry, dictionaries, and saved solution were read without rerunning the solver.

## Fully developed reference

Let width W = 0.020 m, height H = 0.010 m, G = -dp/dx > 0, and (y,z) span [0,W] x [0,H]. For a steady, incompressible Newtonian fluid in a straight duct with no slip and a fully developed velocity (u(y,z),0,0), axial momentum reduces to

```text
mu (d²u/dy² + d²u/dz²) = -G, with u = 0 on all four walls.
```

Expand the constant forcing as a sine series in z. Its coefficients are 4/(n pi) for odd n and zero for even n. With k_n = n pi/H, each odd mode satisfies a_n'' - k_n² a_n = -4G/(mu n pi), with a_n(0) = a_n(W) = 0. A constant particular solution plus a homogeneous cosh term symmetric about mid-width gives

```text
u(y,z) = 4 G H²/(mu pi³) sum over odd n of
         sin(n pi z/H)/n³ [1 - cosh(k_n(y-W/2))/cosh(k_n W/2)].
```

Integration across the section gives

```text
Q = G W H³/(12 mu) [1 - 192 H/(pi⁵ W) sum over odd n of tanh(k_n W/2)/n⁵].
```

The reference sets Q to the prescribed bulk velocity times section area and solves for G. The maximum occurs at the symmetry centre. Hydraulic diameter is 4A/P, Reynolds number is rho U_bulk D_h/mu, and the **Darcy** friction factor is 2 G D_h/(rho U_bulk²). The calculation uses 256 odd modes. Increasing from 128 to 256 changed the centre speed by 1.18e-9 m/s. Independent area quadrature of the velocity series reproduced Q within 2e-9 relative. [Spiga and Morini, rectangular duct Fourier solution](https://doi.org/10.1016/0735-1933(94)90046-9)

| Fully developed quantity | Value |
| --- | ---: |
| Hydraulic diameter | 13.3333 mm |
| Reynolds number | 266.667 |
| Maximum axial velocity | 0.0398359 m/s |
| Axial pressure gradient, dp/dx | -3.49831 Pa/m |
| Darcy friction factor | 0.233221 |
| Volumetric flow rate | 4.00000e-6 m³/s |
| Fully developed pressure drop over 200 mm | 0.699663 Pa |

## Velocity development

Each requested station linearly interpolates the two adjacent axial layers. The CSV retains all 200 cross-sectional cell-centre locations per station and all three CFD velocity components. The sectional relative L2 discrepancy is the Euclidean norm of the axial CFD-minus-reference values divided by the reference norm. Each cell has equal section area. The centreline estimate averages the four nearest cell centres, and the reference is sampled the same way. The matched reference is 0.0393990 m/s, about 1.10% below the exact centre maximum due to sampling.

| X (mm) | CFD centreline estimate (m/s) | Centreline difference | Sectional relative L2 discrepancy | Mean gauge pressure (Pa) |
| ---: | ---: | ---: | ---: | ---: |
| 20 | 0.0270574 | -31.32% | 22.58% | 0.721330 |
| 50 | 0.0317473 | -19.42% | 12.48% | 0.567061 |
| 100 | 0.0351868 | -10.69% | 6.39% | 0.362184 |
| 150 | 0.0368012 | -6.59% | 3.85% | 0.177468 |
| 180 | 0.0373744 | -5.14% | 3.02% | 0.070461 |
| 190 | 0.0375237 | -4.76% | 2.81% | 0.035161 |

From 150 to 180 mm the centreline increased by 0.0005732 m/s, equivalent to 1.45% of the matched analytical centreline speed. The sectional axial-velocity field changed by 0.887% of the analytical section norm over that interval and by another 0.228% from 180 to 190 mm. Maximum transverse speed decreased from 3.67% of bulk speed at 20 mm to 0.182% at 190 mm. As an analysis choice, the fully developed screen requires the 180 mm profile discrepancy, the 150–180 mm pressure-gradient discrepancy, and the 150–180 mm sectional change to be at most 1% each. Only the sectional change passed. The conclusion is supported by continued axial evolution even without that screen.

## Pressure and mass balance

The pressure plot averages equal-area cells at each axial layer. OpenFOAM's kinematic gauge pressure was multiplied by 1000 kg/m³ to obtain Pascals. The dashed reference is the fully developed gradient anchored to the zero-gauge outlet. It omits developing-flow losses. The CFD mean dropped from 0.917760 Pa at 1 mm to 0.003514 Pa at 199 mm, a drop of 0.914246 Pa across those cell-centre planes.

| Axial fit interval (mm) | CFD mean pressure gradient (Pa/m) | Excess gradient magnitude over reference |
| --- | ---: | ---: |
| 20–50 | -5.10203 | 45.84% |
| 50–100 | -4.08254 | 16.70% |
| 100–150 | -3.69078 | 5.50% |
| 150–180 | -3.56635 | 1.94% |
| 180–190 | -3.52990 | 0.90% |
| 190–200 | -3.51585 | 0.50% |

The 150–180 mm gradient corresponds to an apparent Darcy factor of 0.237756. Its 1.94% excess is a downstream comparison with the fully developed benchmark, with contributions from remaining development and numerical effects unresolved.

The saved patch fluxes were -4.0000000000e-6 m³/s at the inlet and +3.9999999997e-6 m³/s at the outlet, using outward-positive signs. Their net is -3.0e-16 m³/s at monitor precision, a relative mass imbalance of 7.5e-11 and an absolute imbalance of 3.0e-13 kg/s. Independently, sums of written face flux on all 99 internal axial planes were within 2.37e-10 relative of the prescribed flow. Integrating cell-centre velocity by midpoint quadrature differed by up to 1.41% across the duct. This is a difference between two integration methods on discrete fields, strongest near the inlet. The conservative flux is the mass balance measure.

## Limitations and unresolved discrepancies

- **Entrance effects.** The uniform inlet and no-slip walls generate evolving boundary layers. The large upstream differences are comparisons with a different flow state and cannot be assigned to discretization.
- **Outlet effects.** Fixed outlet pressure and zero normal velocity gradient can influence the terminal region. The pressure slope is closest to theory there, while the velocity profile still differs and continues to evolve. The magnitude of the outlet influence is unresolved for this single duct length and boundary treatment.
- **Discretization and sampling.** The downstream velocity and slope discrepancies quantify agreement with theory, with no separate estimate of discretization error. The single mesh provides no refinement sequence or observed order of accuracy. Axial interpolation and four-cell centreline sampling impose additional resolution limits. Numerical residual convergence and a small mass imbalance do not bound spatial error.
- **Analytical and physical assumptions.** The Fourier reference assumes axially invariant, constant-property, steady laminar flow with zero cross-flow and perfectly straight no-slip walls. It omits inlet and outlet development. This is a comparison within an idealized incompressible model for water, without experimental measurements or estimates of real duct roughness, temperature variation, or inlet disturbances.

## Artifacts

- [Analytical reference](results/analytical_reference.json) and [validation data](results/validation_report.json)
- [Velocity profiles](results/velocity_profiles.csv) and [profile plot](results/velocity_profiles.png)
- [Centreline velocity](results/centreline_velocity.png) and [axial pressure](results/pressure_distribution.png)
- [Velocity contours](results/velocity_contour.png) and [pressure contour](results/pressure_contour.png)
- [Fourier reference script](scripts/analytical_solution.py) and [ParaView post-processing script](scripts/postprocess.py)
