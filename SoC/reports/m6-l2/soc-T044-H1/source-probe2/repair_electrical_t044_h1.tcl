# One P2 context, one repair, one bounded placement and no fallback routing.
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
source $::env(SCRIPTS_DIR)/openroad/common/set_power_nets.tcl
set_macro_extension $::env(GRT_MACRO_EXTENSION)
source /work/reports/m6-l2/soc-T043/baseline/probe1-nets.tcl
set h1_source /work/reports/m6-l2/soc-T044-H1/source-probe2
set h1_before /out/d42-manifest.json.gz
set h1_status [dict create]
set h1_inst_dt [dict create]
set h1_net_dt [dict create]
set h1_target [dict create]
foreach name $t043_target_names {dict set h1_target $name 1}

proc h1_decode {s} {return [string map {\\ {}} $s]}
proc h1_restore {} {
    global h1_status h1_inst_dt h1_net_dt
    foreach i [[ord::get_db_block] getInsts] {
        set name [$i getName]
        if {[dict exists $h1_status $name]} {
            $i setPlacementStatus [dict get $h1_status $name]
            $i setDoNotTouch [dict get $h1_inst_dt $name]
        }
    }
    foreach n [[ord::get_db_block] getNets] {
        if {[dict exists $h1_net_dt [$n getName]]} {
            $n setDoNotTouch [dict get $h1_net_dt [$n getName]]
        }
    }
}
proc h1_audit {label mode {seeds {}} {round_before {}} {antenna_round {}}} {
    global h1_source h1_before
    set path $::env(STEP_DIR)/$label
    write_db $path.odb
    set args [list openroad -exit -python $h1_source/audit_t044_h1.py $path.odb $path --before $h1_before --mode $mode --probe2]
    if {$seeds ne {}} {lappend args --seeds $seeds}
    if {$round_before ne {}} {lappend args --round-before $round_before}
    lappend args --antenna-diodes $::env(STEP_DIR)/antenna-diodes.json
    if {$label eq {locked}} {lappend args --initialize-antenna-diodes}
    if {$antenna_round ne {}} {lappend args --record-antenna-round $antenna_round}
    set log [open $path-audit.log w]
    set code [catch {exec {*}$args >@ $log 2>@ $log} why]
    close $log
    if {$code} {error "H1_GATE_FAIL $label: $why"}
    puts "H1_GATE_PASS $label"
}
proc h1_require_antenna_seeds {} {
    # P2.2 decision: antenna diodes need no seed; buffer seeds stay required.
    if {![file isfile $::env(STEP_DIR)/repair.json.gz]} {error "Missing repair_design buffer seeds"}
    if {![file isfile $::env(STEP_DIR)/antenna-diodes.json]} {error "Missing antenna diode ledger"}
    puts "delta diode: không kiểm, đã miễn theo quyết định"
}
proc h1_check_antenna {label} {
    puts "%OL_CREATE_REPORT antenna-$label.rpt"
    set count [check_antennas -verbose]
    puts "%OL_END_REPORT"
    if {![string is integer -strict $count] || $count < 0} {error "Invalid antenna count $count"}
    puts "H1_ANTENNA $label $count"
    return $count
}
proc h1_route {label} {
    set min_layer $::env(RT_MIN_LAYER)
    set max_layer $::env(RT_MAX_LAYER)
    if {[info exists ::env(DRT_MIN_LAYER)]} {set min_layer $::env(DRT_MIN_LAYER)}
    if {[info exists ::env(DRT_MAX_LAYER)]} {set max_layer $::env(DRT_MAX_LAYER)}
    puts "H1_DRT_BEGIN $label"
    detailed_route -bottom_routing_layer $min_layer -top_routing_layer $max_layer \
        -output_drc $::env(STEP_DIR)/$label.drc -droute_end_iter $::env(DRT_OPT_ITERS) \
        -or_seed 42 -verbose 1
    puts "H1_DRT_END $label"
}

set matched 0
set driver_set [dict create]
foreach i [[ord::get_db_block] getInsts] {
    set name [$i getName]
    set status [$i getPlacementStatus]
    if {$status ni {PLACED FIRM LOCKED}} {error "Unexpected original status $name $status"}
    dict set h1_status $name $status
    dict set h1_inst_dt $name [$i isDoNotTouch]
}
foreach n [[ord::get_db_block] getNets] {
    dict set h1_net_dt [$n getName] [$n isDoNotTouch]
    if {[dict exists $h1_target [h1_decode [$n getName]]]} {
        if {[$n getSigType] ne {SIGNAL} || [$n isDoNotTouch] || [llength [$n getBTerms]]} {error "Invalid target [$n getName]"}
        set drivers {}
        foreach t [$n getITerms] {if {[$t getIoType] eq {OUTPUT}} {lappend drivers [$t getInst]}}
        if {[llength $drivers] != 1} {error "Target lacks unique driver [$n getName]"}
        dict set driver_set [[lindex $drivers 0] getName] 1
        incr matched
    }
}
if {$matched != 269 || [dict size $driver_set] != 269} {error "Target graph mismatch"}

