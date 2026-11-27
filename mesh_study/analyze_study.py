"""Post-process Phase 13 with ParaView and compare geometrically similar grids."""

import csv
import json
import math
import re
import sys
from decimal import Decimal
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

STUDY = Path(__file__).resolve().parent
ROOT = STUDY.parent
sys.path.insert(0, str(ROOT / "scripts"))
import postprocess as pv

NAMES = ("coarse", "medium", "fine")
SIZES = ((50, 10, 5), (100, 20, 10), (200, 40, 20))
COLORS = ("#b54b22", "#137f78", "#2d3e75")
STATIONS = np.array([20, 50, 100, 150, 180, 190]) / 1000
X_SAMPLE = np.linspace(.002, .198, 197)
Z_SAMPLE = np.linspace(.001, .009, 33)
INTERVALS = ((20, 50), (50, 100), (100, 150), (150, 180), (180, 190), (20, 190))
SOURCE = "https://doi.org/10.1115/1.2960953"


def text(path):
    return path.read_text(encoding="utf-16")


def flow(case, patch, iteration):
    path = case / "postProcessing" / f"{patch}FlowRate" / "0" / "surfaceFieldValue.dat"
    rows = dict(line.split() for line in path.read_text().splitlines()
                if line.strip() and not line.startswith("#"))
    return Decimal(rows[str(iteration)])


def capture(pattern, value):
    match = re.search(pattern, value, re.MULTILINE)
    if match is None:
        raise ValueError(f"Missing evidence for {pattern}")
    return match.groups()


