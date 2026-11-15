#!/usr/bin/env python3
"""Query input/macro hold on a finished STA snapshot, without changing the design."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess


IMAGE = "ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e"
SCRIPTS = "/nix/store/ss2cw3sxbrwwx9jl0rrppbw4kgcmgi2n-python3-3.11.9-env/lib/python3.11/site-packages/openlane/scripts"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    soc = root / "SoC"
    run = args.run.resolve()
    assert not args.out.exists(), "Use a new query output directory"
    args.out.mkdir(parents=True)
    sta = next(run.glob("*-openroad-stapostpnr"))
    assert (sta / "state_out.json").is_file(), "STA has not finished"
    config = json.loads((run / "resolved.json").read_text())
    commands, summary = [], {}
    for corner in config["STA_CORNERS"]:
        stage = sta / corner
        envfiles = list(stage.glob("_env*.tcl"))
        assert len(envfiles) == 1
        log = (stage / "sta.log").read_text()
        assert "Reading macro netlist" not in log, "Unexpected macro netlist model; extend reconstruction explicitly"
        libs = re.findall(r"Reading cell library .* at '([^']+)'", log)
        assert len(libs) == 2
        env = {
            "T042_QUERY_ENV": "/work/" + str(envfiles[0].relative_to(soc)),
            "T042_QUERY_CORNER": corner, "T042_QUERY_LIBS": " ".join(libs),
            "T042_QUERY_SDC": re.search(r"Reading design constraints file at '([^']+)'", log)[1],
            "T042_QUERY_SPEF": re.search(r"Reading top-level design parasitics .* at '([^']+)'", log)[1],
            "T042_QUERY_SCRIPTS": SCRIPTS,
        }
        command = ["docker", "run", "--rm", "--pull=never", "--network=none", "--read-only",
                   "--user", "1000:1000", "-v", str(soc) + ":/work:ro",
                   "-v", str(Path.home() / "m6-pdk") + ":/pdk:ro"]
        for key, value in env.items():
            command.extend(["-e", key + "=" + value])
        command.extend(["--entrypoint", "sta", IMAGE, "-no_splash", "-exit", "/work/openlane/soc/query_t042_full.tcl"])
        with (args.out / (corner + ".rpt")).open("w") as stream:
            result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
        (args.out / (corner + "-exit.txt")).write_text(str(result.returncode) + "\n")
        text = (args.out / (corner + ".rpt")).read_text()
        assert result.returncode == 0 and "T042 FULL READ-ONLY QUERY COMPLETE" in text and not re.search(r"^Error", text, re.M)
        values = {}
        for label, marker in (("resetn", "WORST RESETN HOLD"), ("input", "WORST INPUT HOLD"), ("macro", "WORST MACRO HOLD")):
            section = text.split("T042 " + marker + "\n", 1)[1].split("T042 ", 1)[0]
            slack = re.search(r"([-\d.]+)\s+slack \((?:MET|VIOLATED)\)", section)
            assert slack is not None, (corner, label)
            values[label] = {"slack_ns": float(slack[1]),
                             "startpoint": re.search(r"^Startpoint: (.*)", section, re.M)[1],
                             "endpoint": re.search(r"^Endpoint: (.*)", section, re.M)[1]}
        summary[corner] = values
        commands.append({"command": command, "env_sha256": hashlib.sha256(envfiles[0].read_bytes()).hexdigest()})
        print(corner, {k: v["slack_ns"] for k, v in values.items()}, flush=True)
    sources = args.out / "source-used"
    sources.mkdir()
    hashes = {}
    for name in ("query_t042.py", "query_t042_inputs.tcl", "query_t042_full.tcl"):
        source = Path(__file__).with_name(name)
        shutil.copyfile(source, sources / name)
        hashes[name] = hashlib.sha256(source.read_bytes()).hexdigest()
    (args.out / "invocations.json").write_text(json.dumps(commands, indent=2) + "\n")
    (args.out / "summary.json").write_text(json.dumps({"completed_utc": datetime.now(timezone.utc).isoformat(),
        "run": str(run), "scope": "read-only query of final STA models; whole flow status is separate",
        "source_sha256": hashes, "corners": summary}, indent=2) + "\n")


if __name__ == "__main__":
    main()
