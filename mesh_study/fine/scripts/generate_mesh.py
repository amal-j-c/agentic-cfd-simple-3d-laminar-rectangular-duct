"""Import the FreeCAD STEP and generate and verify an ASCII MSH 2.2 mesh."""

import json
import math
from itertools import product
from pathlib import Path

import gmsh


ROOT = Path(__file__).resolve().parents[1]
STEP = ROOT / "geometry" / "channel.step"
MESH = ROOT / "mesh" / "channel.msh"
REPORT = ROOT / "mesh" / "mesh_report.json"
DIMENSIONS = (0.2, 0.02, 0.01)
CELLS = (200, 40, 20)
SPACING = tuple(length / count for length, count in zip(DIMENSIONS, CELLS))
TOLERANCE = 1e-9
GROUPS = {1: (2, "inlet"), 2: (2, "outlet"), 3: (2, "walls"),
          4: (3, "fluid")}


def check(report, name, actual, expected, passed=None):
    if passed is None:
        passed = actual == expected
    status = "PASS" if passed else "FAIL"
    report["checks"][name] = {
        "status": status, "actual": actual, "expected": expected
    }
    print(f"{status} {name}: {actual} (expected {expected})", flush=True)
    if not passed:
        raise RuntimeError(f"Verification failed: {name}")


def close(actual, expected):
    return math.isclose(actual, expected, rel_tol=0, abs_tol=TOLERANCE)


def configure(report):
    imported = gmsh.model.occ.importShapes(str(STEP))
    solids = [(dim, tag) for dim, tag in imported if dim == 3]
    check(report, "imported_step_solids", len(solids), 1)
    gmsh.model.occ.dilate(solids, 0, 0, 0, 0.001, 0.001, 0.001)
    gmsh.model.occ.synchronize()
    _, volume = solids[0]
    curves = gmsh.model.getEntities(1)
    check(report, "imported_curves", len(curves), 12)
    for _, curve in curves:
        endpoints = gmsh.model.getBoundary([(1, curve)], oriented=False)
        start, end = (gmsh.model.getValue(0, point, []) for _, point in endpoints)
        delta = [abs(a - b) for a, b in zip(start, end)]
        axis = max(range(3), key=delta.__getitem__)
        if any(not close(value, DIMENSIONS[i] if i == axis else 0)
               for i, value in enumerate(delta)):
            raise RuntimeError(f"Unexpected curve {curve} span: {delta}")
        gmsh.model.mesh.setTransfiniteCurve(curve, CELLS[axis] + 1)

    boundary = gmsh.model.getBoundary(solids, oriented=False)
    surfaces = {1: [], 2: [], 3: []}
    for dim, surface in boundary:
        x, _, _ = gmsh.model.occ.getCenterOfMass(dim, surface)
        group = 1 if close(x, 0) else 2 if close(x, DIMENSIONS[0]) else 3
        surfaces[group].append(surface)
        gmsh.model.mesh.setTransfiniteSurface(surface)
        gmsh.model.mesh.setRecombine(dim, surface)
    check(report, "inlet_outlet_wall_surface_counts",
          [len(surfaces[tag]) for tag in (1, 2, 3)], [1, 1, 4])
    gmsh.model.mesh.setTransfiniteVolume(volume)
    for tag, (dim, name) in GROUPS.items():
        gmsh.model.addPhysicalGroup(dim, surfaces[tag] if dim == 2 else [volume],
                                    tag, name)
    report["physical_group_entities"] = {
        name: [int(entity) for entity in gmsh.model.getEntitiesForPhysicalGroup(dim, tag)]
        for tag, (dim, name) in GROUPS.items()
    }


def read_section(lines, section):
    start = lines.index("$" + section)
    return lines[start + 1:lines.index("$End" + section, start + 1)]


