"""Fourier reference for fully developed Newtonian flow in a rectangle."""

import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
TERMS = 256
REFERENCE = ROOT / "results" / "analytical_reference.json"


def velocity(y, z, width, height, viscosity, driving_gradient, terms=TERMS):
    """Return axial velocity for 0 <= y <= width and 0 <= z <= height."""
    y, z = np.broadcast_arrays(y, z)
    result = np.zeros(y.shape)
    offset = np.abs(y - width / 2)
    for n in range(1, 2 * terms, 2):
        k = n * np.pi / height
        # Exponential form avoids overflowing cosh at high Fourier modes.
        ratio = (np.exp(k * (offset - width / 2))
                 + np.exp(-k * (offset + width / 2))) / (1 + np.exp(-k * width))
        result += np.sin(k * z) * (1 - ratio) / n**3
    return (4 * driving_gradient * height**2 / (viscosity * np.pi**3)) * result


def reference():
    model = json.loads((ROOT / "physics_report.json").read_text(encoding="utf-8"))
    length, width, height = model["duct_dimensions_m"]
    mu = model["fluid"]["dynamic_viscosity_Pa_s"]
    rho = model["fluid"]["density_kg_m3"]
    bulk = model["flow_estimates"]["mean_inlet_speed_m_s"]
    area = width * height
    diameter = 2 * width * height / (width + height)
    reynolds = rho * bulk * diameter / mu
    odd = np.arange(1, 2 * TERMS, 2, dtype=float)
    correction = 1 - 192 * height / (np.pi**5 * width) * np.sum(
        np.tanh(odd * np.pi * width / (2 * height)) / odd**5
    )
    conductance = width * height**3 * correction / (12 * mu)
    gradient = area * bulk / conductance
    args = (width, height, mu, gradient)
    maximum = float(velocity(width/2, height/2, *args))
    # Numerically integrate the velocity series to check the independent flow formula.
    points, weights = np.polynomial.legendre.leggauss(96)
    y = width * (1 + points) / 2
    z = height * (1 + points) / 2
    integrated = float(area / 4 * (weights @ velocity(y[:, None], z, *args) @ weights))
    assert np.isclose(integrated, area * bulk, rtol=1e-7, atol=0)
    assert np.allclose(velocity([0, width, width/2, width/2],
                                [height/2, height/2, 0, height], *args), 0, atol=1e-12)
    friction = 2 * gradient * diameter / (rho * bulk**2)
    return {
        "dimensions_m": [length, width, height], "density_kg_m3": rho,
        "dynamic_viscosity_Pa_s": mu, "bulk_velocity_m_s": bulk,
        "cross_section_area_m2": area, "hydraulic_diameter_m": diameter,
        "reynolds_number": reynolds, "maximum_velocity_m_s": maximum,
        "pressure_gradient_Pa_m": -float(gradient), "darcy_friction_factor": float(friction),
        "darcy_f_Re": float(friction * reynolds), "volumetric_flow_m3_s": float(conductance * gradient),
        "velocity_quadrature_flow_m3_s": integrated, "fully_developed_full_length_drop_Pa": float(gradient * length),
        "odd_fourier_terms": TERMS, "center_speed_change_from_half_terms_m_s":
            abs(maximum - float(velocity(width/2, height/2, *args, terms=TERMS//2))),
        "reference_basis": "Fully developed straight duct, matched to prescribed bulk flow. No-slip, steady, isothermal Newtonian laminar flow.",
        "literature": "https://doi.org/10.1016/0735-1933(94)90046-9",
    }


if __name__ == "__main__":
    result = reference()
    REFERENCE.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
