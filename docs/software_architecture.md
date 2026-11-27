# Software architecture

| Component | Actual interface | Data and evidence |
| --- | --- | --- |
| OpenAI Codex | Human prompts, shell orchestration and generated code | Stage constraints, inspected evidence and code in the project |
| PowerShell | Windows process execution, Docker CLI, file inspection | Captured logs, controlled replay and permission handling |
| FreeCAD | `freecadcmd` with a Python macro and Part workbench | Native solid and STEP, reopened in a separate process |
| Gmsh | CLI smoke test and `gmsh` Python API production runs | STEP import, SI scaling, transfinite mesh and ASCII MSH 2.2 |
| Docker | `docker inspect` and `docker exec` on an existing container | Bind-mounted case and isolated v14 environment |
| OpenFOAM | `gmshToFoam`, `checkMesh`, `foamDictionary`, `foamRun` | polyMesh, SIMPLE solution fields, solver logs and flux monitors |
| ParaView | `pvpython`, OpenFOAMReader and CellCenters | Finite cell-centre arrays and quantitative profile and pressure comparisons |
| Python | Native CPython with Gmsh, and ParaView's bundled Python with NumPy/Matplotlib | JSON and CSV checks, Fourier benchmark, plots and uncertainty calculations |

The application handoffs were the operating system CLI, Python APIs and file formats. No dedicated CFD MCP servers were involved. The Windows workstation path and container working directory from the original run are represented by placeholders in the publication evidence.

[Interface verification](../integration_report.md) · [Replay entry point](../scripts/run_workflow.ps1)
