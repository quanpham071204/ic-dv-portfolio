# Public repair_design only. No nested incremental tracking around the resizer.
source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
source $::env(SCRIPTS_DIR)/openroad/common/resizer.tcl
load_rsz_corners
read_current_odb
set_propagated_clock [all_clocks]
set_thread_count 4
source $::env(SCRIPTS_DIR)/openroad/common/set_rc.tcl
source $::env(SCRIPTS_DIR)/openroad/common/dpl_cell_pad.tcl
source $::env(SCRIPTS_DIR)/openroad/common/set_routing_layers.tcl
source $::env(SCRIPTS_DIR)/openroad/common/set_layer_adjustments.tcl
set_macro_extension $::env(GRT_MACRO_EXTENSION)
source $::env(T043_TARGET_FILE)

proc t043_decode {name} {return [string map {\\ {}} $name]}
proc t043_topology {} {
    set result [dict create]
    foreach n [[ord::get_db_block] getNets] {
        if {[$n getSigType] in {POWER GROUND}} {continue}
        set terms {}
        foreach t [$n getITerms] {
            set i [$t getInst]
            lappend terms [list [$i getName] [[$t getMTerm] getName] [[$i getMaster] getName] [$i getLocation]]
        }
        foreach t [$n getBTerms] {lappend terms [list PORT [$t getName]]}
        dict set result [t043_decode [$n getName]] [lsort $terms]
    }
    return $result
}
proc t043_audit {label before targets} {
    set after [t043_topology]
    set f [open $::env(STEP_DIR)/changed-$label.tsv w]
    puts $f "net\ttarget\tbefore\tafter"
    set outside 0
    set changed 0
    dict for {name signature} $before {
        set current [expr {[dict exists $after $name] ? [dict get $after $name] : {MISSING}}]
        if {$current ne $signature} {
            set target [dict exists $targets $name]
            puts $f "$name\t$target\t$signature\t$current"
            incr changed
            if {!$target} {incr outside}
        }
    }
    close $f
    puts "T043 CHANGED $label $changed OUTSIDE_TARGET $outside"
    return $outside
}

set target_set [dict create]
foreach name $t043_target_names {dict set target_set $name 1}
set restore {}
set matched 0
foreach n [[ord::get_db_block] getNets] {
    set name [t043_decode [$n getName]]
    if {[dict exists $target_set $name]} {
        if {[$n getSigType] in {CLOCK POWER GROUND} || [$n isDoNotTouch]} {error "Invalid T043 target $name"}
        incr matched
    } elseif {![$n isDoNotTouch]} {
        set objects [get_nets -quiet [list $name]]
        if {[llength $objects] != 1} {error "Cannot protect exact net $name"}
        set_dont_touch $objects
        if {![$n isDoNotTouch]} {error "Protection did not reach DB net $name"}
        lappend restore $name
    }
}
if {$matched != [llength $t043_target_names]} {error "T043 target mismatch $matched"}
puts "T043 TARGETS $matched PROTECTED [llength $restore]"
set guide_count 0
foreach n [[ord::get_db_block] getNets] {
    if {[dict exists $target_set [t043_decode [$n getName]]]} {
        incr guide_count [llength [$n getGuides]]
    }
}
if {$guide_count == 0} {error "Snapshot has no persisted target guides"}
puts "T043 INPUT_TARGET_GUIDES $guide_count"
read_spef -corner $::env(DEFAULT_CORNER) $::env(_T043_SPEF)
puts "T043 FRESH BASELINE SPEF $::env(_T043_SPEF)"
report_parasitic_annotation
set before [t043_topology]
write_db $::env(STEP_DIR)/before-repair.odb
# estimate_parasitics calls have_routes, which loads the persisted DB guides and
# initializes the global-router grid/netlist. The resizer owns tracking here.
estimate_parasitics -global_routing
puts "T043 REPAIR_BEGIN SOURCE global_routing ROUNDS 1"
repair_design -verbose -max_wire_length 0 \
    -slew_margin $::env(T043_SLEW_MARGIN) -cap_margin $::env(T043_CAP_MARGIN)
puts "T043 REPAIR_END"
write_db $::env(STEP_DIR)/after-repair.odb
set outside_repair [t043_audit repair $before $target_set]
# The resizer has ended its own tracker before this separate placement tracker.
global_route -start_incremental
detailed_placement
check_placement -verbose
global_route -end_incremental
write_db $::env(STEP_DIR)/after-placement.odb
set outside_place [t043_audit placement $before $target_set]
set min_layer $::env(RT_MIN_LAYER)
set max_layer $::env(RT_MAX_LAYER)
if {[info exists ::env(DRT_MIN_LAYER)]} {set min_layer $::env(DRT_MIN_LAYER)}
if {[info exists ::env(DRT_MAX_LAYER)]} {set max_layer $::env(DRT_MAX_LAYER)}
detailed_route -bottom_routing_layer $min_layer -top_routing_layer $max_layer \
    -output_drc $::env(STEP_DIR)/electrical.drc -droute_end_iter $::env(DRT_OPT_ITERS) \
    -or_seed 42 -verbose 1
write_db $::env(STEP_DIR)/after-electrical-reroute.odb
foreach name $restore {unset_dont_touch [get_nets -quiet [list $name]]}
puts "T043 PROTECTION_RESTORED [llength $restore]"
puts "T043 ELECTRICAL COMPLETE OUTSIDE_REPAIR $outside_repair OUTSIDE_PLACE $outside_place"
write_views
