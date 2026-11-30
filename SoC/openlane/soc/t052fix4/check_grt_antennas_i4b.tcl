# Auxiliary GRT-level antenna measurement. Keep routing and checking in one
# OpenROAD process: the insertion ODB does not restore the global router state.
# Never write_views here. STA/clock use the separate incremental ECO replay.
source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
read_current_odb
set_propagated_clock [all_clocks]
source $::env(SCRIPTS_DIR)/openroad/common/grt.tcl

puts "%OL_CREATE_REPORT $::env(_ANTENNA_REPORT)"
check_antennas -verbose
puts "%OL_END_REPORT"
