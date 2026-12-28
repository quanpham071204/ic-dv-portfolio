#!/usr/bin/env bash
# Run the pinned OpenLane image without requiring host Python/Tk packages.
set -euo pipefail
soc_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
pdk_root=${NNA_PDK_ROOT:-/tmp/soc-m6-pdk}
image=ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e
mkdir -p "$pdk_root"
# NNA_CONFIG: configuration file, relative to SoC/. A variant must sit next to
# config.json because OpenLane resolves "dir::" paths and the runs/ directory
# from the configuration file's directory.
config=${NNA_CONFIG:-openlane/nna/config.json}
# The CTS overlay (on by default from 2026-11-14, run 35 is the current
# default configuration) mounts openlane/nna/cts.tcl over the image's CTS script. It
# is OpenLane's own cts.tcl plus one call that clones clock buffers with more
# than 10 loads (openlane/nna/cts_split.tcl). Runs 01-20 were made without
# it: reproduce them with NNA_CTS_OVERLAY=0.
overlay=()
if [ "${NNA_CTS_OVERLAY:-1}" = 1 ]; then
    overlay=(-v "$soc_dir/openlane/nna/cts.tcl:/nix/store/ss2cw3sxbrwwx9jl0rrppbw4kgcmgi2n-python3-3.11.9-env/lib/python3.11/site-packages/openlane/scripts/openroad/cts.tcl:ro")
fi
exec docker run --rm --user "$(id -u):$(id -g)" \
    -v "$soc_dir:/work" -v "$pdk_root:/pdk" "${overlay[@]}" -w /work \
    "$image" openlane --pdk-root /pdk --pdk sky130A \
    --scl sky130_fd_sc_hd --jobs 4 "$@" "/work/$config"
