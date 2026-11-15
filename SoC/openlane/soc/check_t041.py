#!/usr/bin/env python3
"""Check T041 geometry and constrain its changes to the run 08 floorplan."""

import argparse
from decimal import Decimal as D
from itertools import combinations
import json
from pathlib import Path
import re


def check(config_path, def_path=None):
    baseline = json.loads(config_path.with_name("config.json").read_text(), parse_float=D)
    config = json.loads(config_path.read_text(), parse_float=D)
    macro = "sky130_sram_2kbyte_1rw1r_32x512_8"
    original = baseline["MACROS"][macro]["instances"]
    instances = config["MACROS"][macro]["instances"]
    assert instances.keys() == original.keys() and len(instances) == 16
    comparable = json.loads(config_path.read_text(), parse_float=D)
    comparable["DIE_AREA"] = baseline["DIE_AREA"]
    comparable["MACROS"][macro]["instances"] = original
    assert comparable == baseline, "Changes outside DIE_AREA and macro placement"
    xmin, ymin, xmax, ymax = map(D, config["DIE_AREA"])
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    # Transformed outward normals of the original left and bottom pin edges.
    # All instances stay unrotated in T041; mirrors direct both pin edges
    # towards the die centre, including the left-edge clk0/csb0 pins.
    normals = {"N": ((-1, 0), (0, -1)), "S": ((1, 0), (0, 1)),
               "FN": ((1, 0), (0, -1)), "FS": ((-1, 0), (0, 1))}
    boxes = []
    for name, instance in instances.items():
        x, y = map(D, instance["location"])
        assert x % D("0.46") == 0, (name, "x grid", x)
        assert y % D("2.72") == 0, (name, "y grid", y)
        orientation = instance["orientation"]
        assert orientation in normals, (name, orientation)
        w, h = D("683.1"), D("416.54")
        assert xmin <= x and ymin <= y and x + w <= xmax and y + h <= ymax
        towards = (cx - x - w / 2, cy - y - h / 2)
        for nx, ny in normals[orientation]:
            assert nx * towards[0] + ny * towards[1] > 0, (name, "pin edge faces away")
        boxes.append((name, x, y, x + w, y + h))
    minimum = D("Infinity")
    for a, b in combinations(boxes, 2):
        dx = max(a[1] - b[3], b[1] - a[3], D(0))
        dy = max(a[2] - b[4], b[2] - a[4], D(0))
        assert dx or dy, (a[0], b[0], "overlap")
        # Requiring one axis to have a 40 um gap is conservative at corners.
        assert max(dx, dy) >= 40, (a[0], b[0], "gap < 40 um")
        minimum = min(minimum, max(dx, dy))
    print(f"PASS: 16 macros, on grid, inside {xmax} x {ymax} um die; "
          f"minimum separating-axis gap {minimum} um; both port0 edges face centre; "
          "only floorplan fields changed.")
    if def_path is not None:
        text = def_path.read_text()
        units = D(re.search(r"UNITS DISTANCE MICRONS (\d+)", text)[1])
        placed = {}
        for match in re.finditer(
                rf"- (\S+) {macro}\s+\+ FIXED \( (\d+) (\d+) \) (\w+)", text):
            name, x, y, orientation = match.groups()
            placed[name.replace("\\", "")] = {
                "location": [D(x) / units, D(y) / units], "orientation": orientation}
        assert placed == instances, "DEF macro locations/orientations differ from config"
        print(f"PASS: all 16 fixed macro placements in {def_path.name} match config exactly.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", nargs="?", type=Path,
                        default=Path(__file__).with_name("config-T041.json"))
    parser.add_argument("--def", dest="def_path", type=Path)
    args = parser.parse_args()
    check(args.config, args.def_path)
