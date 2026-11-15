#!/usr/bin/env python3
"""Collect completed T040-based runs and assess each T042 criterion explicitly."""

import argparse
from collections import deque
from collections import Counter
import contextlib
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import shutil

from analyze_t042 import exceptions, tables
from collect_t040 import collect, one


def log_excerpt(source, target):
    """Keep bounded diagnostic/completion evidence; raw logs stay in runs/."""
    markers = re.compile(r"error|warning|complete|finished|writing|reading .*?(?:library|constraints|parasitics)|"
                         r"inserted|removed|violat|slack|latency|T040|RSZ-0058", re.I)
    first, selected, tail = [], [], deque(maxlen=40)
    checksum = hashlib.sha256()
    with source.open("rb") as stream:
        for number, raw in enumerate(stream, 1):
            checksum.update(raw)
            line = raw.decode(errors="replace").rstrip("\n")
            if number <= 20:
                first.append((number, line))
            elif len(selected) < 160 and markers.search(line):
                selected.append((number, line))
            tail.append((number, line))
    lines = dict(first + selected + list(tail))
    target.write_text(f"Selected excerpt; source: {source}\n"
                      f"Source bytes: {source.stat().st_size}; SHA-256: {checksum.hexdigest()}\n"
                      "Omitted lines are not evidence of absent warnings/errors.\n\n" +
                      "\n".join(f"{n}: {line}" for n, line in sorted(lines.items())) + "\n")
    return {"bytes": source.stat().st_size, "sha256": checksum.hexdigest(),
            "excerpt": str(target), "retained_lines": len(lines)}


def deferred_errors(console, code):
    if code != 2:
        return [], ""
    assert "One or more deferred errors were encountered:" in console
    text = console.rsplit("One or more deferred errors were encountered:", 1)[1]
    assert "OpenLane will now quit." in text
    unknown = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line == "corners:" or "OpenLane will now quit." in line:
            continue
        if line in ("Max Slew violations found in the following", "Max Cap violations found in the following"):
            continue
        if re.fullmatch(r"\* (nom|min|max)_(tt_025C_1v80|ss_100C_1v60|ff_n40C_1v95)", line):
            continue
        unknown.append(line)
    return unknown, text


def first_and_selected_paths(source, target):
    text = source.read_text()
    header, *paths = re.split(r"(?=^Startpoint:)", text, flags=re.M)
    selected = {}
    for label, predicate in (
        ("worst", lambda p: True),
        ("resetn", lambda p: p.startswith("Startpoint: resetn ")),
        ("input", lambda p: "(input port" in p.split("Endpoint:")[0]),
        ("to_macro", lambda p: bool(re.search(r"Endpoint: g_.*u_macro", p))),
    ):
        candidates = []
        for path in paths:
            slack = re.search(r"([-\d.]+)\s+slack\s+\((?:MET|VIOLATED)\)", path)
            if slack and predicate(path):
                candidates.append((float(slack[1]), path))
        if candidates:
            selected[label] = min(candidates, key=lambda pair: pair[0])
    assert "worst" in selected, f"Missing timing paths: {source}"
    target.write_text(header + "\n".join(f"# Selected path: {label}\n{path}" for label, (_, path) in selected.items()))
    return {label: {"report_slack_ns": slack,
                    "startpoint": re.search(r"^Startpoint: (.*)", path, re.M)[1],
                    "endpoint": re.search(r"^Endpoint: (.*)", path, re.M)[1]}
            for label, (slack, path) in selected.items()}