def case_data(name, dims, lengths, density, controls):
    case = STUDY / name
    identical = ("geometry/channel.step", "geometry/channel.FCStd", "0/U", "0/p",
                 "constant/physicalProperties", "constant/momentumTransport",
                 "system/controlDict", "system/fvSchemes", "system/fvSolution")
    assert all((case / f).read_bytes() == (ROOT / f).read_bytes() for f in identical)
    mesh_log = text(case / "logs" / "study_checkMesh.log")
    n_cells = math.prod(dims)
    assert "Mesh OK." in mesh_log and "Number of regions: 1 (OK)" in mesh_log
    assert int(capture(r"^\s*hexahedra:\s*(\d+)", mesh_log)[0]) == n_cells
    assert int(capture(r"^\s*cells:\s*(\d+)", mesh_log)[0]) == n_cells
    expected_faces = (dims[1]*dims[2], dims[1]*dims[2], 2*dims[0]*(dims[1]+dims[2]))
    boundary = (case/"constant/polyMesh/boundary").read_text()
    for patch, kind, number in zip(("inlet","outlet","walls"), ("patch","patch","wall"), expected_faces):
        match_kind, faces = capture(rf"\b{patch}\s*\{{\s*type\s+(\w+);[^}}]*nFaces\s+(\d+);", boundary)
        assert match_kind == kind and int(faces) == number
    lower, upper = capture(r"Overall domain bounding box \(([^)]+)\) \(([^)]+)\)", mesh_log)
    assert np.allclose(np.array(upper.split(), dtype=float)-np.array(lower.split(), dtype=float), lengths)
    volume = float(capture(r"Total volume = (\S+)\.\s+Cell volumes OK", mesh_log)[0])
    assert math.isclose(volume, math.prod(lengths), rel_tol=1e-8)

    log = text(case / "logs" / "solver.log")
    stop = re.search(r"SIMPLE solution converged in (\d+) iterations", log)
    parts = re.split(r"(?m)^Time = (\d+)s[ \t]*$", log)
    final_time = int(parts[-2])
    assert list(map(int, parts[1::2])) == list(range(1, final_time+1))
    termination = ("SIMPLE convergence" if stop else "Configured iteration limit"
                   if final_time == controls["limit"] else "Premature termination")
    residuals = {}
    for field in ("p", "Ux", "Uy", "Uz"):
        initial, final = capture(rf"Solving for {field}, Initial residual = (\S+), Final residual = ([^,\s]+)", parts[-1])
        residuals[field] = {"initial":float(initial), "final_linear":float(final)}
    assert all(math.isfinite(v) for pair in residuals.values() for v in pair.values())
    max_u = max(residuals[k]["initial"] for k in ("Ux","Uy","Uz"))
    exit_code = int(capture(r"^RUN_SOLVER_EXIT=(\d+)", log)[0])
    complete = exit_code == 0 and bool(re.search(r"(?m)^End\s*$", log))
    converged = (complete and bool(stop) and int(stop[1]) == final_time and
                 residuals["p"]["initial"] < controls["p"] and max_u < controls["U"])
    continuity = [float(v) for v in capture(
        r"sum local = (\S+), global = (\S+), cumulative = (\S+)", parts[-1])]
    inlet, outlet = (flow(case, patch, final_time) for patch in ("inlet","outlet"))
    assert inlet.is_finite() and outlet.is_finite()
    imbalance = abs((inlet+outlet)/inlet)
    assert math.isclose(float(-inlet), controls["Q"], rel_tol=1e-8)
    cpu, clock = capture(r"ExecutionTime = (\S+) s  ClockTime = (\S+) s", parts[-1])

    # Reuse the verified reader and regular-grid indexing from Phase 12.
    pv.ROOT = case
    (x,y,z), u, p = pv.read_fields(lengths, dims, final_time)
    def sample(x, y, z, u, p):
        axial = u[...,0].astype(float)
        p_avg = density*p.astype(float).mean(axis=(1,2))
        mid_width = axial[:, len(y)//2-1:len(y)//2+1, :].mean(axis=1)
        centre_at_layers = np.array([np.interp(lengths[2]/2, z, line) for line in mid_width])
        centerline = np.interp(X_SAMPLE,x,centre_at_layers)
        pressure = np.interp(X_SAMPLE,x,p_avg)
        quantities = {f"centreline_Ux_{int(round(s*1000))}_mm":float(np.interp(s,X_SAMPLE,centerline))
                      for s in STATIONS}
        for lo,hi in INTERVALS:
            coordinates = np.linspace(lo/1000,hi/1000,hi-lo+1)
            p_sample = np.interp(coordinates,x,p_avg)
            quantities[f"pressure_drop_{lo}_{hi}_mm"] = float(p_sample[0]-p_sample[-1])
            quantities[f"pressure_gradient_{lo}_{hi}_mm"] = float(np.polyfit(coordinates,p_sample,1)[0])
        return axial, centerline, pressure, quantities

    axial, centerline, pressure, quantities = sample(x,y,z,u,p)
    profiles = np.array([np.interp(Z_SAMPLE,z,pv.at_x(axial,x,s)[len(y)//2-1:len(y)//2+1].mean(axis=0))
                         for s in STATIONS])
    previous = max((int(path.name) for path in case.iterdir()
                    if path.is_dir() and path.name.isdecimal() and 0 < int(path.name) < final_time),
                   default=None)
    drift = {}
    if previous is not None:
        (xp,yp,zp), up, pp = pv.read_fields(lengths,dims,previous)
        _, _, _, earlier = sample(xp,yp,zp,up,pp)
        drift = {key:abs(value-earlier[key]) for key,value in quantities.items()}

    return {
        "cells":n_cells, "dims":list(dims), "written_time":final_time, "mesh_ok":True,
        "converged":converged, "execution_complete":complete, "termination":termination,
        "final_residuals":residuals, "continuity_local_global_cumulative":continuity,
        "patch_faces":dict(zip(("inlet","outlet","walls"),expected_faces)),
        "inlet_signed_m3_s":float(inlet), "outlet_signed_m3_s":float(outlet),
        "relative_mass_imbalance":float(imbalance),
        "absolute_mass_imbalance_kg_s":float(abs(inlet+outlet)*Decimal(str(density))),
        "cpu_s":float(cpu), "clock_s":float(clock),
        "wall_s":float(capture(r"^RUN_WALL_SECONDS=(\S+)",log)[0]),
        "peak_sampled_rss_KiB":int(capture(r"^RUN_SAMPLED_PEAK_RSS_KIB=(\d+)",log)[0]),
        "previous_written_time":previous, "previous_snapshot_absolute_change":drift,
        "quantities":quantities, "profiles":profiles, "centerline":centerline, "pressure":pressure,
    }


def relative(coarser, finer):
    return abs(coarser-finer)/abs(finer) if finer else None


def estimate(values, valid):
    c,m,f = values
    coarse_gap, fine_gap = c-m, m-f
    output = {"values_coarse_medium_fine":values, "coarse_medium_relative_difference":relative(c,m),
              "medium_fine_relative_difference":relative(m,f)}
    if not valid:
        reason = "One or more solves did not meet the shared convergence target."
    elif coarse_gap*fine_gap <= 0:
        reason = "Non-monotonic or indistinguishable refinement differences."
    elif abs(fine_gap) >= abs(coarse_gap):
        reason = "Monotonic change does not contract with refinement."
    else:
        p = math.log(abs(coarse_gap/fine_gap),2)
        output["diagnostic_apparent_order"] = p
        # Guard against an ill-conditioned denominator or implausibly large apparent order.
        if not 0.25 <= p <= 3:
            reason = "Apparent order outside the declared 0.25 to 3 screening range."
        else:
            denominator = 2**p-1
            output.update(status="conditional", observed_order=p, richardson_extrapolation=f+(f-m)/denominator,
                          fine_gci_fraction=1.25*abs(fine_gap/f)/denominator,
                          medium_gci_fraction=1.25*abs(coarse_gap/m)/denominator)
            return output
    output.update(status="withheld", reason=reason)
    return output


def main():
    physics = json.loads((ROOT/"physics_report.json").read_text())
    lengths = physics["duct_dimensions_m"]
    density = physics["fluid"]["density_kg_m3"]
    control = (ROOT/"system/controlDict").read_text()
    solution = (ROOT/"system/fvSolution").read_text()
    criteria = capture(r"residualControl\s*\{([^}]+)\}", solution)[0]
    controls = {k:float(v) for k,v in re.findall(r"(\w+)\s+([\d.e+-]+);",criteria)}
    controls["limit"] = int(capture(r"^endTime\s+(\d+);",control)[0])
    controls["Q"] = physics["flow_estimates"]["volumetric_flow_m3_s"]
    cases = [case_data(name,dims,lengths,density,controls) for name,dims in zip(NAMES,SIZES)]
    preserved = ("mesh/channel.msh","156/U","156/p","156/phi",
                 "results/convergence_report.json","results/validation_report.json")
    assert all((STUDY/"medium"/path).read_bytes()==(ROOT/path).read_bytes() for path in preserved)
    valid = all(case["converged"] for case in cases)
    h = [(math.prod(lengths)/case["cells"])**(1/3) for case in cases]
    assert np.allclose([h[0]/h[1], h[1]/h[2]],2)
    assert text(STUDY/"container_limits.log").strip()=="running 2000000000 4294967296"
    metrics = cases[0]["quantities"]
    estimates = {key:estimate([c["quantities"][key] for c in cases],valid) for key in metrics}
    for key, record in estimates.items():
        gap = abs(cases[2]["quantities"][key]-cases[1]["quantities"][key])
        drift = {name:case["previous_snapshot_absolute_change"][key]
                 for name,case in zip(NAMES,cases) if key in case["previous_snapshot_absolute_change"]}
        fractions = {name:value/gap for name,value in drift.items()} if gap else {}
        record["prior_snapshot_change_over_medium_fine_gap"] = fractions
        if record["status"] == "conditional" and max(fractions.values(), default=0) > .25:
            record["status"] = "withheld"
            record["reason"] = "A previous saved snapshot differs by more than 25% of the medium-to-fine gap."
            for field in ("observed_order","richardson_extrapolation","fine_gci_fraction","medium_gci_fraction"):
                del record[field]
    profile_changes = {}
    for i,s in enumerate(STATIONS):
        curves = [case["profiles"][i] for case in cases]
        profile_changes[round(s*1000)] = {
            "coarse_medium_relative_L2":float(np.linalg.norm(curves[0]-curves[1])/np.linalg.norm(curves[1])),
            "medium_fine_relative_L2":float(np.linalg.norm(curves[1]-curves[2])/np.linalg.norm(curves[2])),
        }
    output = {
        "reference":SOURCE,"uniform_linear_refinement_ratio":2,"h_m":dict(zip(NAMES,h)),
        "gci_safety_factor":1.25,"observed_order_screen":[.25,3],
        "interpretation":"Conditional estimates require a dominant power-law error. Three levels cannot independently establish the asymptotic regime; point reconstruction is included and iterative error was not isolated.",
        "execution_limits":{"container_CPUs":2,"container_memory_GiB":4,
                            "new_run_wall_guard_s":600,"new_run_sampled_RSS_guard_GiB":3},
        "mesh_independence":"No acceptance tolerance was specified; judge individual reported quantities.",
        "cases":{name:{k:v for k,v in case.items() if k not in ("profiles","centerline","pressure","quantities")}
                 for name,case in zip(NAMES,cases)},
        "quantities":estimates,"mid_width_profile_differences":profile_changes,
    }
    (STUDY/"gci_report.json").write_text(json.dumps(output,indent=2)+"\n")
    with (STUDY/"comparison.csv").open("w",newline="",encoding="utf-8") as file:
        writer=csv.writer(file)
        writer.writerow(("quantity","unit","x_mm","z_mm",*NAMES,
                         "relative_change_coarse_medium","relative_change_medium_fine"))
        def row(name,unit,x,z,values):
            c,m,f=values
            writer.writerow((name,unit,x,z,c,m,f,relative(c,m),relative(m,f)))
        for key in metrics:
            unit="m/s" if key.startswith("centreline") else "Pa/m" if "gradient" in key else "Pa"
            row(key,unit,"","",[case["quantities"][key] for case in cases])
        for i,s in enumerate(STATIONS):
            for j,z in enumerate(Z_SAMPLE):
                row("mid_width_Ux","m/s",s*1000,z*1000,[case["profiles"][i,j] for case in cases])
            changes=profile_changes[round(s*1000)]
            writer.writerow(("mid_width_profile_L2","dimensionless",s*1000,"","","","",
                             changes["coarse_medium_relative_L2"],changes["medium_fine_relative_L2"]))
        for i,x in enumerate(X_SAMPLE):
            row("centreline_Ux","m/s",x*1000,5,[case["centerline"][i] for case in cases])
            row("cross_section_mean_pressure","Pa",x*1000,"",[case["pressure"][i] for case in cases])
        for key,unit in (("cells","count"),("written_time","iterations"),("wall_s","s"),("cpu_s","s"),
                         ("peak_sampled_rss_KiB","KiB"),("inlet_signed_m3_s","m3/s"),("outlet_signed_m3_s","m3/s"),
                         ("relative_mass_imbalance","dimensionless")):
            row(key,unit,"","",[case[key] for case in cases])
    plots(cases,h,estimates)
    report(cases,output,estimates,profile_changes)
    print(json.dumps({"cases":output["cases"],"gci_status":{k:v["status"] for k,v in estimates.items()}},indent=2))


def plots(cases,h,estimates):
    def finish(fig,name):
        fig.savefig(STUDY/(name+".png"),dpi=155)
        plt.close(fig)
    fig=plt.figure(figsize=(12,9),layout="constrained")
    grid=fig.add_gridspec(3,3,height_ratios=(1,1,1.35))
    for i,station in enumerate(STATIONS):
        ax=fig.add_subplot(grid[i//3,i%3])
        for case,name,color in zip(cases,NAMES,COLORS):
            ax.plot(case["profiles"][i],Z_SAMPLE*1000,label=name,color=color)
        ax.set(title=f"X = {station*1000:.0f} mm",xlabel="Axial velocity (m/s)",ylabel="Z (mm)")
        ax.grid(alpha=.25)
        if i==0: ax.legend()
    ax=fig.add_subplot(grid[2,:])
    for case,name,color in zip(cases,NAMES,COLORS):
        ax.plot(X_SAMPLE*1000,case["centerline"],label=name,color=color)
    ax.set(title="Centreline development",xlabel="X (mm)",ylabel="Axial velocity (m/s)")
    ax.grid(alpha=.25)
    ax.legend()
    fig.suptitle("Velocity on the same physical coordinates")
    finish(fig,"velocity_comparison")

    fig,axes=plt.subplots(2,1,figsize=(9,7),layout="constrained",sharex=True)
    for case,name,color in zip(cases,NAMES,COLORS):
        p=case["pressure"]
        axes[0].plot(X_SAMPLE*1000,p,label=name,color=color)
        axes[1].plot(X_SAMPLE*1000,np.gradient(p,X_SAMPLE),label=name,color=color)
    axes[0].set(title="Cross-sectional mean gauge pressure",ylabel="Pressure (Pa)")
    axes[1].set(title="Local gradient of the common-coordinate pressure curve",xlabel="X (mm)",ylabel="dp/dx (Pa/m)")
    for ax in axes: ax.grid(alpha=.25); ax.legend()
    finish(fig,"pressure_comparison")

    fig,axes=plt.subplots(1,3,figsize=(12,4),layout="constrained")
    for ax,key,title,unit in zip(axes,("centreline_Ux_180_mm","pressure_drop_20_190_mm","pressure_gradient_150_180_mm"),
                                ("Centreline at 180 mm","Pressure drop 20–190 mm","Gradient 150–180 mm"),
                                ("m/s","Pa","Pa/m")):
        record=estimates[key]
        ax.plot(np.array(h)*1000,record["values_coarse_medium_fine"],"o-",color=COLORS[2])
        if record["status"]=="conditional":
            ax.scatter([0],[record["richardson_extrapolation"]],marker="x",c=COLORS[0],label="Conditional extrapolation")
            ax.legend(fontsize=7)
        ax.set(title=title,xlabel="Characteristic spacing (mm)",ylabel=unit)
        ax.grid(alpha=.25)
    finish(fig,"mesh_convergence")

    fig,axes=plt.subplots(1,2,figsize=(9,4),layout="constrained")
    labels=[f"{name}\n{case['cells']:,} cells" for name,case in zip(NAMES,cases)]
    for ax,values,label in ((axes[0],[c["wall_s"] for c in cases],"Wall time (s)"),
                            (axes[1],[c["peak_sampled_rss_KiB"]/1024 for c in cases],"Sampled peak solver RSS (MiB)")):
        bars=ax.bar(labels,values,color=COLORS)
        ax.bar_label(bars,fmt="%.1f",padding=3)
        ax.set_ylabel(label)
        ax.margins(y=.18)
        ax.grid(axis="y",alpha=.25)
    finish(fig,"computational_performance")


def report(cases, output, estimates, profiles):
    items = [
        "# Rectangular duct mesh independence study", "",
        "All cases use byte-identical geometry, initial conditions, material properties, physical models, and numerical controls. The medium solution was copied after checking its prior execution and convergence reports. Coarse and fine were run sequentially with the existing 2-CPU, 4 GiB Docker limits. Each mesh passed full topology and geometry checks.", "",
        "| Mesh | Hex cells | Iterations | Execution | Convergence | Relative mass imbalance | CPU s | Wall s | Sampled peak MiB |",
        "|---|---:|---:|---|---|---:|---:|---:|---:|",
    ]
    for name,c in zip(NAMES,cases):
        items.append(f"| {name} | {c['cells']:,} | {c['written_time']} | {'PASS' if c['execution_complete'] else 'FAIL'} | {'PASS' if c['converged'] else 'FAIL'} | {c['relative_mass_imbalance']:.3g} | {c['cpu_s']:.3f} | {c['wall_s']:.0f} | {c['peak_sampled_rss_KiB']/1024:.1f} |")
    items += ["", "Peak memory is the highest sampled Linux process VmHWM at 0.2 s intervals and is a lower bound. New runs used 600 s wall-time and 3 GiB sampled RSS stop guards. Medium timing and memory come from the original run. All times describe the solver, with whole-second wall-time resolution.", "",
              "## Matched-coordinate differences", "",
              "ParaView read the written pressure and velocity fields at cell centres. Axial and transverse interpolation use the same physical coordinates on all meshes. Profiles use mid-width and Z = 1–9 mm, inside the centre-sample support of the coarsest mesh. The centreline uses interpolation between the central cells. Cross-sectional pressure is an equal-area average converted to Pascals with the water density. Interval gradients are least-squares fits using the same 1 mm sampling and endpoints on each mesh.", "",
              "| X (mm) | Coarse → medium profile L₂ change | Medium → fine profile L₂ change |",
              "|---:|---:|---:|"]
    for x,change in profiles.items():
        items.append(f"| {x} | {100*change['coarse_medium_relative_L2']:.3f}% | {100*change['medium_fine_relative_L2']:.3f}% |")
    items += ["", "Each L₂ difference is normalized by the finer profile. Scalar changes below are normalized by the absolute finer result.", "",
              "| Scalar | Coarse | Medium | Fine | Coarse → medium | Medium → fine | GCI |",
              "|---|---:|---:|---:|---:|---:|---|"]
    for key in ("centreline_Ux_180_mm","pressure_drop_20_190_mm","pressure_gradient_150_180_mm","pressure_gradient_180_190_mm"):
        v=estimates[key]
        c,m,f=v["values_coarse_medium_fine"]
        g=(f"{100*v['fine_gci_fraction']:.3f}% conditional" if v["status"]=="conditional" else "Withheld")
        items.append(f"| {key.replace('_',' ')} | {c:.8g} | {m:.8g} | {f:.8g} | {100*v['coarse_medium_relative_difference']:.3f}% | {100*v['medium_fine_relative_difference']:.3f}% | {g} |")
    conditional=sum(v["status"]=="conditional" for v in estimates.values())
    items += ["", "## Richardson extrapolation and GCI", "",
              f"The linear refinement ratio is 2 in each direction. Of {len(estimates)} scalar sequences, {conditional} passed the screening for a conditional estimate. For a monotone contracting sequence, the observed order is log₂(|coarse − medium|/|medium − fine|). The extrapolated value is fine + (fine − medium)/(2ᵖ − 1). Fine GCI is 1.25 times the relative medium-to-fine difference divided by (2ᵖ − 1). Estimates are withheld for non-monotonic, non-contracting, or extreme-order sequences, or when a solver did not converge. The apparent-order screen of 0.25–3 is an analysis choice. A previous saved snapshot was compared with each final result where available. Estimates are also withheld when that drift exceeds 25% of the medium-to-fine gap. This is a sensitivity screen, not a bound on the remaining iterative error. A three-grid fit cannot independently establish asymptotic behavior. [Celik et al.](https://doi.org/10.1115/1.2960953)", "",
              "## Limitations", "",
              "Mesh sensitivity varies by quantity and location. There is no specified acceptance tolerance for declaring mesh independence. GCI values are conditional discretization estimates for the selected observables, with interpolation and iterative errors unresolved. Refinement comparisons preserve the uniform inlet and pressure outlet, so they do not isolate entrance or outlet model error. Scientific accuracy and fully developed behavior remain separate from residual and mesh convergence.", "",
              "See [comparison.csv](comparison.csv) for all sampled curves and [gci_report.json](gci_report.json) for per-quantity estimates and exclusions."]
    (STUDY/"mesh_independence_report.md").write_text("\n".join(items)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
