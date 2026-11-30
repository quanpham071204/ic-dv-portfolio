#!/usr/bin/env bash
# Print the registered container argv, manage read-only bind mountpoints cleanly,
# and optionally run the scratch-only C600 startup probe in the pinned image.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
PINNED_IMAGE="ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e"

CREATED_RUNS_DIR=0
CREATED_T042D_MP=0
CREATED_C600_MP=0
CLEANUP_REPO_ROOT=""
CLEANUP_C600_TAG=""

real_home() {
  python3 -c 'import os, pwd; print(pwd.getpwuid(os.getuid()).pw_dir)'
}

ensure_ro_mountpoints() {
  local repo_root="$1"
  local c600_tag="${2:-}"
  CLEANUP_REPO_ROOT="$repo_root"
  CLEANUP_C600_TAG="$c600_tag"
  local runs_dir="$repo_root/SoC/openlane/soc/runs"
  local t042d_mp="$runs_dir/soc-25mhz-T042-d"

  if [ ! -e "$runs_dir" ]; then
    mkdir -p "$runs_dir"
    CREATED_RUNS_DIR=1
  fi
  if [ ! -e "$t042d_mp" ]; then
    mkdir "$t042d_mp"
    CREATED_T042D_MP=1
  fi
  if [ -n "$c600_tag" ] && [ ! -e "$runs_dir/$c600_tag" ]; then
    mkdir "$runs_dir/$c600_tag"
    CREATED_C600_MP=1
  fi
}

cleanup_ro_mountpoints() {
  local repo_root="$CLEANUP_REPO_ROOT"
  [ -n "$repo_root" ] || return 0
  local runs_dir="$repo_root/SoC/openlane/soc/runs"
  if [ "$CREATED_C600_MP" -eq 1 ] && [ -n "$CLEANUP_C600_TAG" ]; then
    rmdir "$runs_dir/$CLEANUP_C600_TAG" 2>/dev/null || true
    CREATED_C600_MP=0
  fi
  if [ "$CREATED_T042D_MP" -eq 1 ]; then
    rmdir "$runs_dir/soc-25mhz-T042-d" 2>/dev/null || true
    CREATED_T042D_MP=0
  fi
  if [ "$CREATED_RUNS_DIR" -eq 1 ]; then
    rmdir "$runs_dir" 2>/dev/null || true
    CREATED_RUNS_DIR=0
  fi
}

guard_series_not_frozen_r1() {
  local repo_root="$1"
  local raw_series="$2"
  local rep_root="$repo_root/SoC/reports/m6-l2/soc-T052"
  python3 - "$rep_root" "$raw_series" <<'PY'
import json
from pathlib import Path
import sys

rep = Path(sys.argv[1])
raw = sys.argv[2].strip().lower()
if raw in ('', 'r1', 'none'):
    has_r1 = (
        (rep / 'hashes.json').exists() or
        any((rep / name).exists() for name in ('B0', 'dry', 'BASE', 'C600'))
    )
    if has_r1:
        sys.stderr.write(
            'Refusing unsuffixed/r1 series while frozen r1 evidence exists under '
            f'{rep}; pass --series r3\n'
        )
        raise SystemExit(64)
elif raw == 'r2':
    plan_r2_frozen = False
    plan_p = rep / 'plan.json'
    if plan_p.is_file():
        try:
            plan_r2_frozen = (
                json.loads(plan_p.read_text()).get('series_registry', {}).get('r2', {}).get('status') == 'frozen_historical'
            )
        except (OSError, ValueError):
            plan_r2_frozen = False
    has_r2 = plan_r2_frozen or ((rep / 'BASE-r2/runner-seal.json').is_file() and (rep / 'C600-r2/finished.json').is_file())
    if has_r2:
        sys.stderr.write(
            'Refusing frozen r2 series while frozen r2 evidence exists under '
            f'{rep}; pass --series r3\n'
        )
        raise SystemExit(64)
PY
}


