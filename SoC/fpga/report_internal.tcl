# Read an existing routed OOC checkpoint; do not synthesize or reroute.
# vivado -mode batch -source fpga/report_internal.tcl -tclargs reports/m6/fpga-soc-v2
# Internal register-to-register STA is reported separately from boundary paths.
proc main {args} {
    if {[llength $args] != 1} {error "usage: report_internal.tcl REPORT_DIR"}
    set out [file normalize [lindex $args 0]]
    open_checkpoint [file join $out routed.dcp]
    if {[llength [get_clocks -quiet clk]] != 1} {error "Expected one clk clock"}
    set period [get_property PERIOD [get_clocks clk]]
    # Use register CELL collections so clock-enable/reset/control timing arcs,
    # DSP and RAM endpoints are included as well as ordinary flop D/Q paths.
    # Restricting endpoints to -data_pins could omit CE/control timing paths.
    set registers [all_registers -clock clk]
    if {[llength $registers] == 0} {error "No clk registers in checkpoint"}
    set paths_setup [get_timing_paths -from $registers -to $registers -setup -max_paths 1 -sort_by slack]
    set paths_hold [get_timing_paths -from $registers -to $registers -hold -max_paths 1 -sort_by slack]
    if {[llength $paths_setup] == 0 || [llength $paths_hold] == 0} {
        error "Internal setup/hold paths are missing"
    }
    set setup [get_property SLACK [lindex $paths_setup 0]]
    set hold [get_property SLACK [lindex $paths_hold 0]]
    if {![string is double -strict $setup] || ![string is double -strict $hold]} {
        error "Internal setup/hold slacks are not numeric"
    }
    report_timing -from $registers -to $registers -setup -max_paths 10 \
        -file [file join $out timing-internal-setup.rpt]
    report_timing -from $registers -to $registers -hold -max_paths 10 \
        -file [file join $out timing-internal-hold.rpt]
    set estimate unknown
    if {$period - $setup > 0} {set estimate [expr {1000.0/($period-$setup)}]}
    set status [expr {$setup >= 0 && $hold >= 0 ? "PASS" : "FAIL"}]
    set file [open [file join $out internal-summary.tsv] w]
    puts $file "metric\tvalue"
    puts $file "internal_status\t$status"
    puts $file "scope\tclk-register-to-clk-register; includes control pins; excludes top-level IO"
    puts $file "period_ns\t$period"
    puts $file "register_cell_count\t[llength $registers]"
    puts $file "internal_setup_wns_ns\t$setup"
    puts $file "internal_hold_whs_ns\t$hold"
    puts $file "internal_sta_fmax_estimate_mhz\t$estimate"
    puts $file "fmax_method\t1000/(period-internal_setup_slack); fixed routed checkpoint; not a sweep"
    puts $file "boundary_status\tSee original summary.tsv and validation.json; unchanged"
    close $file
    puts "INTERNAL RESULT: $status setup=$setup hold=$hold estimate_mhz=$estimate"
    if {$status ne "PASS"} {error "Internal register-to-register timing failed"}
}
if {[catch {main {*}$argv} message options]} {
    puts stderr "FAIL: $message"
    puts stderr [dict get $options -errorinfo]
    exit 1
}
exit 0
