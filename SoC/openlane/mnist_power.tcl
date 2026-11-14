# Unit choices match OpenLane signoff. Simulation has no cell delays: this
# captures functional toggles, not hazards or silicon power measurements.
if {[catch {
set_cmd_units -time ns -capacitance pF -current mA -voltage V -resistance kOhm
set run $::env(POWER_RUN)
# Output directory, relative to SoC/; default keeps the run-14 location.
if {[info exists ::env(POWER_OUT)]} {set out $::env(POWER_OUT)} else {set out reports/m6/power}
set lib [glob /pdk/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib]
read_liberty $lib
read_verilog $run/final/nl/nna.nl.v
link_design nna
read_sdc $run/final/sdc/nna.sdc
read_spef $run/final/spef/nom/nna.nom.spef
puts "=== DEFAULT ACTIVITY BASELINE (not MNIST) ==="
report_power -digits 9 > $out/default-power.rpt
if {![read_saif -scope TOP/nna $out/mnist.saif]} {error "SAIF read failed"}
# OpenSTA 2.6 exposes activity as {density duty origin}; newer annotation
# reporting commands are unavailable in this pinned image.
set counts [dict create]
set unknown_external 0
set external 0
foreach pin [get_pins -hierarchical *] {
    set origin [lindex [get_property $pin activity] 2]
    dict incr counts $origin
    if {[get_property $pin direction] ne "internal"} {
        incr external
        if {$origin ni {saif clock constant}} {incr unknown_external}
    }
}
if {![dict exists $counts saif] || [dict get $counts saif] == 0} {error "No SAIF annotated pins"}
set coverage [open $out/activity-coverage.tsv w]
puts $coverage "metric\tcount"
dict for {origin count} $counts {puts $coverage "$origin\t$count"}
puts $coverage "noninternal_pins\t$external"
puts $coverage "unknown_noninternal_pins\t$unknown_external"
close $coverage
if {$unknown_external != 0} {error "$unknown_external pins lack activity"}
puts "=== ONE MNIST INFERENCE, SAIF ANNOTATED ==="
report_power -digits 9 > $out/mnist-power.rpt
report_parasitic_annotation > $out/parasitic-annotation.rpt
} message options]} {
    puts stderr "POWER FAILED: $message"
    puts stderr [dict get $options -errorinfo]
    exit 1
}
exit
