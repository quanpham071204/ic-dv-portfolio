# M6 experiments (2026-11-13)

01: baseline 20 ns, utilization 35%; config in reports/m6/run-01/input-config.json.
02: inherited experiment; slow default corner, DELAY 0, post-GRT repairs and antenna margins; config archived in run-02. Multiple groups changed by prior session, so improvement cannot be attributed to one knob.

03: relative to 02, change only electrical design-repair margin group:
DESIGN_REPAIR_MAX_SLEW_PCT and DESIGN_REPAIR_MAX_CAP_PCT 20 → 40.
Reason: post-route 02 passes setup/hold but has 52 slew and 1 cap violations.
Margin reserves more headroom before extracted wire parasitics. Root-clock
cap and antenna may need separate experiments; no guarantee this fixes them.
Command (SoC/): bash openlane/run_nna.sh --run-tag m6-50mhz-03
Keep 20 ns, synthesis, floorplan, CTS and antenna settings unchanged.

03 finished: command exit 2, no final/. Post-route setup/hold +3.2604/+0.1061 ns; slew 26, cap 1, antenna 9 nets/11 pins. DRC/LVS zero. Area 79253.5 um². Source: reports/m6/run-03/summary.json and comparison.md. Stop further trials at user request to reserve quota for handoff.
