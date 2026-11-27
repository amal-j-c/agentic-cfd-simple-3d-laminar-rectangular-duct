# Software setup

| Tool | Observed version and requirement |
| --- | --- |
| Codex | OpenAI coding agent used through a supervised session. No Codex build identifier was recorded as a CFD dependency. |
| FreeCAD | 1.1.4, revision 20260928. Locate `freecadcmd.exe` from the installed application. |
| Gmsh | 4.15.2 CLI and API. Install the compatible Python package in the Python interpreter used for mesh generation. |
| Python | Host CPython 3.15.2 for Gmsh. ParaView supplied Python 3.12.10 with NumPy and Matplotlib for post-processing. |
| ParaView | 6.2.1. Locate `pvpython.exe` and check the OpenFOAM reader and plotting imports. |
| Docker | Docker Desktop 4.100.1, engine and client 29.9.3 in the recorded session. An accessible running Linux container is required. |
| OpenFOAM | Foundation v14, build `14-a4867fc914c1`. The replay expects running container `openfoam14`, `/opt/openfoam14/etc/bashrc` and the read/write case bind at `/work`. Historical image label was `microfluidica/openfoam:14`. No image digest was recorded. |
| PowerShell | Windows PowerShell, used for CLI orchestration and the replay wrapper. An exact historical host build was not separately recorded. |

Install and license these tools separately. The portfolio does not include installers, Docker images, dependency binaries, accounts, or access credentials. The run requires a directory beneath the existing read/write bind source and Docker engine access approved for the invoking account.

[Observed interface tests](../integration_report.md) · [Reproduction instructions](reproducibility.md)
