# Publication readiness

**Local review prepared. Public release is pending owner review and licensing approval.**

## What is included

The portfolio includes the original validated FreeCAD and STEP files, the medium Gmsh export, the root OpenFOAM case and saved solution, all three converted study meshes, analysis-relevant snapshots, patch flux records, execution logs, result tables, plots, source code and publication documentation. The consolidated report lives in `reports/` with adjusted relative links. Geometry and mesh graphics derive from the verified extents and the actual medium boundary mesh, respectively. The README explains the case for both engineering and agent-evaluation readers.

## Exclusions

| Exclusion | Reason |
| --- | --- |
| Fine Gmsh export, 20.8 MB | Regenerable from the retained STEP and script. The converted fine mesh, raw generation log and mesh report are retained. |
| Fine time 100 snapshot | Intermediate generated output unused by study reanalysis. Time 200 is needed for the snapshot sensitivity screen and time 216 is the final result. Both are retained. |
| Original README and original project manifest | Replaced with the portfolio README and publication inventory. Source-file checksums and exclusions are recorded in the provenance map. |
| Docker image, application binaries, environments, caches, temporary files and unrelated projects | They are outside the publication scope and are not needed for inspecting saved data. Numeric outputs needed for independent reanalysis are retained. |

## Security and privacy

Local scanning covered retained text in ASCII, UTF-8 and UTF-16 and the original inventory. Common private-key and token signatures, credential assignments, known host paths and personal identifiers were checked. Native FreeCAD metadata was inspected inside the archive; creator, last modifier and company fields were empty. No credential match was found by the local signature checks. Host directory details and container hostnames were replaced with placeholders. Numerical field, mesh, STEP and plot bytes were preserved where included. The scan is a point-in-time review and does not replace the owner’s confidentiality and release review.

No installers, Docker layers, external tutorial source trees, unrelated projects, or identifiable raw prompt attachments are bundled. Vendor names, historical software versions and the recorded container image label remain for provenance. Installed tutorials were consulted and cited as references. The retained Gmsh and OpenFOAM case files are project artifacts. The owner must confirm rights and confidentiality before release.

## Licensing

**Proposed MIT for original project code, subject to approval.** The root LICENSE is a placeholder and applies no grant. Confirm rights-holder attribution and whether the reports, prompt excerpts, figures and data are covered by any separate grant. The proposed license would cover only original material explicitly identified for release. [OSI MIT license](https://opensource.org/license/mit)

The external software is installed separately. OpenFOAM Foundation is GPL licensed, Gmsh is GPL with its documented exception, ParaView is BSD 3-Clause, and FreeCAD publishes its own license and notices. The portfolio does not redistribute their binaries or Docker image. Any future bundling or distribution of modified third-party code requires a separate review of the relevant terms. [OpenFOAM license](https://openfoam.org/licence/) · [Gmsh license](https://gmsh.info/) · [ParaView license](https://www.paraview.org/license/) · [FreeCAD source and licensing](https://github.com/FreeCAD/FreeCAD)

## Scientific and reproduction status

Analytical agreement with a fully developed profile failed the stated screen. All six medium-to-fine mid-width profile differences exceed the proposed case-specific 1% threshold. Conditional GCI values and unresolved entrance, outlet and sampling contributions are retained. Experimental validation and a fresh end-to-end replay remain untested. Host preflight passed with the supplied installation paths. No CFD solver was rerun during packaging.

## Compatibility and release blockers

The portfolio uses GitHub-compatible relative Markdown links and Mermaid syntax, with a locally viewable HTML companion. Large OpenFOAM files may be download-only or lack useful rendered previews. File sizing was checked against GitHub's 50 MiB warning and 100 MiB hard limit for normal Git. [GitHub large-file limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)

The payload before the manifest contains **212 files** and is approximately **84.01 MiB**. The largest retained file is `mesh_study/fine/constant/polyMesh/faces` at 13.45 MiB. The exact payload size and per-file hashes are in the manifest. Validated 186 Markdown link targets, HTML links and anchors, and 18 PNG headers. The Mermaid diagram uses GitHub's supported fenced format. Rendering on the remote service has not been tested.

Owner review, license approval and third-party release-scope confirmation remain open. A tested fresh replay and pinned image digest would strengthen the reproducibility claim and are currently unverified. No remote repository or publication was authorized.

[Checklist](PUBLICATION_CHECKLIST.md) · [Publication manifest](reports/project_manifest.json) · [Source provenance](reports/publication_provenance.json)