print_command_argv() {
  local phase="$1"
  local series="${2:-${T052_SERIES:-r3}}"
  python3 - "$phase" "$series" <<'PY'
import json
import sys

phase = sys.argv[1]
raw_series = sys.argv[2].strip()
series = '' if raw_series.lower() in ('', 'r1', 'none') else raw_series

if phase == 'dry':
    argv = ['python3', '/work/openlane/soc/dryrun_t052.py', '--phase', 'dry']
    if series:
        argv += ['--series', series]
    argv += ['--plan', '/work/reports/m6-l2/soc-T052/plan.json', '--output', '/out']
elif phase == 'dry-startup':
    argv = ['python3', '/work/openlane/soc/flow_t052.py', '--phase', 'C600']
    if series:
        argv += ['--series', series]
    argv += ['--plan', '/work/reports/m6-l2/soc-T052/plan.json',
             '--output', '/out/scratch/c600-startup', '--startup-probe']
else:
    argv = ['python3', '/work/openlane/soc/flow_t052.py', '--phase', phase]
    if series:
        argv += ['--series', series]
    argv += ['--plan', '/work/reports/m6-l2/soc-T052/plan.json', '--output', '/out']

print(json.dumps(argv))
PY
}

usage() {
  cat >&2 <<'EOF'
Usage:
  run_t052_tag.sh --print-command [--series <r3|r2|r1>] dry|dry-startup|BASE|C600|QS|QU|QC|G40
  run_t052_tag.sh --run-startup-probe --scratch-dir <abs_dir> [--series <r3|r2|r1>]
  run_t052_tag.sh --self-test
EOF
  exit 64
}

run_self_test() {
  local cmd_r3 cmd_r1 cmd_st tmp
  cmd_r3="$(print_command_argv C600 r3)"
  cmd_r1="$(print_command_argv C600 r1)"
  cmd_st="$(print_command_argv dry-startup r3)"
  python3 - "$cmd_r3" "$cmd_r1" "$cmd_st" <<'PY'
import json, sys
r3 = json.loads(sys.argv[1])
r1 = json.loads(sys.argv[2])
st = json.loads(sys.argv[3])
assert r3 == ['python3', '/work/openlane/soc/flow_t052.py', '--phase', 'C600', '--series', 'r3', '--plan', '/work/reports/m6-l2/soc-T052/plan.json', '--output', '/out'], r3
assert '--series' not in r1 and '--phase' in r1, r1
assert '--startup-probe' in st and '/out/scratch/c600-startup' in st and '--series' in st and 'r3' in st, st
PY

  tmp="$(mktemp -d)"
  trap 'rm -rf "$tmp"' RETURN
  mkdir -p "$tmp/SoC/openlane/soc"
  ensure_ro_mountpoints "$tmp" "soc-T052-C600-r3"
  test -d "$tmp/SoC/openlane/soc/runs/soc-25mhz-T042-d"
  test -d "$tmp/SoC/openlane/soc/runs/soc-T052-C600-r3"
  cleanup_ro_mountpoints
  test ! -e "$tmp/SoC/openlane/soc/runs"

  # Existing non-empty runs/soc-25mhz-T042-d must remain untouched.
  mkdir -p "$tmp/SoC/openlane/soc/runs/soc-25mhz-T042-d"
  printf 'keep\n' >"$tmp/SoC/openlane/soc/runs/soc-25mhz-T042-d/marker.txt"
  ensure_ro_mountpoints "$tmp"
  test "$CREATED_T042D_MP" -eq 0
  cleanup_ro_mountpoints
  test -f "$tmp/SoC/openlane/soc/runs/soc-25mhz-T042-d/marker.txt"
  rm -rf "$tmp"
  mkdir -p "$tmp/SoC/reports/m6-l2/soc-T052/BASE"
  if guard_series_not_frozen_r1 "$tmp" r1 2>/dev/null; then
    echo "Expected guard_series_not_frozen_r1 to block r1 when BASE exists" >&2
    return 1
  fi
  if guard_series_not_frozen_r1 "$tmp" "" 2>/dev/null; then
    echo "Expected guard_series_not_frozen_r1 to block empty series when BASE exists" >&2
    return 1
  fi
  guard_series_not_frozen_r1 "$tmp" r3
  mkdir -p "$tmp/SoC/reports/m6-l2/soc-T052/BASE-r2" "$tmp/SoC/reports/m6-l2/soc-T052/C600-r2"
  : >"$tmp/SoC/reports/m6-l2/soc-T052/BASE-r2/runner-seal.json"
  : >"$tmp/SoC/reports/m6-l2/soc-T052/C600-r2/finished.json"
  if guard_series_not_frozen_r1 "$tmp" r2 2>/dev/null; then
    echo "Expected guard_series_not_frozen_r1 to block frozen r2 when BASE-r2 sealed & C600-r2 finished" >&2
    return 1
  fi
  guard_series_not_frozen_r1 "$tmp" r3
  rm -rf "$tmp"
  mkdir -p "$tmp/SoC/reports/m6-l2/soc-T052"
  guard_series_not_frozen_r1 "$tmp" r1
  rm -rf "$tmp"
  grep -Fq -- '--name "$probe_name"' "$SCRIPT_DIR/run_t052_tag.sh"
  grep -Fq -- '--label "t052.screen=startup-probe"' "$SCRIPT_DIR/run_t052_tag.sh"
  trap - RETURN
  echo '{"status":"PASS","self_test":"run_t052_tag.sh"}'
}

