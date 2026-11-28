# Read-only P2.3 observations appended to the existing per-corner STA process.
source $::env(SCRIPTS_DIR)/openroad/sta/corner.tcl
set sta_report_default_digits 17
puts "%OL_CREATE_REPORT h1-p2-checks.rpt"
report_check_types -max_slew -max_capacitance -violators -digits 17 -no_line_splits
puts "H1_P2_CHECKS_COMPLETE"
puts "%OL_END_REPORT"
set h1_clock_nets {clknet_leaf_69_clk clknet_leaf_459_clk clknet_leaf_461_clk clknet_3_4_0_clk clknet_6_33__leaf_clk}
set h1_clock_index 0
foreach h1_net $h1_clock_nets {
    if {[llength [get_nets -quiet $h1_net]] != 1} {error "Missing unique P2.3 clock $h1_net"}
    puts "%OL_CREATE_REPORT h1-p2-clock-$h1_clock_index.rpt"
    # Without -violators, emit all constrained pins, including currently MET.
    report_check_types -net $h1_net -max_slew -max_capacitance -digits 17 -no_line_splits
    puts "H1_P2_CLOCK_COMPLETE $h1_net"
    puts "%OL_END_REPORT"
    incr h1_clock_index
}
puts "H1_P2_ELECTRICAL_REPORTS_COMPLETE"
