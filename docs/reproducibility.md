# Reproduction guide

## Inspect the saved results

Open [result.foam](../result.foam) in ParaView and select time 156. The case includes the root OpenFOAM mesh and fields, final and analysis-relevant snapshots for all three grids, and recorded inlet/outlet monitor files. Check retained files against the [publication manifest](../reports/project_manifest.json). The portfolio moved the consolidated reports and sanitized text metadata while preserving numerical values. The [provenance map](../reports/publication_provenance.json) links copied assets to original paths and checksums.

## Run a fresh medium case

From the repository root, invoke the wrapper in an approved PowerShell session. Use explicit executable paths if the tools are not on PATH. `-RunRoot` must be an existing location within the container's Windows bind source if the checkout is elsewhere.

```powershell
.\scripts\run_workflow.ps1 -ValidateOnly
.\scripts\run_workflow.ps1 -RunRoot <bind-mounted-Windows-directory> -RunName replay-reference
```

Replace the placeholder with a quoted path. Optional parameters are `-FreeCAD`, `-Python` and `-PvPython`. The portable wrapper discovers the Windows bind source associated with `/work`. It leaves the repository case and retained results intact and writes a new case under the chosen run root. Follow the workstation's script execution policy.

Host preflight was tested with the installed tools. The portable bind discovery, new case creation, FreeCAD macro, solver and post-processing have not been exercised together. The wrapper replays the medium simulation and records wall time. It does not automate the three-grid study or the historical RSS sampling.

For mesh-study reanalysis, the retained `mesh_study/analyze_study.py` reads the saved case fields and writes study summaries when run with `pvpython -B`. Run it in a working copy if retaining the original figures and checksums is important. The fine Gmsh export can be regenerated under its case directory using its retained [generation script](../mesh_study/fine/scripts/generate_mesh.py). The converted fine mesh and snapshots at 200 and 216 are included. The unused fine snapshot at 100 is excluded. Container image bit-for-bit identity is unverified because its digest was not logged.

[Setup](software_setup.md) · [Workflow code](../scripts/run_workflow.ps1)
