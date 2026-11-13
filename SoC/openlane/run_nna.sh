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
exec docker run --rm --user "$(id -u):$(id -g)" \
    -v "$soc_dir:/work" -v "$pdk_root:/pdk" -w /work \
    "$image" openlane --pdk-root /pdk --pdk sky130A \
    --scl sky130_fd_sc_hd --jobs 4 "$@" "/work/$config"
