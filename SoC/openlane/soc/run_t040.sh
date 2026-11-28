#!/usr/bin/env bash
# Separate entry point: the NNA runner and its CTS overlay are unchanged.
set -euo pipefail
soc_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
pdk_root=${NNA_PDK_ROOT:-$HOME/m6-pdk}
if [ "${NNA_CTS_OVERLAY:-0}" != 0 ]; then
    echo 'T040 requires NNA_CTS_OVERLAY=0' >&2
    exit 1
fi
image=ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e
exec docker run --rm --user "$(id -u):$(id -g)" \
    -v "$soc_dir:/work" -v "$pdk_root:/pdk" -w /work \
    "$image" python3 /work/openlane/soc/flow_t040.py \
    --pdk-root /pdk --pdk sky130A --scl sky130_fd_sc_hd --jobs 4 \
    "$@" /work/openlane/soc/config-T040.json
