#!/usr/bin/env python3
"""Classify only the max-slew/max-cap tables, preserving per-corner counts."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re


ROW = re.compile(r"^(\S+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+\(VIOLATED\)$")


def tables(path):
    result = []
    section = None
    for line in path.read_text().splitlines():
        if line == "max slew":
            section = "slew"
        elif line == "max capacitance":
            section = "cap"
        elif line == "max fanout" or line.startswith("==="):
            section = None
        match = ROW.fullmatch(line.strip()) if section else None
        if match:
            pin, limit, actual, slack = match.groups()
            limit, actual, slack = map(float, (limit, actual, slack))
            assert actual > limit and abs(actual - limit + slack) < 0.000003
            result.append({"check": section, "pin": pin, "limit": limit,
                           "actual": actual, "excess": actual - limit,
                           "ratio": actual / limit, "unit": "ns" if section == "slew" else "pF"})
    assert len(result) == len({(r["check"], r["pin"]) for r in result}), path
    return result


def exceptions(config):
    instances = config["MACROS"]["sky130_sram_2kbyte_1rw1r_32x512_8"]["instances"]
    assert len(instances) == 16
    return sorted(f"{inst}/{pin}[{i}]" for inst in instances
                  for pin, count in (("addr0", 9), ("wmask0", 4)) for i in range(count))


def pin_class(cell, pin):
    if cell == "PORT":
        return "port"
    if cell.startswith("sky130_sram_"):
        return "macro_addr_wmask" if re.search(r"/(addr0|wmask0)\[", pin) else "macro_other"
    return "diode" if "__diode_" in cell else "standard_cell"


def net_group(net):
    terms = net["drivers"] + net["loads"]
    if net["signal_type"] == "CLOCK" or any(
            t["pin"].endswith(("/clk0", "/clk1", "/CLK")) for t in terms):
        return "clock"
    if any(t["cell"].startswith("sky130_sram_") for t in net["drivers"]):
        return "from_macro"
    if any(t["cell"].startswith("sky130_sram_") for t in net["loads"]):
        return "to_macro"
    return "other"


def wire_lengths(path):
    result = {}
    for row in csv.DictReader(path.open()):
        match = re.fullmatch(r"([\d.]+)(nm|um|µm|mm|m)", row["length_um"])
        assert match, row
        value, unit = match.groups()
        result[row["net"].replace("\\", "")] = float(value) * {"nm": .001, "um": 1, "µm": 1, "mm": 1000, "m": 1e6}[unit]
    return result


def classify(evidence, snapshot, wires, out):
    config = json.loads((evidence / "resolved.json").read_text())
    metrics = json.loads((evidence / "metrics.json").read_text())
    expected = {f"{rc}_{pvt}" for rc in ("nom", "min", "max") for pvt in
                ("tt_025C_1v80", "ss_100C_1v60", "ff_n40C_1v95")}
    assert set(config["STA_CORNERS"]) == expected
    assert {p.parent.name for p in (evidence / "sta").glob("*/checks.rpt")} == expected
    exempt = set(exceptions(config))
    assert len(exempt) == 208
    out.mkdir(parents=True, exist_ok=True)
    (out / "exceptions.json").write_text(json.dumps(sorted(exempt), indent=2) + "\n")
    all_rows, corners = [], []
    for corner in config["STA_CORNERS"]:
        rows = tables(evidence / "sta" / corner / "checks.rpt")
        record = {"corner": corner}
        for row in rows:
            info = snapshot["pins"][row["pin"]]
            net = snapshot["nets"][info["net"]]
            row.update(corner=corner, cell=info["cell"], net=info["net"],
                       pin_class=pin_class(info["cell"], row["pin"]),
                       net_group=net_group(net), diode_on_net=net["diode_count"] > 0,
                       exempt=row["check"] == "slew" and row["pin"] in exempt,
                       severity="(1;1.25]" if row["ratio"] <= 1.25 else
                       "(1.25;2]" if row["ratio"] <= 2 else ">2")
        for check in ("slew", "cap"):
            selected = [r for r in rows if r["check"] == check]
            count = metrics[f"design__max_{check}_violation__count__corner:{corner}"]
            assert len(selected) == count, (corner, check, len(selected), count)
            groups = {}
            for field in ("pin_class", "net_group", "severity", "diode_on_net"):
                groups[field] = {str(key): {"pins": len(values),
                                "nets": len({r["net"] for r in values})}
                                for key in sorted({r[field] for r in selected}, key=str)
                                if (values := [r for r in selected if r[field] == key])}
            record[check] = {"raw_pins": len(selected), "unique_pins": len({r["pin"] for r in selected}),
                             "nets": len({r["net"] for r in selected}),
                             "exception_pins": sorted(r["pin"] for r in selected if r["exempt"]),
                             "outside_exception": sum(not r["exempt"] for r in selected),
                             "max_actual": max((r["actual"] for r in selected), default=0),
                             "max_ratio": max((r["ratio"] for r in selected), default=0),
                             "groups": groups}
        corners.append(record)
        all_rows.extend(rows)
    with (out / "violations.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(all_rows[0]))
        writer.writeheader()
        writer.writerows(all_rows)
    aggregate, top = {}, {}
    for check in ("slew", "cap"):
        selected = [r for r in all_rows if r["check"] == check]
        aggregate[check] = {"max_corner_pins": max(c[check]["raw_pins"] for c in corners),
                            "max_corner_outside_exception": max(c[check]["outside_exception"] for c in corners),
                            "union_pins": sorted({r["pin"] for r in selected}),
                            "union_nets": sorted({r["net"] for r in selected})}
        by_net = defaultdict(list)
        for row in selected:
            by_net[row["net"]].append(row)
        ordered_count = sorted(by_net, key=lambda n: (-len({r["pin"] for r in by_net[n]}), n))[:10]
        ordered_ratio = sorted(by_net, key=lambda n: (-max(r["ratio"] for r in by_net[n]), n))[:10]
        nonexempt = {n: [r for r in rows if not r["exempt"]] for n, rows in by_net.items()}
        outside_ratio = sorted((n for n in nonexempt if nonexempt[n]),
                               key=lambda n: (-max(r["ratio"] for r in nonexempt[n]), n))[:10]
        top[check] = {"by_union_pin_count": ordered_count, "by_max_ratio": ordered_ratio,
                      "by_max_ratio_outside_exception": outside_ratio, "nets": {}}
        for name in sorted(set(ordered_count + ordered_ratio + outside_ratio)):
            rows = by_net[name]
            assert name in wires, name
            top[check]["nets"][name] = {**snapshot["nets"][name], "wire_length_um": wires[name],
                                      "wire_length_source": "post-DRT reportwirelength CSV (3-6 significant digits)",
                                      "group": rows[0]["net_group"],
                                      "union_violating_pins": sorted({r["pin"] for r in rows}),
                                      "max_ratio": max(r["ratio"] for r in rows),
                                      "worst": max(rows, key=lambda r: r["ratio"]),
                                      "per_corner_pins": dict(Counter(r["corner"] for r in rows))}
    summary = {"corners": corners, "aggregate": aggregate,
               "STA_MAX_VIOLATOR_COUNT": config["STA_MAX_VIOLATOR_COUNT"],
               "total_diodes_db": sum(v for k, v in snapshot["cell_counts"].items() if "__diode_" in k),
               "db_sha256": snapshot["source_odb_sha256"],
               "overlap_rule": "net_group is mutually exclusive; diode_on_net is an independent flag"}
    assert summary["total_diodes_db"] == metrics["design__instance__count__class:antenna_cell"]
    (out / "classification.json").write_text(json.dumps(summary, indent=2) + "\n")
    (out / "top-nets.json").write_text(json.dumps(top, indent=2) + "\n")
    print(json.dumps({c["corner"]: {k: c[k]["raw_pins"] for k in ("slew", "cap")} for c in corners}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--pins", type=Path, help="Write trace targets, without requiring ODB data")
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--wires", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.pins:
        pins = sorted({r["pin"] for p in (args.evidence / "sta").glob("*/checks.rpt") for r in tables(p)})
        assert pins
        args.pins.write_text(json.dumps(pins, indent=2) + "\n")
        print(f"Trace targets: {len(pins)}")
    else:
        classify(args.evidence, json.loads(args.snapshot.read_text()), wire_lengths(args.wires), args.out)


if __name__ == "__main__":
    main()
