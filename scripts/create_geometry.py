"""Create and verify the channel with FreeCAD's command-line Python runtime.

Set CHANNEL_PROJECT_ROOT to the project directory and run this script through
a FreeCAD macro. CHANNEL_GEOMETRY_MODE selects "create" or "verify-step".
"""

import json
import math
import os
from pathlib import Path

import FreeCAD as App
import Part


ROOT = Path(os.environ["CHANNEL_PROJECT_ROOT"])
GEOMETRY = ROOT / "geometry"
NATIVE = GEOMETRY / "channel.FCStd"
STEP = GEOMETRY / "channel.step"
REPORT = GEOMETRY / "geometry_report.json"
TOLERANCE = 1e-7


def close_to(actual, expected):
    return math.isclose(actual, expected, rel_tol=0, abs_tol=TOLERANCE)


def verify(shape):
    box = shape.BoundBox
    boundary_faces = {"Inlet": [], "Outlet": [], "Walls": []}
    boundary_areas = {"Inlet": [], "Outlet": [], "Walls": []}
    for index, face in enumerate(shape.Faces, start=1):
        bounds = face.BoundBox
        name = "Walls"
        if close_to(bounds.XMin, 0) and close_to(bounds.XMax, 0):
            name = "Inlet"
        elif close_to(bounds.XMin, 200) and close_to(bounds.XMax, 200):
            name = "Outlet"
        boundary_faces[name].append(f"Face{index}")
        boundary_areas[name].append(face.Area)

    checks = {}

    def record(name, actual, expected, passed=None):
        if passed is None:
            passed = actual == expected
        checks[name] = {
            "actual": actual,
            "expected": expected,
            "status": "PASS" if passed else "FAIL",
        }
        print(f"{checks[name]['status']} {name}: {actual!r} (expected {expected!r})")

    record("shape_valid", shape.isValid(), True)
    record("solid_count", len(shape.Solids), 1)
    record("face_count", len(shape.Faces), 6)
    record("vertex_count", len(shape.Vertexes), 8)
    record("edge_count", len(shape.Edges), 12)

    minimum = [box.XMin, box.YMin, box.ZMin]
    record("bounding_box_min_mm", minimum, [0, 0, 0],
           all(close_to(value, 0) for value in minimum))
    dimensions = [box.XLength, box.YLength, box.ZLength]
    expected_dimensions = [200, 20, 10]
    record("bounding_box_dimensions_mm", dimensions, expected_dimensions,
           all(close_to(value, expected)
               for value, expected in zip(dimensions, expected_dimensions)))
    record("volume_mm3", shape.Volume, 40000, close_to(shape.Volume, 40000))

    for name, expected_count in (("Inlet", 1), ("Outlet", 1), ("Walls", 4)):
        record(f"{name.lower()}_face_count", len(boundary_faces[name]), expected_count)
    for name in ("Inlet", "Outlet"):
        area = sum(boundary_areas[name])
        record(f"{name.lower()}_area_mm2", area, 200, close_to(area, 200))

    return {
        "status": "PASS" if all(check["status"] == "PASS"
                                for check in checks.values()) else "FAIL",
        "checks": checks,
        "boundary_faces": boundary_faces,
        "boundary_face_areas_mm2": boundary_areas,
    }


def write_report(report):
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def create():
    document = App.newDocument("RectangularChannel")
    try:
        domain = document.addObject("Part::Feature", "FluidDomain")
        domain.Label = "Rectangular channel fluid domain"
        domain.Shape = Part.makeBox(200, 20, 10, App.Vector(0, 0, 0))
        document.recompute()
        print("Checking native FreeCAD geometry")
        result = verify(domain.Shape)
        report = {
            "freecad_version": ".".join(App.Version()[:3]),
            "absolute_tolerance": TOLERANCE,
            "units": {"length": "mm", "area": "mm2", "volume": "mm3"},
            "boundary_definition": {
                "Inlet": "X = 0 mm",
                "Outlet": "X = 200 mm",
                "Walls": "Remaining four faces",
            },
            "native": {"file": "geometry/channel.FCStd", **result},
        }
        write_report(report)
        if result["status"] != "PASS":
            raise RuntimeError("Native geometry verification failed")

        for name, faces in result["boundary_faces"].items():
            domain.addProperty("App::PropertyStringList", name, "Boundaries",
                               f"{name} face selection")
            setattr(domain, name, faces)
        document.recompute()
        document.saveAs(str(NATIVE))
        Part.export([domain], str(STEP))
        if not STEP.is_file() or not STEP.stat().st_size:
            raise RuntimeError("FreeCAD did not write the STEP export")
    finally:
        App.closeDocument(document.Name)


def verify_step():
    print("Reading STEP from disk in a separate FreeCAD process")
    result = verify(Part.read(str(STEP)))
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    report["step_reopened"] = {"file": "geometry/channel.step", **result}
    report["status"] = result["status"]
    write_report(report)
    if result["status"] != "PASS":
        raise RuntimeError("Reopened STEP verification failed")


if __name__ == "__main__":
    mode = os.environ["CHANNEL_GEOMETRY_MODE"]
    print(f"FreeCAD {'.'.join(App.Version()[:3])}, phase {mode}")
    {"create": create, "verify-step": verify_step}[mode]()
    print(f"GEOMETRY_PHASE_PASS {mode}")
