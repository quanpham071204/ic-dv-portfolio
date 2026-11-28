# Read-only macro hold query with exactly the saved d42 STA views.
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
set macros [get_cells g_*u_macro]
if {[llength $macros] != 16} {error "Expected 16 macros"}
set paths [find_timing_paths -to [get_pins -of_objects $macros] -path_delay min -sort_by_slack -group_count 1]
if {[llength $paths] != 1} {error "No macro hold path"}
foreach path $paths {
 puts "H1_MACRO_SLACK_NS [format %.17g [get_property $path slack]]"
 puts "H1_MACRO_START [get_full_name [get_property $path startpoint]]"
 puts "H1_MACRO_END [get_full_name [get_property $path endpoint]]"
}
report_checks -to [get_pins -of_objects $macros] -path_delay min -sort_by_slack -group_count 1 -fields {slew cap input nets fanout} -format full_clock_expanded -digits 17
puts "H1_MACRO_QUERY_COMPLETE"
