#!/usr/bin/env bash
# Gate-level, zero-delay activity for exactly one MNIST inference, then OpenSTA
# with the same mapped netlist, nominal SPEF, TT liberty and final SDC.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
run=${1:-openlane/nna/runs/m6-50mhz-14}
pdk=${NNA_PDK_ROOT:-/tmp/soc-m6-pdk}
out=${POWER_OUT:-reports/m6/power}
mkdir -p "$out"
printf '{"status":"RUNNING"}\n' > "$out/status.json"
trap 'printf '\''{"status":"FAILED"}\n'\'' > "$out/status.json"' ERR
verilator --cc --exe --build -j 4 --trace-saif --trace-underscore \
    --timescale 1ns/1ps --top-module nna --Mdir build-power \
    -Wno-fatal -Wno-TIMESCALEMOD -Wno-PINMISSING -Wno-DECLFILENAME \
    -Wno-UNUSEDSIGNAL -Wno-UNDRIVEN -Wno-MULTITOP \
    -CFLAGS "-I$PWD/model -O2" "$run/final/nl/nna.nl.v" \
    "$pdk/sky130A/libs.ref/sky130_fd_sc_hd/verilog/primitives.v" \
    "$pdk/sky130A/libs.ref/sky130_fd_sc_hd/verilog/sky130_fd_sc_hd.v" \
    sim/power/mnist_activity.cpp model/nna_ref.c > "$out/build.log" 2>&1
./build-power/Vnna data/mnist "$out/mnist.saif" > "$out/simulation.log" 2>&1
image=ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e
docker run --rm --user "$(id -u):$(id -g)" \
    -v "$PWD:/work" -v "$pdk:/pdk:ro" -w /work \
    -e POWER_RUN="$run" -e POWER_OUT="$out" "$image" sta -exit openlane/mnist_power.tcl \
    > "$out/sta.log" 2>&1
python3 openlane/check_power.py "$run" "$out"
