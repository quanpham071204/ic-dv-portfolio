#!/usr/bin/env bash
set -euo pipefail
source_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ "${1:-}" == "--status" ]]; then
  exec python3 -B "$source_dir/supervise_t045.py" --status
fi
# Refuse before detachment, quota lookup or any Docker call while blocked.
python3 -B "$source_dir/supervise_t045.py" --check
if [[ "${1:-}" == "--launch" ]]; then
  runtime="$source_dir/../runtime"
  mkdir -p "$runtime"
  setsid python3 -B "$source_dir/supervise_t045.py" </dev/null >"$runtime/launcher.log" 2>&1 &
  printf '%s\n' "$!" >"$runtime/supervisor-launch.pid"
  printf 'T045 supervisor PID %s; use --status to verify PID/start-time/SID\n' "$!"
else
  printf 'Use --launch after independent review and explicit execution authorization.\n' >&2
  exit 2
fi
