# Engineering software integration report

Test date 2026-11-28  
Working directory `<project>`

All five interfaces passed independent smoke tests. Docker and OpenFOAM were verified on an approved run outside the sandbox.

| Interface | Observed version | Executable or module path | Result |
| --- | --- | --- | --- |
| FreeCAD command line | 1.1.4, revision 20260928 (Git shallow) | `freecadcmd.exe` | **PASS**. A temporary Python macro created and recomputed an in-memory box with dimensions 2 × 3 × 4, verified the shape was valid and its volume was 24, and closed the document. Version and macro calls exited 0. |
| Gmsh command line | 4.15.2 | `gmsh.exe` | **PASS**. Meshed a temporary unit line using `-1 -format msh2`. The resulting MSH 2.2 file contained five nodes, four line elements, and two endpoint elements. Version and meshing calls exited 0. |
| Gmsh Python API | Gmsh 4.15.2, Python 3.15.2 | `python.exe` and `gmsh.py` | **PASS**. Imported and initialized Gmsh, constructed and meshed an in-memory unit line, verified four 1D elements through the API, and finalized Gmsh. Exit 0. |
| ParaView Python | ParaView 6.2.1, Python 3.12.10 | `pvpython.exe` | **PASS**. Ran a Wavelet source through Calculator, fetched the result, and checked 27 points, eight cells, and the expected doubled scalar at the first point. Exit 0. |
| OpenFOAM Foundation in Docker | OpenFOAM 14, build `14-a4867fc914c1`. Docker client and engine 29.9.3. | Host CLI `docker.exe`. Container `openfoam14`. Utility paths are listed below. | **PASS**. The engine responded, the container was running, all four utilities launched in help mode, and the project bind mount passed a read/write round trip. |

FreeCAD reported errors opening its roaming configuration files. ParaView reported that it could not save its user settings. Both interfaces completed the functional assertions.

The smoke-test inputs used an isolated box, a unit line, and synthetic image data. Temporary test files were removed. No CFD model was created.

## Docker and OpenFOAM retest

| Check | Observed result |
| --- | --- |
| Docker engine connectivity | **PASS**. `docker version` returned Docker Desktop 4.100.1 (247138) with a Linux amd64 engine, Docker Engine 29.9.3, and API 1.56 under the `desktop-linux` context. The sandboxed attempt was denied access to the engine pipe. The approved run outside the sandbox connected successfully. |
| Container status | **PASS**. `docker inspect` reported `openfoam14` as `running` from image `microfluidica/openfoam:14`. |
| OpenFOAM runtime | **PASS**. Sourcing `/opt/openfoam14/etc/bashrc` set `WM_PROJECT_VERSION=14`. `foamRun -help` identified OpenFOAM 14, build `14-a4867fc914c1`. |
| Utility availability | **PASS**. After sourcing the OpenFOAM environment, each utility resolved to the executable below and returned exit 0 with `-help`. |
| Directory mapping | **PASS**. Docker reported a read/write bind mount from `<mount-root>` to `/work`. |
| Project read/write access | **PASS**. A temporary file created in `<project>` was read and overwritten by the container in `/work/<case>`. The host verified the updated contents and removed the probe. |

| Utility | Executable inside the container |
| --- | --- |
| `foamRun` | `/opt/openfoam14/platforms/linux64GccDPInt32Opt/bin/foamRun` |
| `blockMesh` | `/opt/openfoam14/platforms/linux64GccDPInt32Opt/bin/blockMesh` |
| `gmshToFoam` | `/opt/openfoam14/platforms/linux64GccDPInt32Opt/bin/gmshToFoam` |
| `checkMesh` | `/opt/openfoam14/platforms/linux64GccDPInt32Opt/bin/checkMesh` |
