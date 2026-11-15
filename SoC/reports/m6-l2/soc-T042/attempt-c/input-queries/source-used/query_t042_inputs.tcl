# Read the exact saved STA environment; never repair or write a design snapshot.
set ::env(_TCL_ENV_IN) $::env(T042_QUERY_ENV)
set ::env(SCRIPTS_DIR) $::env(T042_QUERY_SCRIPTS)
source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
set ::env(_CURRENT_CORNER_NAME) $::env(T042_QUERY_CORNER)
set ::env(_CURRENT_CORNER_LIBS) $::env(T042_QUERY_LIBS)
set ::env(_CURRENT_CORNER_NETLISTS) {}
set ::env(_CURRENT_SPEF_BY_CORNER) $::env(T042_QUERY_SPEF)
set ::env(_SDC_IN) $::env(T042_QUERY_SDC)
set_cmd_units -time ns -capacitance pF -current mA -voltage V -resistance kOhm -distance um
set sta_report_default_digits 9
read_timing_info
read_spefs
set corner [lindex [sta::corners] 0]
sta::set_cmd_corner $corner
puts "T042 READ-ONLY QUERY: [$corner name]"
puts "T042 WORST RESETN HOLD"
report_checks -from [get_ports resetn] -path_delay min -sort_by_slack -group_count 1 -fields {slew cap input nets fanout} -format full_clock_expanded -corner [$corner name]
puts "T042 WORST INPUT HOLD"
report_checks -from [all_inputs] -path_delay min -sort_by_slack -group_count 1 -fields {slew cap input nets fanout} -format full_clock_expanded -corner [$corner name]
puts "T042 CLOCK LATENCY"
report_clock_latency
puts "T042 READ-ONLY QUERY COMPLETE"