# Treat every error as terminal. A diagnostic restore never creates success.
set result [catch {
    foreach i [[ord::get_db_block] getInsts] {
        if {[$i getPlacementStatus] eq {PLACED}} {$i setPlacementStatus FIRM}
        if {[dict exists $driver_set [$i getName]]} {$i setDoNotTouch true}
    }
    foreach n [[ord::get_db_block] getNets] {
        if {[$n getSigType] ni {POWER GROUND} && ![dict exists $h1_target [h1_decode [$n getName]]]} {
            $n setDoNotTouch true
        }
    }
    h1_audit locked init
    if {[h1_check_antenna baseline] != 0} {error "d42 is not antenna-clean"}
    set diode [lindex [split $::env(DIODE_CELL) /] 0]
    puts "H1_INIT_BEGIN P2 ONE_CALL"
    repair_antennas $diode -iterations 1 -ratio_margin 0
    puts "H1_INIT_END"
    h1_audit init init

    global_route -start_incremental -allow_congestion
    estimate_parasitics -placement
    # Use synchronous public report redirection. Do not race OpenLane's
    # asynchronous stdout report collector before the annotation gate.
    set annotation $::env(STEP_DIR)/annotation-after-estimate.rpt
    report_parasitic_annotation -report_unannotated > $annotation
    exec python3 $h1_source/check_annotation_t044_h1.py $annotation
    h1_audit before-repair repair
    puts "H1_REPAIR_BEGIN ONE_CALL MARGINS_40_40 LENGTH_0"
    repair_design -max_wire_length 0 -slew_margin 40 -cap_margin 40 -verbose
    puts "H1_REPAIR_END"
    set_global_connections
    h1_audit repair repair
    detailed_placement -max_displacement 225
    check_placement -verbose
    h1_audit placement placement $::env(STEP_DIR)/repair.json.gz
    global_route -end_incremental -allow_congestion -verbose
    set_global_connections
    h1_audit pre-drt pre-drt $::env(STEP_DIR)/repair.json.gz $::env(STEP_DIR)/before-repair.json.gz
    h1_route primary
    set_global_connections
    h1_audit post-drt post-drt $::env(STEP_DIR)/repair.json.gz
    set remaining [h1_check_antenna post-drt]
    for {set round 1} {$round <= 4 && $remaining > 0} {incr round} {
        # Keep all previously legalized new cells fixed in later repairs.
        foreach i [[ord::get_db_block] getInsts] {
            if {![dict exists $h1_status [$i getName]] && [$i getPlacementStatus] eq {PLACED}} {$i setPlacementStatus FIRM}
        }
        h1_audit antenna-before-$round antenna $::env(STEP_DIR)/repair.json.gz
        h1_require_antenna_seeds
        repair_antennas $diode -iterations 1 -ratio_margin 0
        check_placement -verbose
        set_global_connections
        h1_audit antenna-pre-drt-$round pre-drt $::env(STEP_DIR)/repair.json.gz $::env(STEP_DIR)/antenna-before-$round.json.gz $round
        h1_route antenna-$round
        check_placement -verbose
        set_global_connections
        h1_audit antenna-$round antenna $::env(STEP_DIR)/repair.json.gz
        set remaining [h1_check_antenna after-$round]
    }
    if {$remaining != 0} {error "H1 antenna budget exhausted: $remaining"}
    h1_audit antenna-final antenna $::env(STEP_DIR)/repair.json.gz
    h1_restore
    check_placement -verbose
    set_global_connections
    h1_audit restored restored $::env(STEP_DIR)/repair.json.gz
    puts "H1_TECHNICAL_SEQUENCE_COMPLETE"
    write_views
} reason options]
if {$result} {
    puts stderr "H1_TERMINAL_FAILURE $reason"
    write_db $::env(STEP_DIR)/failure.odb
    if {[catch {h1_restore; write_db $::env(STEP_DIR)/failure-status-restored.odb} restore_error]} {
        puts stderr "H1_DIAGNOSTIC_RESTORE_FAILED $restore_error"
    }
    return -options $options $reason
}
