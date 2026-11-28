#!/usr/bin/env python3
"""Collect completed T041 reports, checking signoff evidence before metrics."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET


def one(root, pattern):
    paths = list(root.glob(pattern))
    if len(paths) != 1:
        raise ValueError(f"Expected one {pattern}, found {len(paths)}")
    return paths[0]


def collect(run, out):
    assert (out / "finished.txt").is_file(), "Supervisor has not finished"
    code = int((out / "exit.txt").read_text())
    assert code in (0, 2), f"Unexpected flow exit {code}"
    last = one(run, "*-misc-reportmanufacturability/state_out.json")
    metrics = json.loads(last.read_text())["metrics"]
    config = json.loads((run / "resolved.json").read_text())
    assert metrics["design__instance__count__macros"] == 16
    stages = {
        name: one(run, pattern) for name, pattern in {
            "pdn": "*-openroad-generatepdn",
            "route": "*-openroad-detailedrouting",
            "antenna": "*-openroad-checkantennas-1",
            "sta": "*-openroad-stapostpnr",
            "klayout": "*-klayout-drc",
            "lvs": "*-netgen-lvs",
        }.items()
    }
    for stage in stages.values():
        assert (stage / "state_out.json").is_file(), f"Unfinished step {stage.name}"

    klog = stages["klayout"] / "klayout-drc.log"
    assert "Writing report database:" in klog.read_text() and "Total elapsed:" in klog.read_text()
    kxml = stages["klayout"] / "reports/drc_violations.klayout.xml"
    kjson = stages["klayout"] / "reports/drc_violations.klayout.json"
    rules = json.loads(kjson.read_text())
    assert len(rules) > 200, "Incomplete KLayout rule report"
    items = len(ET.parse(kxml).getroot().findall("./items/item"))
    assert items == sum(rules.values()) == metrics["klayout__drc_error__count"]
    assert kxml.stat().st_mtime >= (stages["klayout"] / "state_in.json").stat().st_mtime
    lvs_log = stages["lvs"] / "netgen-lvs.log"
    lvs_report = stages["lvs"] / "reports/lvs.netgen.rpt"
    assert "LVS Done." in lvs_log.read_text(), "LVS did not finish"
    unique = "Final result: Circuits match uniquely." in lvs_report.read_text()
    drt_log = stages["route"] / "openroad-detailedrouting.log"
    counts = re.findall(r"Number of violations = (\d+)", drt_log.read_text())
    assert counts and int(counts[-1]) == metrics["route__drc_errors"]
    assert metrics["antenna__violating__nets"] == metrics["route__antenna_violation__count"]
    assert int(metrics["antenna_diodes_count"]) == metrics["design__instance__count__class:antenna_cell"]

    before = (out / "dmesg-before.txt").read_text()
    after = (out / "dmesg-after.txt").read_text()
    assert before.strip() and after.startswith(before), "Missing or rotated kernel log"
    kernel = after[len(before):]
    oom = bool(re.search(r"out of memory|oom-kill|killed process", kernel, re.I))
    (out / "dmesg-during-run.txt").write_text(kernel or "No new kernel messages.\n")
    assert len(config["STA_CORNERS"]) == 9
    corners = []
    keys = ("timing__setup__ws", "timing__hold__ws", "timing__setup_vio__count",
            "timing__hold_vio__count", "design__max_slew_violation__count",
            "design__max_cap_violation__count")
    for corner in config["STA_CORNERS"]:
        checks = stages["sta"] / corner / "checks.rpt"
        assert checks.is_file() and checks.stat().st_size > 0, f"Missing {corner}"
        corners.append({"corner": corner, **{
            key: metrics[f"{key}__corner:{corner}"] for key in keys}})
        target = out / "sta" / corner
        target.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(checks, target / "checks.rpt")

    clean = (code == 0 and not oom and unique
             and all(metrics[k] == 0 for k in (
                 "antenna__violating__nets", "route__drc_errors",
                 "klayout__drc_error__count", "design__lvs_error__count",
                 "design__max_slew_violation__count", "design__max_cap_violation__count"))
             and all(c["timing__setup__ws"] >= 0 and c["timing__hold__ws"] >= 0
                     and c["timing__setup_vio__count"] == c["timing__hold_vio__count"] == 0
                     for c in corners))
    summary = {"flow_exit_code": code, "physical_clean": clean,
               "klayout_rule_count": len(rules), "klayout_items": items,
               "lvs_unique_match": unique, "new_oom_event": oom,
               "corners": corners}
    reports_root = Path(__file__).resolve().parents[2] / "reports/m6-l2"
    baseline = json.loads((reports_root / "soc-08/metrics.json").read_text())
    comparison_keys = (
        "antenna__violating__nets", "antenna__violating__pins", "antenna_diodes_count",
        "design__max_slew_violation__count", "design__max_cap_violation__count",
        "route__wirelength", "route__wirelength__max", "timing__hold__ws",
        "timing__setup__ws", "route__drc_errors", "klayout__drc_error__count",
        "design__lvs_error__count")
    summary["comparison"] = {key: {"08": baseline[key], "T041": metrics[key]}
                             for key in comparison_keys}
    copies = [(run / "resolved.json", "resolved.json"), (run / "flow.log", "flow.log"),
              (klog, "klayout-drc.log"), (kxml, "klayout-drc.xml"), (kjson, "klayout-drc.json"),
              (lvs_log, "netgen-lvs.log"), (lvs_report, "lvs.netgen.rpt"),
              (drt_log, "detailed-routing.log"),
              (one(run, "*-openroad-repairantennas/1-diodeinsertion/diodeinsertion.log"), "grt-antenna-repair.log"),
              (one(run, "*-openroad-repairantennas/state_out.json"), "post-grt-antenna-state.json"),
              (stages["pdn"] / "openroad-generatepdn.log", "generate-pdn.log"),
              (stages["antenna"] / "reports/antenna_summary.rpt", "antenna_summary.rpt"),
              (stages["sta"] / "summary.rpt", "sta-summary.rpt"),
              (last.parent / "manufacturability.rpt", "manufacturability.rpt")]
    for source, name in copies:
        shutil.copyfile(source, out / name)
    timestamps = {}
    evidence = [source for source, _ in copies] + [last]
    for stage in stages.values():
        evidence.append(stage / "state_out.json")
        for source in stage.iterdir():
            if source.name.endswith(".process_stats.json") or source.name == "runtime.txt":
                target = out / "execution" / stage.name
                target.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target / source.name)
    for source in evidence:
        timestamps[str(source.relative_to(run))] = {
            "bytes": source.stat().st_size,
            "mtime_utc": datetime.fromtimestamp(source.stat().st_mtime, timezone.utc).isoformat()}
    for name, data in [("summary.json", summary), ("metrics.json", metrics),
                       ("artifact-times.json", timestamps)]:
        (out / name).write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    collect(args.run, args.out)
