"""Read the saved OpenFOAM mesh and fields with ParaView and validate against theory."""

import csv
import json
import re
from decimal import Decimal

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from paraview import servermanager
from paraview.simple import CellCenters, OpenFOAMReader
from vtkmodules.util.numpy_support import vtk_to_numpy

from analytical_solution import ROOT, REFERENCE, reference, velocity


RESULTS = ROOT / "results"
STATIONS = np.array([20, 50, 100, 150, 180, 190]) / 1000


def read_fields(lengths, divisions, final_time):
    reader = OpenFOAMReader(FileName=str(ROOT / "result.foam"))
    reader.MeshRegions = ["internalMesh"]
    reader.CellArrays = ["U", "p"]
    assert final_time in reader.TimestepValues
    centers = CellCenters(Input=reader)
    centers.UpdatePipeline(time=final_time)
    data = servermanager.Fetch(centers)
    while data.IsA("vtkMultiBlockDataSet"):
        nonempty = [data.GetBlock(i) for i in range(data.GetNumberOfBlocks())
                    if data.GetBlock(i) is not None]
        assert len(nonempty) == 1
        data = nonempty[0]
    xyz = vtk_to_numpy(data.GetPoints().GetData())
    vectors = vtk_to_numpy(data.GetPointData().GetArray("U"))
    pressure = vtk_to_numpy(data.GetPointData().GetArray("p"))
    assert len(xyz) == np.prod(divisions)
    assert np.isfinite(vectors).all() and np.isfinite(pressure).all()
    spacing = np.asarray(lengths) / divisions
    axes = [(np.arange(n) + 0.5) * step for n, step in zip(divisions, spacing)]
    indices = np.rint(xyz / spacing - 0.5).astype(int)
    for dim, axis in enumerate(axes):
        assert np.allclose(xyz[:, dim], axis[indices[:, dim]], rtol=0, atol=2e-8)
    flat = np.ravel_multi_index(indices.T, divisions)
    order = np.argsort(flat)
    assert np.array_equal(flat[order], np.arange(len(flat)))
    return axes, vectors[order].reshape((*divisions, 3)), pressure[order].reshape(divisions)


def at_x(values, x, station):
    right = np.searchsorted(x, station)
    left = right - 1
    weight = (station - x[left]) / (x[right] - x[left])
    return (1 - weight) * values[left] + weight * values[right]


