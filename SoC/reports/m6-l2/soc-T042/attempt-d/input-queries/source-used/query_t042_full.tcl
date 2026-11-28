# Extend the read-only input query with a query to all sixteen SRAM macros.
source /work/openlane/soc/query_t042_inputs.tcl
set macro_cells [get_cells g_*u_macro]
if { [llength $macro_cells] != 16 } {
    error "Expected exactly sixteen SRAM macro instances"
}
puts "T042 WORST MACRO HOLD"
report_checks -to [get_pins -of_objects $macro_cells] -path_delay min -sort_by_slack -group_count 1 -fields {slew cap input nets fanout} -format full_clock_expanded -corner [$corner name]
puts "T042 FULL READ-ONLY QUERY COMPLETE"
