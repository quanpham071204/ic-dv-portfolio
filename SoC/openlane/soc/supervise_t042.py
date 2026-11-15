#!/usr/bin/env python3
"""Run one predeclared T042 experiment, saving the original exit before collection."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess


def now():
    return datetime.now(timezone.utc).isoformat()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=list("abcd"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    tag = f"soc-25mhz-T042-{args.variant}"
    run = root / "SoC/openlane/soc/runs" / tag
    out = root / "SoC/reports/m6-l2/soc-T042" / ("attempt-" + args.variant)
    assert not run.exists(), f"Consumed tag: {tag}"
    assert not (out / "started.txt").exists(), f"Consumed tag: {tag}"
    containers = subprocess.check_output(["docker", "ps", "--format", "{{.Image}} {{.Names}}"], text=True)
    assert not any("openlane" in row.lower() for row in containers.splitlines()), containers
    assert not subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=root), "Commit before running"
    config = f"openlane/soc/config-T042-{args.variant}.json"
    command = ["bash", "SoC/openlane/soc/run_t042.sh", "--run-tag", tag, "--condensed"]
    env = os.environ.copy()
    env.update(NNA_PDK_ROOT=str(Path.home() / "m6-pdk"), NNA_CTS_OVERLAY="0", NNA_T042_CONFIG=config)
    out.mkdir(parents=True, exist_ok=True)
    files = list((root / "SoC/rtl").rglob("*.sv")) + list((root / "SoC/rtl").rglob("*.v"))
    files += [p for p in (root / "SoC/openlane/soc").iterdir() if p.is_file() and p.suffix in (".tcl", ".json", ".py", ".sh", ".sdc", ".v", ".cfg")]
    hashes = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
    (out / "source-sha256.json").write_text(json.dumps(hashes, indent=2) + "\n")
    (out / "invocation.json").write_text(json.dumps({"command": command, "cwd": str(root),
        "environment": {k: env[k] for k in ("NNA_PDK_ROOT", "NNA_CTS_OVERLAY", "NNA_T042_CONFIG")},
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip(),
        "other_containers": containers}, indent=2) + "\n")
    (out / "input-config.json").write_bytes((root / "SoC" / config).read_bytes())
    (out / "started.txt").write_text(now() + "\n")
    for stage in ("before", "after"):
        if stage == "after":
            with (out / "console.log").open("w") as stream:
                result = subprocess.run(command, cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT)
            (out / "exit.txt").write_text(str(result.returncode) + "\n")
            (out / "finished.txt").write_text(now() + "\n")
        with (out / f"dmesg-{stage}.txt").open("w") as stream:
            kernel = subprocess.run(["dmesg", "--ctime"], stdout=stream, stderr=subprocess.STDOUT)
        (out / f"dmesg-{stage}-exit.txt").write_text(str(kernel.returncode) + "\n")
    print(f"{tag}: original flow exit {result.returncode}; {now()}", flush=True)


if __name__ == "__main__":
    main()