run_startup_probe() {
  local scratch_dir="$1"
  local series="$2"
  local rhome t042d_dir pdk_dir lockfile pre_hashes post_hashes safe_series probe_name
  guard_series_not_frozen_r1 "$DEFAULT_REPO_ROOT" "$series"
  [[ "$scratch_dir" == /* ]] || { echo "Scratch dir must be absolute: $scratch_dir" >&2; exit 64; }
  python3 - "$scratch_dir" "$DEFAULT_REPO_ROOT" <<'PY'
from pathlib import Path
import sys
s = Path(sys.argv[1]).resolve()
repo = Path(sys.argv[2]).resolve()
assert not s.is_relative_to(repo), f'Scratch dir must be outside repo worktree: {s}'
PY
  rhome="$(real_home)"
  t042d_dir="${T052_T042D_DIR:-$rhome/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d}"
  pdk_dir="${T052_PDK_ROOT:-$rhome/m6-pdk}"
  lockfile="$rhome/.openlane.lock"
  test -d "$t042d_dir"
  test -d "$pdk_dir"

  exec 9>"$lockfile"
  flock -n 9 || { echo "Busy lock: $lockfile" >&2; exit 1; }
  test -z "$(docker ps -q --filter ancestor="$PINNED_IMAGE")"
  test -z "$(docker ps -q --filter label=t052.screen)"

  trap cleanup_ro_mountpoints EXIT INT TERM HUP
  ensure_ro_mountpoints "$DEFAULT_REPO_ROOT"

  mkdir -p "$scratch_dir"
  rm -rf "$scratch_dir/scratch/c600-startup"

  pre_hashes="$(python3 - "$t042d_dir" <<'PY'
import hashlib, json, sys
from pathlib import Path
base = Path(sys.argv[1])
rels = ['resolved.json', '29-openroad-detailedplacement/state_out.json', '29-openroad-detailedplacement/soc_top.odb']
print(json.dumps({r: hashlib.sha256((base / r).read_bytes()).hexdigest() for r in rels}))
PY
)"

  readarray -t probe_argv < <(python3 - "$series" <<'PY'
import json, sys
raw = sys.argv[1].strip()
series = '' if raw.lower() in ('', 'r1', 'none') else raw
argv = ['python3', '/work/openlane/soc/flow_t052.py', '--phase', 'C600']
if series:
    argv += ['--series', series]
argv += ['--plan', '/work/reports/m6-l2/soc-T052/plan.json',
         '--output', '/out/scratch/c600-startup', '--startup-probe']
for a in argv:
    print(a)
PY
)

  safe_series="$(printf '%s' "${series:-r3}" | tr -cs 'A-Za-z0-9_.-' '-')"
  probe_name="t052-startup-probe-${safe_series}-$$"
  docker run --rm --network=none --pull=never --memory=8g --read-only \
    --name "$probe_name" \
    --label "t052.screen=startup-probe" \
    --user "$(id -u):$(id -g)" \
    -e HOME=/out -e TMPDIR=/out -e PYTHONDONTWRITEBYTECODE=1 \
    -v "$DEFAULT_REPO_ROOT/SoC:/work:ro" \
    -v "$t042d_dir:/work/openlane/soc/runs/soc-25mhz-T042-d:ro" \
    -v "$pdk_dir:/pdk:ro" \
    -v "$scratch_dir:/out:rw" \
    --workdir /out \
    "$PINNED_IMAGE" "${probe_argv[@]}" >"$scratch_dir/probe-container.log" 2>&1

  post_hashes="$(python3 - "$t042d_dir" <<'PY'
import hashlib, json, sys
from pathlib import Path
base = Path(sys.argv[1])
rels = ['resolved.json', '29-openroad-detailedplacement/state_out.json', '29-openroad-detailedplacement/soc_top.odb']
print(json.dumps({r: hashlib.sha256((base / r).read_bytes()).hexdigest() for r in rels}))
PY
)"
  test "$pre_hashes" = "$post_hashes"

  python3 - "$scratch_dir" "$pre_hashes" <<'PY'
import json, sys
from pathlib import Path

scratch = Path(sys.argv[1])
hashes = json.loads(sys.argv[2])
out_dir = scratch / 'scratch/c600-startup'
sp = json.loads((out_dir / 'startup-probe.json').read_text())
assert sp['complete'] == 'T052_COMPLETE', sp
assert sp['cli_parsed'] is True and sp['flow_started'] is True and sp['runtime_dir_exists'] is True, sp
assert sp['cts_clk_max_wire_length'] == 600, sp
assert sp['stopped_before_step'] == 'OpenROAD.CTS', sp
step_dirs = [p.name for p in out_dir.iterdir() if p.is_dir() and p.name[:2].isdigit()]
assert not step_dirs, f'Unexpected step dirs executed: {step_dirs}'
summary = {'status': 'PASS', 'startup_probe': sp, 't042d_hashes_unchanged': hashes, 'step_dirs': step_dirs}
(scratch / 'probe-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps(summary, indent=2))
PY
  cleanup_ro_mountpoints
  trap - EXIT INT TERM HUP
}

[ $# -ge 1 ] || usage
mode="$1"
shift

case "$mode" in
  --self-test)
    [ $# -eq 0 ] || usage
    run_self_test
    ;;
  --print-command)
    series="${T052_SERIES:-r3}"
    while [ $# -gt 0 ]; do
      case "$1" in
        --series)
          [ $# -ge 2 ] || usage
          series="$2"
          shift 2
          ;;
        dry|dry-startup|BASE|C600|QS|QU|QC|G40)
          [ $# -eq 1 ] || usage
          guard_series_not_frozen_r1 "$DEFAULT_REPO_ROOT" "$series"
          print_command_argv "$1" "$series"
          exit 0
          ;;
        *)
          usage
          ;;
      esac
    done
    usage
    ;;
  --run-startup-probe)
    scratch_dir=""
    series="${T052_SERIES:-r3}"
    while [ $# -gt 0 ]; do
      case "$1" in
        --scratch-dir)
          [ $# -ge 2 ] || usage
          scratch_dir="$2"
          shift 2
          ;;
        --series)
          [ $# -ge 2 ] || usage
          series="$2"
          shift 2
          ;;
        *)
          usage
          ;;
      esac
    done
    [ -n "$scratch_dir" ] || usage
    run_startup_probe "$scratch_dir" "$series"
    ;;
  *)
    usage
    ;;
esac
