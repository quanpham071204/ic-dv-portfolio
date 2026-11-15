#!/usr/bin/env python3
"""Score the original numerical predictions against collected final evidence."""

import argparse
import csv
import json
from pathlib import Path


def compare(variant):
    root = Path(__file__).resolve().parents[2] / "reports/m6-l2/soc-T042"
    out = root / ("attempt-" + variant)
    summary = json.loads((out / "summary.json").read_text())
    collected = json.loads((out / "t040-collector-summary.json").read_text())
    metrics = json.loads((out / "metrics.json").read_text())
    rows = [r for r in csv.DictReader((out / "violations.csv").open()) if r["exempt"] == "False"]
    connectivity = json.loads((out / "connectivity.json").read_text())
    trace = json.loads((out / "target-trace.json").read_text())
    # These are the bounds published before each run, not fitted to results.
    predictions = {
        "a": {"slew": 1000, "cap": 450, "slew_targets": 220, "cap_targets": 400,
              "setup": 6., "hold": .010, "diodes": 2600, "parent_buffers": 6599},
        "b": {"slew": 450, "cap": 250, "slew_targets": 120, "cap_targets": 230,
              "setup": 6., "hold": .010, "diodes": 2000, "parent_buffers": 7337},
        "c": {"slew": 280, "cap": 220, "slew_targets": 55, "cap_targets": 190,
              "setup": 3., "hold": .005, "diodes": 4000, "parent_buffers": 9293},
    }
    pred = predictions[variant]
    result = {}
    for name, actual in (
        ("slew", max(c["slew"]["outside_exception"] for c in summary["corners"])),
        ("cap", max(c["cap"]["outside_exception"] for c in summary["corners"])),
        ("diodes", summary["diodes_total"]),
        ("worst_slew_ns", max(float(r["actual"]) for r in rows if r["check"] == "slew")),
        ("worst_cap_pf", max(float(r["actual"]) for r in rows if r["check"] == "cap")),
    ):
        bound = {"worst_slew_ns": 3.1, "worst_cap_pf": .49}.get(name, pred.get(name))
        result[name] = {"upper_bound": bound, "actual": actual, "prediction_met": actual <= bound}
    for check in ("slew", "cap"):
        values = trace["checks"][check]
        actual = values["targets_with_any_violating_path"]
        bound = pred[check + "_targets"]
        result[check + "_targets"] = {"upper_bound": bound, "actual": actual,
                                      "unmapped": values["unmapped"],
                                      "prediction_met": actual <= bound if values["unmapped"] == 0 else None}
    for check in ("setup", "hold"):
        actual = min(c[f"timing__{check}__ws"] for c in summary["corners"])
        count = sum(c[f"timing__{check}_vio__count"] for c in summary["corners"])
        result[check] = {"lower_bound_ns": pred[check], "actual_ns": actual,
                         "violating_paths_exported_across_corners": count,
                         "prediction_met": actual >= pred[check] and count == 0}
    buffers = sum(v for k, v in connectivity["cell_counts"].items() if "__buf_" in k or "__clkbuf_" in k)
    delta = buffers - pred["parent_buffers"]
    lower, upper = (1000, 4500) if variant == "c" else (200, 1500)
    result["buffer_increase"] = {"bounds": [lower, upper], "actual": delta, "total": buffers,
                                 "prediction_met": lower <= delta <= upper}
    result["signoff"] = {"antenna_nets": summary["antenna_nets"], "antenna_pins": summary["antenna_pins"],
                         "routing_drc": collected["routing_drc"], "klayout_drc": collected["klayout_drc"],
                         "lvs_unique_match": collected["lvs_unique_match"],
                         "lvs_error_count": metrics["design__lvs_error__count"],
                         "prediction_met": summary["antenna_nets"] == summary["antenna_pins"] ==
                         collected["routing_drc"] == collected["klayout_drc"] ==
                         metrics["design__lvs_error__count"] == 0 and collected["lvs_unique_match"]}
    (out / "prediction-comparison.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=list("abc"))
    compare(parser.parse_args().variant)
