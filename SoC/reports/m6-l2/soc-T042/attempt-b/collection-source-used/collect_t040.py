#!/usr/bin/env python3
"""Collect T040 signoff evidence; refuse to accept missing or unfinished checks."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET


def one(root, pattern):
    matches = list(root.glob(pattern))
    if len(matches) != 1:
        raise ValueError(f"Expected one {pattern}, found {len(matches)}")
    return matches[0]


def collect(run, out):
    out.mkdir(parents=True, exist_ok=True)
    last = one(run, "*-misc-reportmanufacturability/state_out.json")
    metrics = json.loads(last.read_text())["metrics"]
    config = json.loads((run / "resolved.json").read_text())
    flow_exit = int((out / "exit.txt").read_text())
    # The process status is necessary evidence, but deferred electrical errors
    # are expected and must not replace the separate T040 acceptance criteria.
    assert flow_exit in (0, 2), f"Unexpected flow exit {flow_exit}"
    assert (out / "finished.txt").is_file(), "Supervisor has not finished"

    repair = one(run, "*-soc-repairantennaspostdrt")
    repair_log = repair / "soc-repairantennaspostdrt.log"
    text = repair_log.read_text()
    assert "T040 repair complete:" in text, "Repair did not finish"
    assert (repair / "state_out.json").is_file(), "Repair step did not succeed"
    antenna = re.findall(r"T040 antenna (\S+): (\d+) violating nets", text)
    diodes = re.findall(r"T040 diodes (\S+): (\d+)", text)
    assert len(antenna) >= 2 and len(diodes) == len(antenna)
    assert int(antenna[-1][1]) == metrics["antenna__violating__nets"]
    assert int(antenna[-1][1]) == metrics["route__antenna_violation__count"]
    assert int(diodes[-1][1]) == metrics["design__instance__count__class:antenna_cell"]
    # Tcl utl::metric serializes its payload as a string; the database class
    # count above is numeric and provides the independent total cross-check.
    assert int(diodes[-1][1]) == int(metrics["antenna_diodes_count"])
    routing_counts = re.findall(r"Number of violations = (\d+)", text)
    assert routing_counts and int(routing_counts[-1]) == metrics["route__drc_errors"]

    klayout = one(run, "*-klayout-drc")
    klog = (klayout / "klayout-drc.log").read_text()
    assert "Writing report database:" in klog and "Total elapsed:" in klog
    assert (klayout / "state_out.json").is_file(), "KLayout step did not succeed"
    kjson = klayout / "reports/drc_violations.klayout.json"
    kxml = klayout / "reports/drc_violations.klayout.xml"
    rules = json.loads(kjson.read_text())
    assert len(rules) > 200, "Incomplete KLayout rule report"
    items = len(ET.parse(kxml).getroot().findall("./items/item"))
    assert items == sum(rules.values()) == metrics["klayout__drc_error__count"]
    assert kxml.stat().st_mtime >= (klayout / "state_in.json").stat().st_mtime

    lvs = one(run, "*-netgen-lvs")
    lvs_report = lvs / "reports/lvs.netgen.rpt"
    lvs_unique = "Final result: Circuits match uniquely." in lvs_report.read_text()
    assert (lvs / "state_out.json").is_file(), "LVS step did not succeed"
    assert "LVS Done." in (lvs / "netgen-lvs.log").read_text(), "LVS did not finish"

    sta = one(run, "*-openroad-stapostpnr")
    assert len(config["STA_CORNERS"]) == 9, "Expected all nine corners"
    corners = []
    keys = ("timing__setup__ws", "timing__hold__ws", "timing__setup_vio__count",
            "timing__hold_vio__count", "design__max_slew_violation__count",
            "design__max_cap_violation__count")
    for corner in config["STA_CORNERS"]:
        checks = sta / corner / "checks.rpt"
        assert checks.is_file() and checks.stat().st_size > 0, f"Missing {corner}"
        corners.append({"corner": corner, **{
            key: metrics[f"{key}__corner:{corner}"] for key in keys}})
        target = out / "sta" / corner
        target.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(checks, target / "checks.rpt")

    before = (out / "dmesg-before.txt").read_text()
    after = (out / "dmesg-after.txt").read_text()
    assert after.startswith(before), "Kernel log rotated; OOM check needs manual review"
    new_kernel = after[len(before):]
    oom = bool(re.search(r"out of memory|oom-kill|killed process", new_kernel, re.I))
    assert after.strip(), "Missing kernel evidence"
    (out / "dmesg-during-run.txt").write_text(new_kernel or "No new kernel messages.\n")

    accepted = (
        metrics["antenna__violating__nets"] < 174 / 2
        and metrics["route__drc_errors"] == items == metrics["design__lvs_error__count"] == 0
        and lvs_unique and not oom
        and all(c["timing__setup__ws"] >= 0 and c["timing__hold__ws"] >= 0
                and c["timing__setup_vio__count"] == c["timing__hold_vio__count"] == 0
                for c in corners)
    )
    summary = {
        "T040_acceptance_pass": accepted,
        "antenna_reduction_threshold": "less than half of baseline 174 nets",
        "flow_exit_code": flow_exit,
        "antenna_rounds": [{"measurement": label, "nets": int(count)}
                           for label, count in antenna],
        "diode_rounds": [{"measurement": label, "count": int(count)}
                         for label, count in diodes],
        "antenna_pins": metrics["antenna__violating__pins"],
        "routing_drc": metrics["route__drc_errors"],
        "klayout_rules": len(rules), "klayout_drc": items,
        "lvs_unique_match": lvs_unique, "new_oom_event": oom,
        "max_slew_violations": metrics["design__max_slew_violation__count"],
        "max_cap_violations": metrics["design__max_cap_violation__count"],
        "corners": corners,
    }
    for source, dest in [
        (run / "resolved.json", "resolved.json"),
        (run / "flow.log", "flow.log"),
        (repair_log, "post-drt-repair.log"),
        (klayout / "klayout-drc.log", "klayout-drc.log"),
        (kjson, "klayout-drc.json"), (kxml, "klayout-drc.xml"),
        (lvs / "netgen-lvs.log", "netgen-lvs.log"),
        (lvs_report, "lvs.netgen.rpt"), (sta / "summary.rpt", "sta-summary.rpt"),
        (last.parent / "manufacturability.rpt", "manufacturability.rpt"),
        (one(run, "*-openroad-checkantennas-1/reports/antenna_summary.rpt"),
         "antenna_summary.rpt"),
    ]:
        shutil.copyfile(source, out / dest)
    timestamps = {}
    for source in [repair_log, kxml, kjson, lvs_report, sta / "summary.rpt", last]:
        timestamps[str(source.relative_to(run))] = {
            "bytes": source.stat().st_size,
            "mtime_utc": datetime.fromtimestamp(source.stat().st_mtime, timezone.utc).isoformat(),
        }
    for stage in [repair, klayout, lvs, sta]:
        for source in stage.iterdir():
            if source.name.endswith(".process_stats.json") or source.name == "runtime.txt":
                target = out / "execution" / stage.name
                target.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target / source.name)
        state = stage / "state_out.json"
        assert state.is_file() and state.stat().st_size > 0
        timestamps[str(state.relative_to(run))] = {
            "bytes": state.stat().st_size,
            "mtime_utc": datetime.fromtimestamp(state.stat().st_mtime, timezone.utc).isoformat(),
        }
    (out / "artifact-times.json").write_text(json.dumps(timestamps, indent=2) + "\n")
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return accepted


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    raise SystemExit(0 if collect(args.run, args.out) else 1)
