# Reconstruct exactly the saved d42 STA views and query through H1 driver pins.
set ::env(_TCL_ENV_IN) $::env(T042_QUERY_ENV)
set ::env(SCRIPTS_DIR) $::env(T042_QUERY_SCRIPTS)
source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
set ::env(_CURRENT_CORNER_NAME) $::env(T042_QUERY_CORNER)
set ::env(_CURRENT_CORNER_LIBS) $::env(T042_QUERY_LIBS)
set ::env(_CURRENT_CORNER_NETLISTS) {}
set ::env(_CURRENT_SPEF_BY_CORNER) $::env(T042_QUERY_SPEF)
set ::env(_SDC_IN) $::env(T042_QUERY_SDC)
set_cmd_units -time ns -capacitance pF -current mA -voltage V -resistance kOhm -distance um
set sta_report_default_digits 17
read_timing_info
read_spefs
set corner [lindex [sta::corners] 0]
sta::set_cmd_corner $corner
source /out/target-driver-pins.tcl
set pins {}
foreach pin [get_pins -hierarchical *] {
    set name [string map {\\ {}} [get_full_name $pin]]
    if {[dict exists $h1_driver_pins $name]} {lappend pins $pin}
}
if {[llength $pins] != 269} {error "H1 target pin count [llength $pins]"}
puts "H1_HOLD_QUERY corner=[$corner name] group_count=1 endpoint_path_count=1 through_count=269"
set paths [find_timing_paths -through $pins -path_delay min -sort_by_slack -group_count 1]
if {[llength $paths] != 1} {error "No target hold path"}
foreach path $paths {
    puts "H1_HOLD_SLACK_NS [format %.17g [get_property $path slack]]"
    puts "H1_HOLD_START [get_full_name [get_property $path startpoint]]"
    puts "H1_HOLD_END [get_full_name [get_property $path endpoint]]"
}
puts "H1_HOLD_TARGET_REPORT"
report_checks -through $pins -path_delay min -sort_by_slack -group_count 1 -fields {slew cap input nets fanout} -format full_clock_expanded -digits 17
puts "H1_HOLD_INPUT_REPORT"
report_checks -from [all_inputs] -path_delay min -sort_by_slack -group_count 1 -fields {slew cap input nets fanout} -format full_clock_expanded -digits 17
puts "H1_HOLD_RESET_REPORT"
report_checks -from [get_ports resetn] -path_delay min -sort_by_slack -group_count 1 -fields {slew cap input nets fanout} -format full_clock_expanded -digits 17
puts "H1_HOLD_CHIP_REPORT"
report_checks -path_delay min -sort_by_slack -group_count 1 -fields {slew cap input nets fanout} -format full_clock_expanded -digits 17
puts "H1_CLOCK_LATENCY"
report_clock_latency
puts "H1_HOLD_QUERY_COMPLETE"