def verify_export(report):
    lines = MESH.read_text(encoding="ascii").splitlines()
    check(report, "mesh_format", read_section(lines, "MeshFormat"), ["2.2 0 8"])
    count, *names = read_section(lines, "PhysicalNames")
    expected = {f'{dim} {tag} "{name}"' for tag, (dim, name) in GROUPS.items()}
    check(report, "physical_names", sorted(names), sorted(expected),
          int(count) == len(names) == len(expected) and set(names) == expected)

    count, *rows = read_section(lines, "Nodes")
    nodes = {}
    for row in rows:
        tag, *coordinates = row.split()
        nodes[int(tag)] = tuple(map(float, coordinates))
    expected_nodes = math.prod(n + 1 for n in CELLS)
    check(report, "node_count", len(nodes), expected_nodes,
          len(nodes) == len(rows) == int(count) == expected_nodes)
    minima = [min(axis) for axis in zip(*nodes.values())]
    maxima = [max(axis) for axis in zip(*nodes.values())]
    check(report, "mesh_min_m", minima, [0, 0, 0],
          all(close(x, 0) for x in minima))
    check(report, "mesh_max_m", maxima, list(DIMENSIONS),
          all(close(x, length) for x, length in zip(maxima, DIMENSIONS)))

    grid = {tag: tuple(round(x / step) for x, step in zip(point, SPACING))
            for tag, point in nodes.items()}
    expected_grid = set(product(*(range(n + 1) for n in CELLS)))
    aligned = sum(all(close(x, i * step) for x, i, step in
                      zip(point, grid[tag], SPACING)) for tag, point in nodes.items())
    check(report, "structured_grid_nodes", aligned, expected_nodes,
          aligned == expected_nodes and set(grid.values()) == expected_grid)

    count, *rows = read_section(lines, "Elements")
    groups = {tag: 0 for tag in GROUPS}
    hexes = set()
    quads = set()
    for row in rows:
        _, element_type, tag_count, *data = map(int, row.split())
        physical = data[0]
        points = [grid[node] for node in data[tag_count:]]
        spans = [sorted(set(axis)) for axis in zip(*points)]
        corner = tuple(axis[0] for axis in spans)
        is_unit = all(len(axis) == 1 or (len(axis) == 2 and axis[1] == axis[0] + 1)
                      for axis in spans)
        if not is_unit or set(points) != set(product(*spans)):
            raise RuntimeError(f"Element does not match the structured grid: {row}")
        if element_type == 5 and physical == 4 and len(points) == 8:
            if any(len(axis) != 2 for axis in spans) or corner in hexes:
                raise RuntimeError(f"Degenerate or duplicate hexahedron: {row}")
            hexes.add(corner)
        elif element_type == 3 and physical in (1, 2, 3) and len(points) == 4:
            fixed = [i for i, axis in enumerate(spans) if len(axis) == 1]
            if len(fixed) != 1:
                raise RuntimeError(f"Invalid boundary quadrilateral: {row}")
            axis = fixed[0]
            location = corner[axis]
            expected_group = 1 if axis == 0 and location == 0 else 2 if axis == 0 else 3
            key = (axis, corner)
            if location not in (0, CELLS[axis]) or physical != expected_group or key in quads:
                raise RuntimeError(f"Misassigned or duplicate boundary quadrilateral: {row}")
            quads.add(key)
        else:
            raise RuntimeError(f"Unexpected element type or physical tag: {row}")
        groups[physical] += 1

    nx, ny, nz = CELLS
    expected_groups = {1: ny * nz, 2: ny * nz,
                       3: 2 * nx * (ny + nz), 4: nx * ny * nz}
    check(report, "physical_group_element_counts",
          {GROUPS[tag][1]: n for tag, n in groups.items()},
          {GROUPS[tag][1]: n for tag, n in expected_groups.items()},
          groups == expected_groups and int(count) == len(rows))
    check(report, "structured_hexahedral_cells", len(hexes), math.prod(CELLS))


def verify_volumes(report):
    gmsh.clear()
    gmsh.open(str(MESH))
    points, weights = gmsh.model.mesh.getIntegrationPoints(5, "Gauss2")
    _, determinants, _ = gmsh.model.mesh.getJacobians(5, points)
    sample_count = len(weights)
    volumes = [sum(weights[j] * determinants[i + j] for j in range(sample_count))
               for i in range(0, len(determinants), sample_count)]
    check(report, "integrated_hex_count", len(volumes), math.prod(CELLS))
    minimum = min(volumes)
    check(report, "positive_cell_volumes_m3", minimum, "minimum > 0",
          all(v > 0 for v in volumes) and all(d > 0 for d in determinants))
    check(report, "total_mesh_volume_m3", sum(volumes), math.prod(DIMENSIONS),
          math.isclose(sum(volumes), math.prod(DIMENSIONS), rel_tol=1e-9))
    report["maximum_cell_volume_m3"] = max(volumes)
    report["minimum_jacobian_determinant"] = float(min(determinants))


def main():
    report = {"status": "FAIL", "gmsh_version": gmsh.__version__,
              "source": "geometry/channel.step", "mesh": "mesh/channel.msh",
              "step_scale_to_m": 0.001, "requested_cells_xyz": CELLS,
              "nominal_cell_spacing_m": SPACING, "checks": {}}
    print(f"Gmsh Python API {gmsh.__version__}; input {STEP}", flush=True)
    gmsh.initialize()
    try:
        gmsh.model.add("rectangular_channel")
        configure(report)
        gmsh.model.mesh.generate(3)
        gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)
        gmsh.option.setNumber("Mesh.Binary", 0)
        gmsh.option.setNumber("Mesh.SaveAll", 0)
        gmsh.write(str(MESH))
        verify_export(report)
        verify_volumes(report)
        report["status"] = "PASS"
        print("PASS mesh generation and exported mesh verification", flush=True)
    except Exception as error:
        report["error"] = str(error)
        raise
    finally:
        gmsh.finalize()
        REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

