#!/usr/bin/env python3
"""Read a completed final STA snapshot and classify it; never run a design flow."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from analyze_t042 import classify, tables, wire_lengths
from collect_t040 import one
from query_t042 import IMAGE


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=list("abcd"))
    args = parser.parse_args()
    soc = Path(__file__).resolve().parents[2]
    run = soc / "openlane/soc/runs" / ("soc-25mhz-T042-" + args.variant)
    baseline_run = run.with_name("soc-25mhz-T040")
    out = soc / "reports/m6-l2/soc-T042" / ("attempt-" + args.variant)
    sta = one(run, "*-openroad-stapostpnr")
    state = json.loads((sta / "state_in.json").read_text())
    final = json.loads((sta / "state_out.json").read_text())
    source_odb = soc / state["odb"].removeprefix("/work/")
    baseline_state = json.loads(one(baseline_run, "*-openroad-stapostpnr/state_in.json").read_text())
    baseline_odb = soc / baseline_state["odb"].removeprefix("/work/")
    # Repair may resize buffers, but the synthesised functional design must be identical.
    synthesis = one(run, "*-yosys-synthesis/*.v")
    baseline_synthesis = one(baseline_run, "*-yosys-synthesis/*.v")
    assert digest(synthesis) == digest(baseline_synthesis), "Synthesis changed; inspect anchors explicitly"
    shutil.copyfile(run / "resolved.json", out / "resolved.json")
    if not (out / "finished.txt").exists() or not (out / "metrics.json").exists():
        (out / "metrics.json").write_text(json.dumps(final["metrics"], indent=2) + "\n")
    if not (out / "finished.txt").exists():
        (out / "sta-analysis-before-flow-finish.json").write_text(json.dumps({
            "scope": "Final STA stage completed; whole flow has not finished. Not signoff acceptance.",
            "state_out_sha256": digest(sta / "state_out.json")}, indent=2) + "\n")
    for corner in json.loads((run / "resolved.json").read_text())["STA_CORNERS"]:
        dest = out / "sta" / corner
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(sta / corner / "checks.rpt", dest / "checks.rpt")
    pins = sorted({r["pin"] for p in (out / "sta").glob("*/checks.rpt") for r in tables(p)})
    (out / "trace-pins.json").write_text(json.dumps(pins, indent=2) + "\n")
    prefix = ["docker", "run", "--rm", "--pull=never", "--network=none", "--read-only",
              "--user", "1000:1000", "-v", str(soc) + ":/work:ro", "-v", str(out) + ":/out:rw",
              "-w", "/work", "--entrypoint", "openroad", IMAGE, "-exit", "-python"]
    commands = [prefix + ["/work/openlane/soc/extract_t042.py", state["odb"],
                           "/out/trace-pins.json", "/out/connectivity.json"]]
    result = subprocess.run(commands[-1], capture_output=True, text=True)
    (out / "snapshot-extraction.txt").write_text(result.stdout + result.stderr)
    assert result.returncode == 0, result.stderr
    wires = one(run, "*-odb-reportwirelength/wire_lengths.csv")
    classify(out, json.loads((out / "connectivity.json").read_text()), wire_lengths(wires), out)
    commands.append(prefix + ["/work/openlane/soc/trace_t042_targets.py", baseline_state["odb"],
                              state["odb"], "/work/reports/m6-l2/soc-T042/baseline",
                              "/out/violations.csv", "/out/target-trace.json"])
    result = subprocess.run(commands[-1], capture_output=True, text=True)
    (out / "target-trace-execution.txt").write_text(result.stdout + result.stderr)
    assert result.returncode == 0, result.stderr
    sources = out / "analysis-source-used"
    sources.mkdir(exist_ok=True)
    for name in ("analyze_t042_run.py", "extract_t042.py", "analyze_t042.py", "trace_t042_targets.py"):
        shutil.copyfile(Path(__file__).with_name(name), sources / name)
    (out / "analysis-provenance.json").write_text(json.dumps({
        "commands": commands, "source_sha256": {str(p): digest(p) for p in
            [source_odb, baseline_odb, wires, synthesis, sta / "state_out.json",
             Path(__file__), Path(__file__).with_name("extract_t042.py"),
             Path(__file__).with_name("analyze_t042.py"), Path(__file__).with_name("trace_t042_targets.py")]},
        }, indent=2) + "\n")


if __name__ == "__main__":
    main()
