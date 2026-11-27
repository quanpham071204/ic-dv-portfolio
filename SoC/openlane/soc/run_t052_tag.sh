#!/usr/bin/env bash
# Print the registered container argv. The chain runner owns every launch.
set -euo pipefail
[[ $# == 2 && $1 == --print-command ]] || {
  printf 'Usage: run_t052_tag.sh --print-command dry|BASE|C600|QS|QU|QC|G40\n' >&2
  exit 64
}
case $2 in dry|BASE|C600|QS|QU|QC|G40) ;; *) exit 64;; esac
python3 - "$2" <<'PY'
import json
import sys
phase = sys.argv[1]
entry = 'dryrun_t052.py' if phase == 'dry' else 'flow_t052.py'
print(json.dumps(['python3', '/work/openlane/soc/' + entry, '--phase', phase,
                  '--plan', '/work/reports/m6-l2/soc-T052/plan.json', '--output', '/out']))
PY
