#!/usr/bin/env python3
"""Archive a completed NNA run and check its metrics without trusting flow exit alone."""
import argparse
import gzip
import hashlib
import json
import shutil
import tarfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("report_dir", type=Path)
    parser.add_argument("--command-exit-code", type=int,
                        help="Omit if the original command status is unknown; stored as null.")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--state", type=Path,
                        help="Explicit completed post-signoff state_out.json when flow has no final/.")
    args = parser.parse_args()
    run, out = args.run_dir, args.report_dir
    out.mkdir(parents=True, exist_ok=True)
    # Missing final results are an error, never zero violations.
    state = json.loads(args.state.read_text()) if args.state else None
    metrics = state["metrics"] if state else json.loads((run / "final/metrics.json").read_text())
    config = json.loads((run / "resolved.json").read_text())
    keys = [
        "magic__drc_error__count", "klayout__drc_error__count",
        "design__lvs_error__count", "route__drc_errors",
        "antenna__violating__nets", "antenna__violating__pins",
        "timing__setup_vio__count", "timing__hold_vio__count",
        "design__max_cap_violation__count", "design__max_slew_violation__count",
    ]
    violations = {key: metrics.get(key) for key in keys}
    missing = [key for key, value in violations.items() if value is None]
    failures = [key for key, value in violations.items() if value is not None and value != 0]
    period = config["CLOCK_PERIOD"]
    corners = []
    for corner in config["STA_CORNERS"]:
        values = {
            key: metrics[f"{key}__corner:{corner}"]
            for key in ["timing__setup__ws", "timing__hold__ws",
                        "timing__setup_vio__count", "timing__hold_vio__count",
                        "design__max_cap_violation__count", "design__max_slew_violation__count"]
        }
        corners.append({"corner": corner, **values})
    worst_setup = min(row["timing__setup__ws"] for row in corners)
    summary = {
        "run": run.name,
        "metrics_source": str(args.state or run / "final/metrics.json"),
        "final_directory_present": (run / "final/metrics.json").exists(),
        "command_exit_code": args.command_exit_code,
        "signoff_metrics_clean": not (failures or missing),
        "failing_or_missing_metrics": failures + missing,
        "failing_metrics": failures,
        "missing_metrics": missing,
        "clock_period_ns": period,
        "target_frequency_mhz": 1000 / period,
        "sta_fmax_estimate_mhz": 1000 / (period - worst_setup),
        "fmax_method": "1000 / (clock_period_ns - worst_setup_slack_ns); post-route STA, fixed IO delays; not a frequency sweep",
        "cell_area_um2": metrics["design__instance__area"],
        "die_area_um2": metrics["design__die__area"],
        "core_area_um2": metrics["design__core__area"],
        "cell_count_metric": metrics["design__instance__count"],
        "violations": violations,
        "corners": corners,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    shutil.copyfile(run / "resolved.json", out / "resolved.json")
    if args.state:
        shutil.copyfile(args.state, out / "source-state.json")
    for pattern, name in [
        ("*-openroad-stapostpnr/summary.rpt", "timing-summary.rpt"),
        ("*-misc-reportmanufacturability/manufacturability.rpt", "manufacturability.rpt"),
        ("*-netgen-lvs/reports/lvs.netgen.rpt", "lvs.rpt"),
    ]:
        matches = list(run.glob(pattern))
        if len(matches) == 1:
            shutil.copyfile(matches[0], out / name)
    for sta_dir in run.glob("*-openroad-stapostpnr"):
        for corner in config["STA_CORNERS"]:
            target = out / "sta" / corner
            target.mkdir(parents=True, exist_ok=True)
            for name in ("max.rpt", "min.rpt", "checks.rpt", "violator_list.rpt"):
                source = sta_dir / corner / name
                if source.exists():
                    if name in ("max.rpt", "min.rpt"):
                        report = source.read_text()
                        first = report.find("Startpoint:")
                        second = report.find("Startpoint:", first + 1)
                        excerpt = report[:second] if second >= 0 else report
                        (target / name).write_text(
                            "# First path excerpt; full report retained in local reports.tar.gz\n" + excerpt)
                    else:
                        shutil.copyfile(source, target / name)
    # Preserve the original reports, tool logs, commands and metrics by step.
    with tarfile.open(out / "reports.tar.gz", "w:gz") as archive:
        for path in sorted(run.rglob("*")):
            rel = path.relative_to(run)
            if path.is_file() and "tmp" not in rel.parts and (
                path.suffix in {".rpt", ".log"}
                or path.name in {"COMMANDS", "state_out.json", "or_metrics_out.json"}
            ):
                archive.add(path, arcname=str(rel))
    artifacts = {}
    for directory, filename in [("gds", "nna.gds"), ("nl", "nna.nl.v"),
                                ("sdc", "nna.sdc"), ("lef", "nna.lef")]:
        source = run / "final" / directory / filename
        if state and state.get(directory):
            # Resolve container paths only within this exact run, never another run.
            relative = Path(state[directory]).relative_to(Path('/work/openlane/nna/runs') / run.name)
            source = run / relative
        if source.exists():
            raw = source.read_bytes()
            (out / (filename + ".gz")).write_bytes(gzip.compress(raw, mtime=0))
            artifacts[filename] = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
    if "nna.gds" not in artifacts:
        raise FileNotFoundError("Final NNA GDS is missing")
    (out / "artifacts.json").write_text(json.dumps(artifacts, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    if args.check and (failures or missing or args.command_exit_code != 0):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
