#!/usr/bin/env bash
set -euo pipefail
soc_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
pdk_root=${NNA_PDK_ROOT:-$HOME/m6-pdk}
config=${NNA_T043_CONFIG:?Set NNA_T043_CONFIG to the predeclared T043 config}
test "${NNA_CTS_OVERLAY:-0}" = 0
image=ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e
exec docker run --rm --pull=never --network=none --user "$(id -u):$(id -g)" \
    -v "$soc_dir:/work" -v "$pdk_root:/pdk:ro" -w /work \
    "$image" python3 /work/openlane/soc/flow_t043.py \
    --pdk-root /pdk --pdk sky130A --scl sky130_fd_sc_hd --jobs 4 \
    "$@" "/work/$config"
