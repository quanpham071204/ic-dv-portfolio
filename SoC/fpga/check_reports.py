#!/usr/bin/env python3
"""Cross-check Vivado OOC reports; missing evidence never passes.

Run after Vivado has exited, supplying its actual command exit code:
  python3 fpga/check_reports.py reports/m6/fpga-soc --command-exit-code 0
The original reports remain untouched; validation.json records this check.
"""
import argparse
import json
import math
import re
from pathlib import Path


def validate(out: Path, command_exit_code):
    errors = []

    def read(name):
        path = out / name
        if not path.is_file():
            errors.append(f"missing {name}")
            return ""
        return path.read_text(errors="replace")

    text = read("summary.tsv")
    summary = {}
    for line in text.splitlines()[1:]:
        fields = line.split("\t", 1)
        if len(fields) == 2:
            summary[fields[0]] = fields[1]
    if command_exit_code != 0:
        errors.append(f"Vivado exit is {command_exit_code!r}, not verified zero")
    if summary.get("status") != "PASS":
        errors.append(f"summary status is {summary.get('status')!r}")

    def number(key):
        try:
            value = float(summary[key])
            if not math.isfinite(value):
                raise ValueError("not finite")
            return value
        except (KeyError, ValueError):
            errors.append(f"missing/invalid summary {key}")
            return None

    for key in ("setup_wns_ns", "hold_whs_ns"):
        value = number(key)
        if value is not None and value < 0:
            errors.append(f"negative {key}: {value}")
    for key in ("bad_route_net_count", "drc_error_count"):
        value = number(key)
        if value is not None and value != 0:
            errors.append(f"{key}: {value}")

    # Vivado 2025.1 check_timing labels include an explicit issue count:
    # '1. checking no_clock (0)'. Require every selected check to exist.
    coverage_text = read("check-timing.rpt")
    coverage = {}
    required_checks = (
        "no_clock", "constant_clock", "pulse_width_clock",
        "unconstrained_internal_endpoints", "no_input_delay",
        "no_output_delay", "partial_input_delay", "partial_output_delay",
        "multiple_clock", "generated_clocks", "loops", "latch_loops",
    )
    for key in required_checks:
        match = re.search(rf"\bchecking\s+{re.escape(key)}\s*\((\d+)\)",
                          coverage_text, re.I)
        if match is None:
            coverage[key] = None
            errors.append(f"coverage count missing: {key}")
        else:
            coverage[key] = int(match.group(1))
            if coverage[key] != 0:
                errors.append(f"coverage {key}: {coverage[key]}")

    # Match the summary table independently of Tcl's selected path queries.
    timing = read("timing-route.rpt")
    timing_values = None
    lines = timing.splitlines()
    for i, line in enumerate(lines):
        if re.search(r"WNS\(ns\).*TNS\(ns\).*WHS\(ns\)", line):
            for candidate in lines[i+1:i+6]:
                fields = candidate.split()
                if len(fields) >= 8:
                    try:
                        values = [float(item) for item in fields]
                    except ValueError:
                        continue
                    timing_values = {"setup_wns_ns": values[0], "hold_whs_ns": values[4]}
                    break
            break
    if timing_values is None:
        errors.append("timing summary table missing/unrecognized")
    else:
        for key, value in timing_values.items():
            if not math.isfinite(value) or value < 0:
                errors.append(f"report {key}: {value}")
            original = number(key)
            if original is not None and abs(value-original) > 0.002:
                errors.append(f"summary/report disagree for {key}: {original}/{value}")

    route = read("route-status.rpt")
    route_counts = {}
    for label in ("routable nets", "fully routed nets", "nets with routing errors"):
        match = re.search(rf"#\s*of\s+{re.escape(label)}[^:\n]*:\s*(\d+)", route, re.I)
        if not match:
            route_counts[label] = None
            errors.append(f"route count missing: {label}")
        else:
            route_counts[label] = int(match.group(1))
            if label == "nets with routing errors" and route_counts[label]:
                errors.append(f"route {label}: {route_counts[label]}")
    routable = route_counts.get("routable nets")
    fully = route_counts.get("fully routed nets")
    if routable is not None and fully is not None:
        if routable <= 0 or fully != routable:
            errors.append(f"routing incomplete: fully routed {fully}/{routable}")

    utilization = read("utilization-route.rpt")
    resources = {}
    for key, aliases in {
        "lut_total": ("Slice LUTs", "CLB LUTs"),
        "ff_total": ("Slice Registers", "CLB Registers"),
        "bram36_equivalent": ("Block RAM Tile",),
        "dsp_total": ("DSPs",),
    }.items():
        value = None
        for name in aliases:
            match = re.search(rf"^\s*\|\s*{re.escape(name)}\*?\s*\|\s*([\d,.]+)\s*\|", utilization, re.M)
            if match:
                value = float(match.group(1).replace(",", ""))
                break
        resources[key] = value
        if value is None:
            errors.append(f"utilization row missing: {key}")

    # DRC report must exist even though Tcl provides an explicit error count.
    read("drc.rpt")
    read("clocks.rpt")
    return {"status": "PASS" if not errors else "FAIL",
            "command_exit_code": command_exit_code, "summary": summary,
            "coverage_counts": coverage, "timing_report": timing_values,
            "route_counts": route_counts, "resources": resources,
            "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report_dir", type=Path)
    parser.add_argument("--command-exit-code", type=int)
    args = parser.parse_args()
    result = validate(args.report_dir, args.command_exit_code)
    args.report_dir.mkdir(parents=True, exist_ok=True)
    (args.report_dir / "validation.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
