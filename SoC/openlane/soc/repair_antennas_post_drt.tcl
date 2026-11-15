# OpenROAD edf00dff: repair_antennas accepts detailed wires, legalizes new
# diodes and updates guides for dirty nets. Re-enter DRT after each repair.
source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
read_current_odb
set_thread_count $::env(DRT_THREADS)
source $::env(SCRIPTS_DIR)/openroad/common/dpl_cell_pad.tcl
source $::env(SCRIPTS_DIR)/openroad/common/set_routing_layers.tcl
source $::env(SCRIPTS_DIR)/openroad/common/set_layer_adjustments.tcl
set_macro_extension $::env(GRT_MACRO_EXTENSION)

proc measured_antennas {label} {
    puts "%OL_CREATE_REPORT antenna-$label.rpt"
    set count [check_antennas -verbose]
    puts "%OL_END_REPORT"
    if {![string is integer -strict $count] || $count < 0} {
        error "Antenna checker did not return a valid violation count: $count"
    }
    puts "T040 antenna $label: $count violating nets"
    return $count
}

proc diode_count {} {
    set master [lindex [split $::env(DIODE_CELL) /] 0]
    set count 0
    foreach inst [[ord::get_db_block] getInsts] {
        if {[[$inst getMaster] getName] eq $master} {incr count}
    }
    return $count
}

set rounds $::env(POST_DRT_ANTENNA_ROUNDS)
set margin $::env(POST_DRT_ANTENNA_MARGIN)
if {$rounds < 1 || $margin < 0 || $margin >= 100} {
    error "Invalid post-DRT antenna rounds or margin"
}
set min_layer $::env(RT_MIN_LAYER)
set max_layer $::env(RT_MAX_LAYER)
if {[info exists ::env(DRT_MIN_LAYER)]} {set min_layer $::env(DRT_MIN_LAYER)}
if {[info exists ::env(DRT_MAX_LAYER)]} {set max_layer $::env(DRT_MAX_LAYER)}
set diode_master [lindex [split $::env(DIODE_CELL) /] 0]
puts "T040 diodes before: [diode_count]"
set remaining [measured_antennas before]
for {set round 1} {$round <= $rounds && $remaining > 0} {incr round} {
    # One repair per measurement: subsequent GRT iterations would use estimates
    # after dirty wires are removed, rather than freshly detailed routes.
    repair_antennas $diode_master -iterations 1 -ratio_margin $margin
    check_placement -verbose
    detailed_route \
        -bottom_routing_layer $min_layer \
        -top_routing_layer $max_layer \
        -output_drc $::env(STEP_DIR)/round-$round.drc \
        -droute_end_iter $::env(DRT_OPT_ITERS) \
        -or_seed 42 -verbose 1
    set remaining [measured_antennas after-$round]
    puts "T040 diodes after-$round: [diode_count]"
}
puts "T040 repair complete: $remaining violating nets"
# GRT's counter includes only the diodes added by this OpenROAD process.
# Publish the total from the database so the inherited metric stays meaningful.
utl::metric antenna_diodes_count [diode_count]
write_views