def assess(run, out):
    for stage in ("before", "after"):
        assert (out / f"dmesg-{stage}-exit.txt").read_text().strip() == "0", "Kernel evidence unavailable"
    transcript = io.StringIO()
    with contextlib.redirect_stdout(transcript):
        collect(run, out)  # Reuse evidence checks; its acceptance is not T042 acceptance.
    old_summary = json.loads((out / "summary.json").read_text())
    (out / "t040-collector-summary.json").write_text(json.dumps(old_summary, indent=2) + "\n")
    config = json.loads((out / "resolved.json").read_text())
    metrics = json.loads((out / "metrics.json").read_text())
    expected = {f"{rc}_{pvt}" for rc in ("nom", "min", "max") for pvt in
                ("tt_025C_1v80", "ss_100C_1v60", "ff_n40C_1v95")}
    assert len(config["STA_CORNERS"]) == 9 and set(config["STA_CORNERS"]) == expected
    queries = json.loads((out / "input-queries/summary.json").read_text())
    assert queries["run"] == str(run) and set(queries["corners"]) == expected
    for name, checksum in queries["source_sha256"].items():
        assert hashlib.sha256((out / "input-queries/source-used" / name).read_bytes()).hexdigest() == checksum
    exempt = set(exceptions(config))
    (out / "exceptions.json").write_text(json.dumps(sorted(exempt), indent=2) + "\n")
    sta = one(run, "*-openroad-stapostpnr")
    sta_metrics = json.loads((sta / "state_out.json").read_text())["metrics"]
    repair = one(run, "*-soc-repairantennaspostdrt")
    rcx = one(run, "*-openroad-rcx")
    assert (sta / "state_in.json").stat().st_mtime >= (repair / "state_out.json").stat().st_mtime
    assert (sta / "state_in.json").stat().st_mtime >= (rcx / "state_out.json").stat().st_mtime
    started = datetime.fromisoformat((out / "started.txt").read_text().strip()).timestamp()
    finished = datetime.fromisoformat((out / "finished.txt").read_text().strip()).timestamp()
    corners = []
    raw_hashes = {}
    for corner in config["STA_CORNERS"]:
        rows = tables(out / "sta" / corner / "checks.rpt")
        item = {"corner": corner}
        for check in ("slew", "cap"):
            selected = [r for r in rows if r["check"] == check]
            raw = metrics[f"design__max_{check}_violation__count__corner:{corner}"]
            assert len(selected) == raw
            names = sorted(r["pin"] for r in selected if check == "slew" and r["pin"] in exempt)
            item[check] = {"raw": raw, "exception_pins": names,
                           "outside_exception": raw - len(names),
                           "max_actual": max((r["actual"] for r in selected), default=0)}
        for key in ("timing__hold__ws", "timing__setup__ws", "timing__hold_vio__count", "timing__setup_vio__count"):
            k = f"{key}__corner:{corner}"
            assert metrics[k] == sta_metrics[k], f"Stale STA metric: {k}"
            item[key] = metrics[k]
        assert (out / "input-queries" / (corner + "-exit.txt")).read_text().strip() == "0"
        qtext = (out / "input-queries" / (corner + ".rpt")).read_text()
        assert "T042 FULL READ-ONLY QUERY COMPLETE" in qtext and not re.search(r"^Error", qtext, re.M)
        item["explicit_hold_queries"] = queries["corners"][corner]
        for label in ("resetn", "input", "macro"):
            assert item["explicit_hold_queries"][label]["slack_ns"] >= item["timing__hold__ws"] - 0.000002
        source = sta / corner
        target = out / "sta" / corner
        for name in ("checks.rpt", "clock.rpt", "min.rpt", "max.rpt", "violator_list.rpt", "sta.log"):
            path = source / name
            assert path.is_file() and path.stat().st_size > 0
            assert started <= path.stat().st_mtime <= finished
            assert path.stat().st_mtime >= (sta / "state_in.json").stat().st_mtime
            raw_hashes[str(path.relative_to(run))] = hashlib.sha256(path.read_bytes()).hexdigest()
            if name in ("min.rpt", "max.rpt"):
                selected_paths = first_and_selected_paths(path, target / name)
                kind = "hold" if name == "min.rpt" else "setup"
                assert abs(selected_paths["worst"]["report_slack_ns"] - item[f"timing__{kind}__ws"]) < 0.000002
                item[kind + "_selected_paths"] = selected_paths
            elif name == "sta.log":
                log_excerpt(path, target / "sta-excerpt.txt")
            elif name != "checks.rpt":
                shutil.copyfile(path, target / name)
        assert "Writing timing models for the " + corner + " corner" in (source / "sta.log").read_text()
        violators = (source / "violator_list.rpt").read_text()
        for check in ("hold", "setup"):
            exported = len(re.findall(r"^\[" + check + r" ", violators, re.M))
            assert exported == item[f"timing__{check}_vio__count"]
            item[f"{check}_exported_violating_paths"] = exported
        corners.append(item)
    for pattern in ("*-openroad-cts", "*-openroad-resizertimingpostcts", "*-openroad-repairdesignpostgrt", "*-openroad-repairantennas", "*-openroad-resizertimingpostgrt",
                    "*-openroad-stamidpnr-3", "*-openroad-detailedrouting", "*-soc-repairantennaspostdrt",
                    "*-openroad-stapostpnr"):
        stage = one(run, pattern)
        target = out / "stages" / stage.name
        target.mkdir(parents=True, exist_ok=True)
        for path in stage.iterdir():
            if path.name in ("state_in.json", "state_out.json", "config.json", "COMMANDS", "runtime.txt") or path.suffix == ".log" or path.name.endswith(".process_stats.json"):
                if path.suffix == ".log":
                    log_excerpt(path, target / (path.stem + "-excerpt.txt"))
                else:
                    shutil.copyfile(path, target / path.name)
        if pattern == "*-openroad-repairantennas":
            for path in stage.glob("*/*.log"):
                dest = target / path.relative_to(stage)
                dest.parent.mkdir(exist_ok=True)
                log_excerpt(path, dest.with_name(path.stem + "-excerpt.txt"))
    # The final GDS identity is recorded even when the optional Magic check is not run.
    final_state = json.loads(one(run, "*-misc-reportmanufacturability/state_out.json").read_text())
    for key in ("gds", "klayout_gds", "mag_gds"):
        name = final_state.get(key)
        if name:
            path = run.parents[3] / name.removeprefix("/work/")
            raw_hashes[key + ":" + name] = hashlib.sha256(path.read_bytes()).hexdigest()
    criteria = {
        "a": {"status": "CHUA_KIEM_DU", "klayout_errors": old_summary["klayout_drc"],
              "magic_outside_macros": None, "reason": "Magic on this final GDS has not been run"},
        "b": {"status": "DAT" if old_summary["lvs_unique_match"] and metrics["design__lvs_error__count"] == 0 else "KHONG_DAT"},
        "c": {"status": "DAT" if all(c["timing__hold__ws"] >= 0 and c["timing__setup__ws"] >= 0
                                      and c["timing__hold_vio__count"] == c["timing__setup_vio__count"] == 0 for c in corners) else "KHONG_DAT"},
        "d": {"status": "DAT" if metrics["antenna__violating__nets"] == metrics["antenna__violating__pins"] == old_summary["routing_drc"] == 0 else "KHONG_DAT"},
        "e": {"status": "DAT" if all(c[k]["outside_exception"] == 0 for c in corners for k in ("slew", "cap")) else "KHONG_DAT"},
    }
    baseline = json.loads((Path(__file__).resolve().parents[2] / "reports/m6-l2/soc-T040/metrics.json").read_text())
    baseline_hold = min(baseline[f"timing__hold__ws__corner:{c['corner']}"] for c in corners)
    unknown_errors, error_text = deferred_errors((out / "console.log").read_text(), old_summary["flow_exit_code"])
    (out / "deferred-errors.txt").write_text(error_text)
    summary = {"T042_pass": all(c["status"] == "DAT" for c in criteria.values()) and not unknown_errors,
               "criteria": criteria, "flow_exit_code": old_summary["flow_exit_code"],
               "unknown_deferred_error_lines": unknown_errors,
               "explicit_input_macro_hold_queries_verified": True,
               "corners": corners, "STA_MAX_VIOLATOR_COUNT": config["STA_MAX_VIOLATOR_COUNT"],
               "default_query_limit": 999999999, "path_count_semantics": "unique_paths_to_endpoint with slack < 0, not all possible paths",
               "antenna_nets": metrics["antenna__violating__nets"], "antenna_pins": metrics["antenna__violating__pins"],
               "diodes_total": metrics["design__instance__count__class:antenna_cell"],
               "hold_vs_T040_ns": min(c["timing__hold__ws"] for c in corners) - baseline_hold,
               "new_oom_event": old_summary["new_oom_event"]}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (out / "raw-report-sha256.json").write_text(json.dumps(raw_hashes, indent=2) + "\n")
    # T040's unchanged collector also copies selected signoff logs. Bound those
    # if later repairs make them large; supervisor console remains exit evidence.
    signoff_log_policy = {}
    for name, source in (("flow.log", run / "flow.log"),
                         ("post-drt-repair.log", repair / "soc-repairantennaspostdrt.log"),
                         ("klayout-drc.log", one(run, "*-klayout-drc") / "klayout-drc.log"),
                         ("netgen-lvs.log", one(run, "*-netgen-lvs") / "netgen-lvs.log")):
        path = out / name
        if path.stat().st_size > 1_000_000:
            signoff_log_policy[name] = log_excerpt(source, path.with_name(path.stem + "-excerpt.txt"))
            path.unlink()
    (out / "large-signoff-log-excerpts.json").write_text(json.dumps(signoff_log_policy, indent=2) + "\n")
    source_used = out / "collection-source-used"
    source_used.mkdir(exist_ok=True)
    for name in ("collect_t042.py", "collect_t040.py", "analyze_t042.py"):
        shutil.copyfile(Path(__file__).with_name(name), source_used / name)
    (out / "collection-provenance.json").write_text(json.dumps({
        "collected_utc": datetime.now(timezone.utc).isoformat(), "run": str(run),
        "source_sha256": {name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                          for name in ("collect_t042.py", "collect_t040.py", "analyze_t042.py")},
        "log_policy": "Keep checks.rpt and selected reports; timing/stage raw logs stay in runs/; keep bounded excerpts with source SHA-256."
    }, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return summary["T042_pass"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    raise SystemExit(0 if assess(args.run.resolve(), args.out.resolve()) else 1)
