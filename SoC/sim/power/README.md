# MNIST activity-based NNA power

From `SoC/` after completing run 14:

```sh
bash openlane/run_power.sh
python3 openlane/test_check_power.py
```

Verilator builds the **mapped post-route netlist** with the Sky130 functional
cell models and native SAIF tracing. The reused APB/memory driver runs image
0 from the versioned 1,000-image dataset. All three layers are compared with
the C model and the exported logits. Memory has zero waits; inactive memory
inputs are zero. Configuration and APB polling are included; reset and unrelated
regression groups are excluded. Full clock periods are recorded at 50 MHz.

OpenSTA uses TT/25°C/1.8 V Liberty, nominal extracted SPEF, and the final SDC.
`activity-coverage.tsv` classifies every leaf pin by the installed OpenSTA 2.6
`activity` property. SAIF, clock and constant origins are accepted; unknown
non-internal pins cause failure. Liberty internal state pins are counted
separately. The runner validates time units/duration, golden simulation,
fresh reports and power totals, then writes `summary.json` and status PASS.
Check both status and summary; a stale summary from an interrupted rerun is
not a new result. Fault-injection checks reject zero duration, unknown activity,
OpenSTA errors and stale reports.

This is a zero-delay **functional estimate**, without glitch activity or SDF
timing simulation. It covers NNA only, excluding CPU/external RAM. Tap, fill
and decap cells lacking Liberty power models are excluded; the OpenSTA log
lists these blackboxes. One selected image is not a dataset average or a
silicon measurement. The SAIF, build log and original GDS remain local; selected
reports and input hashes are versioned. Do not substitute OpenLane's default
activity estimate for this MNIST-driven estimate.
