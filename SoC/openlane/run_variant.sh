#!/usr/bin/env bash
# One OpenLane experiment from start to finish: run the flow, keep its exit
# code, collect the reports, and print the per-net analysis.
#
# Usage (inside WSL, any directory):
#   bash openlane/run_variant.sh TAG [CONFIG]
#     TAG     suffix of the run tag: 12 gives run tag m6-50mhz-12, reports in
#             reports/m6/run-12, console log reports/m6/openlane-12.log
#     CONFIG  configuration file relative to SoC/ (default
#             openlane/nna/config.json). A variant must sit next to config.json
#             (see run_nna.sh); files named openlane/nna/variant-* are ignored
#             by Git, the copy kept is reports/m6/run-TAG/input-config.json.
#
# Different tags keep artifacts separate. --jobs controls OpenLane jobs;
# individual tools may use more threads (see resolved.json and tool logs).
#
# Exit status: 0 only if the flow exited 0 and analyze_run.py finds the run
# clean; 1 otherwise; 2 for a usage error. A non-zero status is the normal
# outcome of an experiment that still has violations.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." || exit 2
tag=${1:?usage: run_variant.sh TAG [CONFIG]}
config=${2:-openlane/nna/config.json}
run=openlane/nna/runs/m6-50mhz-$tag
out=reports/m6/run-$tag
[ -f "$config" ] || { echo "configuration $config not found" >&2; exit 2; }
if [ -e "$run" ]; then
    echo "$run already exists: every run needs a new tag so earlier evidence is kept" >&2
    exit 2
fi

mkdir -p "$out"
cp "$config" "$out/input-config.json"
# Keep the constraint files this configuration points to, under fixed names.
python3 - "$config" "$out" <<'PY'
import json, shutil, sys
from pathlib import Path
config, out = Path(sys.argv[1]), Path(sys.argv[2])
values = json.loads(config.read_text())
for key, name in (("PNR_SDC_FILE", "pnr.sdc"), ("SIGNOFF_SDC_FILE", "signoff.sdc")):
    value = values.get(key)
    if isinstance(value, str) and value.startswith("dir::"):
        shutil.copyfile(config.parent / value[len("dir::"):], out / name)
PY

# Record whether the CTS overlay was mounted, with copies of its two files.
echo "NNA_CTS_OVERLAY=${NNA_CTS_OVERLAY:-1}" > "$out/cts-overlay.txt"
if [ "${NNA_CTS_OVERLAY:-1}" = 1 ] && [ -f openlane/nna/cts.tcl ]; then
    cp openlane/nna/cts.tcl openlane/nna/cts_split.tcl "$out/"
fi
echo "[$(date +%H:%M:%S)] run $tag: flow started (configuration $config)" "(NNA_CTS_OVERLAY=${NNA_CTS_OVERLAY:-1})"
rc=0
NNA_CONFIG=$config bash openlane/run_nna.sh --run-tag "m6-50mhz-$tag" > "reports/m6/openlane-$tag.log" 2>&1 || rc=$?
echo "$rc" > "reports/m6/openlane-$tag.exit"
echo "[$(date +%H:%M:%S)] run $tag: flow exit code $rc"

# A flow that stops on a deferred error writes no final/ directory; its last
# step still holds the complete metrics.
if [ -f "$run/final/metrics.json" ]; then
    python3 openlane/collect_reports.py "$run" "$out" --command-exit-code "$rc" > "reports/m6/collect-$tag.log" 2>&1
else
    state=$(ls -d "$run"/*-misc-reportmanufacturability/state_out.json 2>/dev/null | tail -1)
    if [ -z "$state" ]; then
        echo "run $tag did not reach the last step; see reports/m6/openlane-$tag.log" >&2
        tail -n 30 "reports/m6/openlane-$tag.log" >&2
        exit 1
    fi
    python3 openlane/collect_reports.py "$run" "$out" --command-exit-code "$rc" --state "$state" > "reports/m6/collect-$tag.log" 2>&1
fi
echo "collector exit code $? (reports/m6/collect-$tag.log)"

clean=0
python3 openlane/analyze_run.py "$run" --check | tee "$out/analysis.txt" || clean=$?
[ "$rc" -eq 0 ] && [ "$clean" -eq 0 ]
