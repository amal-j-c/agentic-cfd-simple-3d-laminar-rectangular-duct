# End-to-End Agentic CFD Workflow: Laminar Flow Through a Rectangular Duct

![OpenAI Codex](https://img.shields.io/badge/OpenAI%20Codex-334155?style=flat-square)
![Agentic AI](https://img.shields.io/badge/Agentic%20AI-334155?style=flat-square)
![Human-in-the-loop](https://img.shields.io/badge/Human--in--the--loop-334155?style=flat-square)

![Computational Fluid Dynamics](https://img.shields.io/badge/Computational%20Fluid%20Dynamics-155e75?style=flat-square)
![Scientific Computing](https://img.shields.io/badge/Scientific%20Computing-155e75?style=flat-square)
![Finite Volume Method](https://img.shields.io/badge/Finite%20Volume%20Method-155e75?style=flat-square)

![FreeCAD 1.1.4](https://img.shields.io/badge/FreeCAD-1.1.4-1e40af?style=flat-square)
![Gmsh 4.15.2](https://img.shields.io/badge/Gmsh-4.15.2-1e40af?style=flat-square)
![OpenFOAM v14](https://img.shields.io/badge/OpenFOAM-v14-1e40af?style=flat-square)
![ParaView 6.2.1](https://img.shields.io/badge/ParaView-6.2.1-1e40af?style=flat-square)
![Python](https://img.shields.io/badge/Python-1e40af?style=flat-square)
![Docker](https://img.shields.io/badge/Docker-1e40af?style=flat-square)

This case study documents how **OpenAI Codex**, under human scientific supervision, orchestrated a three-dimensional laminar-flow study from CAD and mesh generation through finite-volume simulation, visualization, analytical comparison, and a three-grid convergence analysis. Python and PowerShell automate the engineering steps. Saved cases, analysis scripts, and execution logs document the workflow and its unresolved findings.

## Research question

Can a coding agent, given stage-wise engineering specifications and specialist oversight, carry a CFD task from interface discovery through numerical and analytical validation? The case is steady, three-dimensional incompressible laminar water flow through a 200 × 20 × 10 mm duct with a uniform 0.02 m/s inlet, no-slip walls, and zero outlet gauge pressure. The inlet-based Reynolds number is 266.67.

The finite-volume model uses SIMPLE pressure–velocity coupling. Residual and mass-balance checks assess iterative convergence and conservation. The fully developed Fourier solution provides an analytical reference for the velocity profile and pressure gradient, and the three-grid study measures sensitivity to spatial discretization.

| Finding | Measured evidence |
| --- | --- |
| Numerical convergence | All three grids reached the shared SIMPLE residual thresholds of 10⁻⁶ for pressure and velocity. The medium case stopped after 156 iterations. |
| Conservation | Medium relative mass imbalance 7.50 × 10⁻¹¹ at monitor precision. Saved internal face fluxes agreed with prescribed flow within 2.37 × 10⁻¹⁰ relative. |
| Fully developed agreement | **FAIL** on the documented 1% screen. At 190 mm the medium axial profile was still 2.81% from the fully developed reference in sectional relative L₂ norm. |
| Mesh sensitivity | The medium-to-fine profile changes were 1.68–1.86%, above the proposed 1% screen. Mesh independence for a broader application remains inconclusive. |
| Replay | Historical stages have execution evidence. The consolidated replay passed host preflight and remains untested end to end. |

[Consolidated scientific report](reports/FINAL_CFD_REPORT.md) · [HTML report for local viewing](reports/FINAL_CFD_REPORT.html) · [AI agent evaluation](AI_AGENT_EVALUATION.md)

## Engineering software architecture

Codex issued PowerShell commands, authored Python scripts and OpenFOAM dictionaries, and interpreted stdout, files and quantitative checks. FreeCAD ran Python macros through its command executable. Gmsh generated meshes through its Python API after an independent CLI smoke test. Docker executed OpenFOAM Foundation v14 utilities in the existing container. ParaView's `pvpython` loaded the saved fields for analysis. These CFD application interfaces used commands, APIs and a bind mount. They required no dedicated CFD MCP servers.

```mermaid
flowchart TD
    H["Human domain expert: staged specifications and approvals"] --> A["Codex: commands, code and evidence checks"]
    A --> I["Discover and verify software interfaces"]
    I --> C["FreeCAD Python macro: solid and verified STEP"]
    C --> G["Gmsh Python API: structured hexahedral mesh"]
    G --> M["Docker / OpenFOAM: gmshToFoam and checkMesh"]
    M --> F["Physical model, boundary fields and numerical dictionaries"]
    F --> S["foamRun: steady incompressible SIMPLE"]
    S --> V["Residuals, continuity and mass balance"]
    S --> P["ParaView Python: profiles, pressure and contours"]
    P --> T["Fourier reference and quantitative comparison"]
    P --> R["Three-grid refinement, Richardson and conditional GCI"]
    V --> E["Scientific reports, logs and manifest"]
    T --> E
    R --> E
    E --> H
```

[Architecture and data interfaces](docs/software_architecture.md) · [Software setup and versions](docs/software_setup.md) · [Full scientific methodology](docs/scientific_methodology.md)

## Geometry and numerical evidence

| Verified domain | Medium mesh detail |
| --- | --- |
| ![Duct geometry schematic from verified extents](docs/images/geometry.png) | ![Actual medium mesh boundary wires over the first 20 mm](docs/images/structured_mesh.png) |

The FreeCAD native and reopened STEP solids matched the target topology and dimensions. The medium mesh has 20,000 hexahedra, maximum aspect ratio 2, non-orthogonality 0°, and maximum skewness 1.09421 × 10⁻¹³.

![CFD velocity contours at 20 and 180 mm](results/velocity_contour.png)

![CFD gauge pressure contour at mid-width](results/pressure_contour.png)

![Medium-grid pressure and velocity residuals](results/residuals.png)

![CFD and fully developed Fourier velocity profiles](results/velocity_profiles.png)

![Centreline velocity development](results/centreline_velocity.png)

![Axial pressure and fully developed reference slope](results/pressure_distribution.png)

The fully developed Fourier benchmark predicts maximum speed 0.0398359 m/s, axial gradient −3.49831 Pa/m and Darcy friction factor 0.233221 at 4.0 × 10⁻⁶ m³/s. The medium result at 190 mm remained 4.76% below the matched centreline benchmark. Pressure approaches the developed gradient faster than the velocity profile does.

## Grid refinement and computational cost

| Grid | Hex cells | Iterations | Relative flow imbalance | Wall time | Sampled peak RSS |
| --- | ---: | ---: | ---: | ---: | ---: |
| Coarse | 2,500 | 100 | 1.15 × 10⁻⁹ | 2 s | 138.1 MiB |
| Medium | 20,000 | 156 | 7.50 × 10⁻¹¹ | 9 s | 160.4 MiB |
| Fine | 160,000 | 216 | 5.75 × 10⁻¹⁰ | 102 s | 332.6 MiB |

The medium solution was reused. Coarse and fine ran sequentially under the same two-CPU, 4 GiB container limits. Peak values are sampled solver-process RSS lower bounds.

![Grid refinement and conditional extrapolation](mesh_study/mesh_convergence.png)

![Solver runtime and sampled resident memory by mesh](mesh_study/computational_performance.png)

The proposed **1% medium-to-fine sensitivity screen** is a case-study criterion. All six profiles exceeded it. Centreline speed at 180 mm changed by 1.97%, the 20–190 mm pressure drop by 2.16%, and the 150–180 mm pressure-gradient magnitude by 1.80%. Their conditional fine-grid GCIs were 2.42%, 1.56% and 0.88%. A conditional GCI does not certify that the medium mesh meets the sensitivity screen.

[Velocity comparison](mesh_study/velocity_comparison.png) · [Pressure comparison](mesh_study/pressure_comparison.png) · [Tabulated data](mesh_study/comparison.csv) · [GCI evidence](mesh_study/gci_report.json)

## Human supervision and agent capabilities

The human domain expert formulated the problem, specified geometry, physics and boundaries, designed the stages, set or reviewed acceptance criteria, and supplied execution approvals and oversight. Codex performed interface checks, generated code and case files, executed engineering tools, extracted and plotted data, calculated benchmarks, and recorded the findings. Original prompt excerpts document the staged scope.

The observed case demonstrates orchestration, scientific and mathematical reasoning, SI conversion, geometry-aware meshing, numerical configuration, and error recovery under supervision. Examples include retrying after Docker sandbox denial and adapting to Gmsh's physical-group API return type. The record does not establish unattended autonomy, generalization to other engineering tasks, independent scientific review, or a measured comparison with human-only work.

[Human contributions](docs/human_in_the_loop.md) · [Evidence-based verdicts](docs/ai_agent_evaluation.md) · [Prompt excerpts](prompts/workflow_prompts.md)

## Limitations and reproduction

Hydrodynamic entrance effects remain evident through 190 mm. Outlet influence and discretization error cannot be isolated from a single duct length and boundary treatment. Three grids support conditional extrapolation for selected observables, with the asymptotic regime unconfirmed. No experimental validation was performed.

Open [result.foam](result.foam) in ParaView and choose saved time **156** to inspect the reference fields. Use the [reproduction guide](docs/reproducibility.md) and [workflow script](scripts/run_workflow.ps1) for a fresh, separate medium-case replay on a compatible Windows/Docker installation. The replay is opt-in and its end-to-end execution remains untested. See the [limitations](docs/limitations.md), [manifest](reports/project_manifest.json), and [publication readiness report](PUBLICATION_READINESS_REPORT.md) for the evidence inventory and approval status.

## Repository navigation

| Path | Contents |
| --- | --- |
| [docs](docs/) | Architecture, setup, methodology, oversight, evaluation and reproduction |
| [geometry](geometry/) · [mesh](mesh/) | CAD, STEP, medium Gmsh mesh and validation |
| [0](0/) · [constant](constant/) · [system](system/) | OpenFOAM case inputs and converted mesh |
| [results](results/) · [logs](logs/) | Measurements, plots and execution records |
| [mesh_study](mesh_study/) | Coarse, medium and fine cases, comparable data and GCI |
| [scripts](scripts/) · [prompts](prompts/) · [reports](reports/) | Code, available source-prompt excerpts and final reports |

## References

- M. Spiga and G. L. Morini, *A symmetric solution for velocity profile in laminar flow through rectangular ducts* (1994). [Paper](https://doi.org/10.1016/0735-1933%2894%2990046-9)
- I. B. Celik et al., *Procedure for estimation and reporting of uncertainty due to discretization in CFD applications* (2008). [Paper](https://doi.org/10.1115/1.2960953)
- OpenFOAM Foundation v14 installed tutorials and source used during configuration verification. [OpenFOAM Foundation](https://openfoam.org/)
