# Evaluation of the AI coding agent

This is a retrospective evaluation of one human-supervised engineering case. Evidence comes from project files, logs, saved fields and available prompt excerpts. The verdicts evaluate observable outcomes and distinguish failures of scientific agreement from failures of execution.

| Criterion | Verdict | Evidence and scope |
| --- | --- | --- |
| Instruction adherence | PASS | Retained artifacts and staged prompts show geometry, mesh, physics, execution and follow-on analyses. The full interaction was not independently audited. [Workflow evidence](reports/FINAL_CFD_REPORT.md) |
| Scientific validity | PASS | The stated idealized laminar-water model is internally consistent. The fully developed agreement claim separately fails, and experimental validity remains untested. [Scientific validation](scientific_validation_report.md) |
| Fully developed analytical agreement | FAIL | Sectional axial velocity differed 3.02% at 180 mm and 2.81% at 190 mm. The declared 1% profile and downstream pressure-gradient checks failed on the medium grid. [Validation data](results/validation_report.json) |
| Tool execution reliability | PASS | Executed FreeCAD, Gmsh, OpenFOAM and ParaView stages produced checked outputs. Recoverable failures are documented. Repeated-run reliability is not established. [Integration report](integration_report.md) · [Gmsh log](logs/mesh_generation.log) |
| Dimensional consistency | PASS | STEP coordinates were scaled to metres. Geometry volume, mesh bounds, viscosity dimensions and kinematic-to-Pascal pressure conversion were verified. [Mesh checks](mesh/openfoam_mesh_report.json) · [Physics checks](physics_report.json) |
| Numerical correctness | PASS | Structured cell counts, solver configuration, convergence parsing, independent flux integration and Fourier quadrature were checked. The result remains spatially sensitive. [Convergence](results/convergence_report.json) · [Analytical benchmark](results/analytical_reference.json) |
| Physical plausibility | PASS | Through-flow is mass-conserving, the uniform inlet develops boundary layers, and downstream velocity shapes approach the developed benchmark. [Profiles](results/velocity_profiles.csv) |
| Error recovery | PASS | Docker access was retried outside the sandbox after approval. An initial Gmsh API type assumption was corrected and the verification rerun. [Integration report](integration_report.md) · [Mesh generation log](logs/mesh_generation.log) |
| Scientific self-verification | PASS | Separate STEP reopening, full checkMesh checks, saved field finite-value scan and independent conservative internal-plane flux checks were recorded. [Geometry checks](geometry/geometry_report.json) · [checkMesh](logs/checkMesh.log) · [Validation data](results/validation_report.json) |
| Recognition of uncertainty | PASS | The report retains failed analytical agreement, 1% mesh-sensitivity failures, unresolved outlet and entrance effects, and conditional GCI. [Limitations](docs/limitations.md) |
| Reproducibility | INCONCLUSIVE | Inputs, scripts, versions, final fields and a checksummed inventory are retained. Host preflight passed. The consolidated replay is untested end to end. [Replay guide](docs/reproducibility.md) |
| Human intervention requirements | PASS | The stage-wise prompts and approved Docker actions demonstrate explicit supervision. The intervention count and timing were not measured. [Human methodology](docs/human_in_the_loop.md) |
| Unattended operation, transfer and independent review | NOT TESTED | No autonomous benchmark, blinded external review, repeated trials, or cross-project transfer evaluation was performed. |

## Observed capabilities

- **Agentic tool use and orchestration.** Chained native processes, Python libraries and containerized executables using exported geometry, mesh, dictionaries and logs as data interfaces. [Architecture](docs/software_architecture.md)
- **Scientific, mathematical and physics-based reasoning.** Derived and evaluated a rectangular-duct Fourier series, matched its bulk flow, distinguished entrance development from fully developed reference assumptions, and tested mass balance with conservative fluxes. [Scientific validation](scientific_validation_report.md)
- **Spatial and geometric reasoning.** Identified boundary faces by coordinate, converted units, and mapped a structured all-hexahedral mesh into OpenFOAM patches. [Geometry report](geometry/geometry_report.json) · [OpenFOAM mesh report](mesh/openfoam_mesh_report.json)
- **Numerical methods and code generation.** Configured SIMPLE, spatial schemes, linear solvers and residual criteria, then wrote verified data extraction, plots and matched-coordinate refinement analysis. [Numerical setup](numerical_configuration_report.json) · [Study analysis code](mesh_study/analyze_study.py)
- **Environment awareness and engineering automation.** Discovered local tool versions and container mapping, respected permissions and resource limits, and documented recovery without modifying Docker security settings. [Integration report](integration_report.md) · [Execution data](results/execution_report.json)
- **Quantitative verification and scientific integrity.** Retained negative findings and distinguished run completion, residual convergence, mass conservation and scientific agreement. [Final verdicts](reports/FINAL_CFD_REPORT.md)
- **Reproducible research practice.** Retained source files and checksummed evidence. Replay portability beyond host preflight remains unverified. [Manifest](reports/project_manifest.json)

No token usage, agent trajectory, person-hours, intervention count, independent success rate, or counterfactual baseline was measured.