def center(height_width_data):
    ny, nz = height_width_data.shape[-2:]
    return height_width_data[..., ny//2-1:ny//2+1, nz//2-1:nz//2+1].mean(axis=(-2, -1))


def fit_pressure(x, p, lo, hi, gradient):
    mask = (x >= lo) & (x <= hi)
    slope, intercept = np.polyfit(x[mask], p[mask], 1)
    predicted = slope * x[mask] + intercept
    return {"interval_mm": [lo*1000, hi*1000], "gradient_Pa_m": float(slope),
            "relative_gradient_difference": float((slope-gradient)/gradient),
            "pressure_fit_rms_Pa": float(np.sqrt(np.mean((p[mask]-predicted)**2)))}


def save(fig, name):
    fig.savefig(RESULTS / name, dpi=170)
    plt.close(fig)


def contour(x, y, z, axial, pressure):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained", sharey=True)
    sections = [at_x(axial, x, station) for station in (0.02, 0.18)]
    levels = np.linspace(0, max(section.max() for section in sections), 19)
    for ax, station, section in zip(axes, (20, 180), sections):
        graphic = ax.contourf(y*1000, z*1000, section.T, levels=levels, cmap="viridis")
        ax.set(title=f"X = {station} mm", xlabel="Y (mm)", aspect="equal")
    axes[0].set_ylabel("Z (mm)")
    fig.colorbar(graphic, ax=axes, label="Axial velocity (m/s)")
    fig.suptitle("CFD axial velocity on two cross-sections")
    save(fig, "velocity_contour.png")

    fig, ax = plt.subplots(figsize=(10, 3.3), layout="constrained")
    mid = len(y)//2
    section = (pressure[:, mid-1, :] + pressure[:, mid, :])/2
    graphic = ax.contourf(x*1000, z*1000, section.T, levels=24, cmap="viridis")
    ax.set(title="CFD gauge pressure at mid-width", xlabel="X (mm)", ylabel="Z (mm)")
    fig.colorbar(graphic, ax=ax, label="Gauge pressure (Pa)")
    save(fig, "pressure_contour.png")


def conservative_plane_flows(final_time, cells_x, length):
    """Sum stored face fluxes signed in the +X direction on internal planes."""
    poly = ROOT / "constant" / "polyMesh"

    def foam_rows(path, start_pattern):
        text = path.read_text(encoding="ascii")
        count, content = re.search(
            start_pattern + r"(\d+)\s*\(\s*\n(.*?)^\)", text, re.MULTILINE | re.DOTALL
        ).groups()
        rows = content.splitlines()
        assert len(rows) == int(count)
        return rows

    points = np.array([row.strip("()").split() for row in
                       foam_rows(poly / "points", r"^")], dtype=float)
    flux = np.array(foam_rows(ROOT / str(final_time) / "phi",
                              r"\binternalField\s+nonuniform List<scalar>\s+"), dtype=float)
    faces = np.array([row.split("(", 1)[1].rstrip(")").split() for row in
                      foam_rows(poly / "faces", r"^")[:len(flux)]], dtype=int)
    vertices = points[faces]
    axially_normal = np.ptp(vertices[:, :, 0], axis=1) < 1e-9
    vertices = vertices[axially_normal]
    normal_x = np.cross(vertices[:, 1] - vertices[:, 0],
                        vertices[:, 2] - vertices[:, 0])[:, 0]
    plane = np.rint(vertices[:, 0, 0] * cells_x / length).astype(int)
    assert np.array_equal(np.unique(plane), np.arange(1, cells_x))
    counts = np.bincount(plane)[1:]
    assert np.all(counts == counts[0])
    return np.bincount(plane, weights=flux[axially_normal] * np.sign(normal_x))[1:]


def main():
    ref = reference()
    REFERENCE.write_text(json.dumps(ref, indent=2) + "\n", encoding="utf-8")
    run = json.loads((RESULTS / "execution_report.json").read_text(encoding="utf-8"))
    mesh = json.loads((ROOT / "mesh" / "mesh_report.json").read_text(encoding="utf-8"))
    divisions = tuple(mesh["requested_cells_xyz"])
    length, width, height = ref["dimensions_m"]
    area = ref["cross_section_area_m2"]
    rho = ref["density_kg_m3"]
    gradient = ref["pressure_gradient_Pa_m"]
    (x, y, z), u, p_kinematic = read_fields(ref["dimensions_m"], divisions, run["final_time"])
    axial = u[..., 0]
    p = rho * p_kinematic.astype(float)
    avg_p = p.mean(axis=(1, 2))
    args = width, height, ref["dynamic_viscosity_Pa_s"], -gradient
    theory = velocity(y[:, None], z, *args)
    theory_center_estimate = float(center(theory))
    centerline = center(axial)
    pressure_fits = {name: fit_pressure(x, avg_p, lo, hi, gradient)
                     for name, lo, hi in (("entrance", .02, .05), ("middle", .05, .10),
                                          ("late_interior", .10, .15), ("downstream", .15, .18),
                                          ("near_outlet", .18, .19), ("last_10_mm", .19, .20))}
    diagnostics = []
    fig, plot = plt.subplots(2, 3, figsize=(12, 7), sharex=True, sharey=True,
                            layout="constrained")
    z_curve = np.linspace(0, height, 250)
    half = len(y)//2
    with (RESULTS / "velocity_profiles.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["x_m", "y_m", "z_m", "cfd_Ux_m_s", "cfd_Uy_m_s", "cfd_Uz_m_s",
                         "analytical_Ux_m_s", "cfd_minus_analytical_Ux_m_s"])
        for station, ax in zip(STATIONS, plot.flat):
            section = at_x(u, x, station)
            difference = section[..., 0] - theory
            for j, yy in enumerate(y):
                for k, zz in enumerate(z):
                    writer.writerow([station, yy, zz, *section[j, k], theory[j, k], difference[j, k]])
            center_value = float(center(section[..., 0]))
            diagnostics.append({
                "x_mm": round(float(station)*1000), "centerline_Ux_m_s": center_value,
                "centerline_relative_difference_matched_sampling": center_value/theory_center_estimate - 1,
                "cross_section_relative_L2_axial_difference": float(np.linalg.norm(difference)/np.linalg.norm(theory)),
                "cross_section_max_absolute_axial_difference_m_s": float(np.max(np.abs(difference))),
                "max_transverse_speed_over_bulk": float(np.max(np.linalg.norm(section[..., 1:], axis=2))/ref["bulk_velocity_m_s"]),
                "cell_center_quadrature_flow_m3_s": float(section[..., 0].mean()*area),
                "cross_section_average_pressure_Pa": float(at_x(avg_p, x, station)),
            })
            line_reference = velocity(y[half-1:half+1, None], z_curve, *args).mean(axis=0)
            ax.plot(line_reference, z_curve*1000, color="#263655",
                    label="Fully developed Fourier")
            ax.plot(section[half-1:half+1, :, 0].mean(axis=0), z*1000, "o-", ms=3,
                    color="#bc531d", label="CFD at mid-width")
            ax.grid(alpha=.25)
            ax.set_title(f"X = {station*1000:.0f} mm")
    plot[0, 0].legend(fontsize=8)
    fig.supxlabel("Axial velocity (m/s)")
    fig.supylabel("Z (mm)")
    fig.suptitle("Mid-width profiles | uniform-inlet CFD versus fully developed flow")
    save(fig, "velocity_profiles.png")

    fig, ax = plt.subplots(figsize=(8.5, 4.5), layout="constrained")
    ax.plot(x*1000, centerline, label="CFD, four-cell centreline estimate", color="#147b77")
    ax.scatter([0], [ref["bulk_velocity_m_s"]], label="Prescribed inlet", color="#bc531d")
    ax.axhline(theory_center_estimate, color="#263655", linestyle="--",
               label="Fully developed reference, same sampling")
    ax.set(title="Centreline velocity development", xlabel="X (mm)", ylabel="Axial velocity (m/s)")
    ax.grid(alpha=.25)
    ax.legend()
    save(fig, "centreline_velocity.png")

    fig, ax = plt.subplots(figsize=(8.5, 4.5), layout="constrained")
    ax.plot(x*1000, avg_p, label="CFD cross-sectional mean", color="#147b77")
    ax.plot([0, length*1000], [-gradient*length, 0], "--", color="#263655",
            label="Fully developed gradient, anchored at outlet")
    ax.scatter([length*1000], [0], label="Prescribed outlet gauge pressure", color="#bc531d")
    ax.set(title="Axial pressure distribution", xlabel="X (mm)", ylabel="Mean gauge pressure (Pa)")
    ax.grid(alpha=.25)
    ax.legend()
    save(fig, "pressure_distribution.png")
    contour(x, y, z, axial, p)

    def flux_series(name):
        path = ROOT / "postProcessing" / f"{name}FlowRate" / "0" / "surfaceFieldValue.dat"
        return {int(t): Decimal(q) for t, q in
                (line.split() for line in path.read_text().splitlines() if line.strip()
                 and not line.startswith("#"))}
    flux = [flux_series(patch)[run["final_time"]] for patch in ("inlet", "outlet")]
    imbalance = sum(flux)
    face_plane_flows = conservative_plane_flows(run["final_time"], divisions[0], length)
    d150, d180 = diagnostics[-3:-1]
    relative_center_drift = (d180["centerline_Ux_m_s"]-d150["centerline_Ux_m_s"])/theory_center_estimate
    downstream_profile_change = np.linalg.norm(
        at_x(axial, x, .18)-at_x(axial, x, .15))/np.linalg.norm(theory)
    screening = {"profile_relative_L2": .01, "pressure_gradient_relative_difference": .01,
                 "axial_profile_change_relative_L2_150_to_180_mm": .01}
    developed = (d180["cross_section_relative_L2_axial_difference"] <= screening["profile_relative_L2"]
                 and abs(pressure_fits["downstream"]["relative_gradient_difference"]) <=
                 screening["pressure_gradient_relative_difference"]
                 and downstream_profile_change <= screening["axial_profile_change_relative_L2_150_to_180_mm"])
    result = {
        "solution_time": run["final_time"], "reader": "ParaView OpenFOAMReader and CellCenters",
        "sampled_cells": int(np.prod(divisions)), "finite_extracted_U_and_p": True,
        "station_profiles": diagnostics, "pressure_gradient_fits": pressure_fits,
        "axial_series": {"x_m": x.tolist(), "centreline_axial_velocity_m_s": centerline.tolist(),
                         "mean_pressure_Pa": avg_p.tolist()},
        "reference_centreline_same_sampling_m_s": theory_center_estimate,
        "first_last_cell_plane_mean_pressure_Pa": [float(avg_p[0]), float(avg_p[-1])],
        "first_to_last_cell_plane_pressure_drop_Pa": float(avg_p[0] - avg_p[-1]),
        "downstream_gradient_Darcy_factor_apparent": float(-2 * pressure_fits["downstream"]["gradient_Pa_m"]
                                         * ref["hydraulic_diameter_m"] / (rho * ref["bulk_velocity_m_s"]**2)),
        "centreline_fractional_change_150_to_180_mm": float(relative_center_drift),
        "relative_L2_profile_change_150_to_180_mm": float(downstream_profile_change),
        "relative_L2_profile_change_180_to_190_mm": float(np.linalg.norm(
            at_x(axial, x, .19)-at_x(axial, x, .18))/np.linalg.norm(theory)),
        "fully_developed_screening_thresholds": screening,
        "fully_developed_to_screening_tolerance": bool(developed),
        "mass_conservation": {"inlet_signed_m3_s": float(flux[0]), "outlet_signed_m3_s": float(flux[1]),
                              "net_outward_m3_s": float(imbalance),
                              "relative_imbalance": float(abs(imbalance/flux[0])),
                              "absolute_mass_imbalance_kg_s": float(abs(imbalance)*Decimal(str(rho))),
                              "internal_face_plane_flux_count": len(face_plane_flows),
                              "internal_face_plane_flux_range_m3_s": [float(face_plane_flows.min()), float(face_plane_flows.max())],
                              "maximum_internal_face_plane_flux_relative_difference": float(np.max(np.abs(face_plane_flows/ref["volumetric_flow_m3_s"]-1))),
                              "maximum_midpoint_plane_flow_relative_difference_from_target": float(np.max(np.abs(
                                  axial.mean(axis=(1, 2))*area/ref["volumetric_flow_m3_s"]-1)))},
        "limitations": [
            "The uniform inlet develops boundary layers; upstream discrepancy from a fully developed profile is not a discretization error estimate.",
            "Fixed outlet pressure and zero-gradient outlet velocity can affect the near-outlet region. This single run cannot isolate the outlet contribution.",
            "One mesh only; no grid refinement or uncertainty estimate. Downstream differences combine discretization, sampling, and any residual development or boundary influence.",
            "Axial planes interpolate cell-centred layers linearly. Centreline averages the nearest four cells and uses the same sampling for analytical comparisons.",
            "Pressure is an equal-area cross-sectional cell-centre average converted by p_Pa = rho*p. The analytical pressure line is an outlet-anchored comparison, not a prediction of developing inlet losses.",
            "Sectional velocity integration uses midpoint quadrature. Conservative boundary flow comes from the saved face flux monitors.",
            "The model assumes steady, constant-property, no-slip laminar water flow in an ideal straight rectangular duct; no experimental validation was performed.",
        ],
    }
    (RESULTS / "validation_report.json").write_text(json.dumps(result, indent=2) + "\n",
                                                      encoding="utf-8")
    print("Processed", result["sampled_cells"], "cells at time", run["final_time"])


if __name__ == "__main__":
    main()
