# Vivado non-project OOC implementation; invoke from any working directory.
# vivado -mode batch -source fpga/run_ooc.tcl -tclargs soc_top xc7a100tcsg324-1 reports/m6/fpga-soc
# Reports contain estimates for an unprogrammed FPGA, not board measurements.

proc write_text {path text} {
    set f [open $path w]
    puts $f $text
    close $f
}

proc main {args} {
    set soc [file dirname [file dirname [file normalize [info script]]]]
    set top [lindex $args 0]
    if {$top eq ""} {set top soc_top}
    if {$top ni {nna soc_top}} {error "top must be nna or soc_top"}
    set part [lindex $args 1]
    if {$part eq ""} {set part xc7a100tcsg324-1}
    set out [lindex $args 2]
    if {$out eq ""} {set out [file join $soc reports m6 fpga-$top]}
    set out [file normalize $out]
    if {[file exists [file join $out summary.tsv]]} {
        error "Existing summary in $out; choose a fresh output directory"
    }
    file mkdir $out
    if {[llength [get_parts -quiet $part]] != 1} {
        error "Part $part is not installed or is ambiguous"
    }
    set_param general.maxThreads 4
    create_project -in_memory -part $part
    set sources [list rtl/nna.sv rtl/nna_regs.sv rtl/nna_engine.sv]
    if {$top eq "soc_top"} {
        set sources [concat $sources [list \
            rtl/soc/soc_top.sv rtl/soc/soc_ram.sv \
            rtl/soc/soc_tensor_mux.sv rtl/soc/soc_apb_bridge.sv \
            rtl/soc/soc_uart_tx.sv rtl/third_party/picorv32.v]]
    }
    foreach src $sources {read_verilog -sv [file join $soc $src]}
    set period 20.0
    # These assumptions constrain all top-level interfaces; no board or pins.
    set constraints [file join $out input.xdc]
    write_text $constraints {
create_clock -name clk -period 20.0 [get_ports clk]
set_property HD.CLK_SRC BUFGCTRL_X0Y0 [get_ports clk]
set_clock_uncertainty 0.1 [get_clocks clk]
set_input_delay -clock clk -max 4.0 [get_ports -filter {DIRECTION == IN && NAME != clk}]
set_input_delay -clock clk -min 0.0 [get_ports -filter {DIRECTION == IN && NAME != clk}]
set_output_delay -clock clk -max 4.0 [all_outputs]
set_output_delay -clock clk -min 0.0 [all_outputs]
}
    read_xdc $constraints
    synth_design -top $top -part $part -mode out_of_context -flatten_hierarchy rebuilt
    if {[llength [get_sites -quiet BUFGCTRL_X0Y0]] != 1} {
        error "Assumed OOC clock source BUFGCTRL_X0Y0 is not present on $part"
    }
    report_utilization -hierarchical -file [file join $out utilization-synth.rpt]
    report_timing_summary -delay_type min_max -report_unconstrained \
        -file [file join $out timing-synth.rpt]
    write_checkpoint -force [file join $out synthesized.dcp]
    opt_design
    place_design
    phys_opt_design
    route_design
    write_checkpoint -force [file join $out routed.dcp]
    report_utilization -file [file join $out utilization-route.rpt]
    report_utilization -hierarchical -file [file join $out utilization-route-hier.rpt]
    report_timing_summary -delay_type min_max -report_unconstrained \
        -file [file join $out timing-route.rpt]
    report_route_status -file [file join $out route-status.rpt]
    set coverage [check_timing -verbose -return_string]
    write_text [file join $out check-timing.rpt] $coverage
    report_drc -file [file join $out drc.rpt]
    report_clocks -file [file join $out clocks.rpt]

    # A Tcl command returning normally does not certify completed routing or STA.
    set bad_nets [get_nets -hier -filter {ROUTE_STATUS == UNROUTED || ROUTE_STATUS == PARTIAL || ROUTE_STATUS == UNPLACED || ROUTE_STATUS == ANTENNAS || ROUTE_STATUS == NODRIVER}]
    set errors [get_drc_violations -quiet -filter {SEVERITY == Error}]
    set setup_paths [get_timing_paths -setup -max_paths 1 -sort_by slack]
    set hold_paths [get_timing_paths -hold -max_paths 1 -sort_by slack]
    set problems {}
    set coverage_rows {}
    foreach kind {no_clock constant_clock pulse_width_clock unconstrained_internal_endpoints no_input_delay no_output_delay multiple_clock generated_clocks loops partial_input_delay partial_output_delay latch_loops} {
        set pattern [format {checking\s+%s\s*\(([0-9]+)\)} $kind]
        if {![regexp -nocase -- $pattern $coverage -> count]} {
            lappend problems "coverage_unknown_$kind"
            lappend coverage_rows "coverage_$kind\tunknown"
        } else {
            lappend coverage_rows "coverage_$kind\t$count"
            if {$count != 0} {lappend problems "coverage_$kind"}
        }
    }
    set setup "unknown"
    set hold "unknown"
    set estimate "unknown"
    if {[llength $setup_paths] == 0} {
        lappend problems "no_setup_path"
    } else {
        set setup [get_property SLACK [lindex $setup_paths 0]]
        if {![string is double -strict $setup]} {
            lappend problems "invalid_setup_slack"
        } else {
            if {$setup < 0} {lappend problems "negative_setup_slack"}
            if {$period - $setup > 0} {set estimate [expr {1000.0/($period-$setup)}]}
        }
    }
    if {[llength $hold_paths] == 0} {
        lappend problems "no_hold_path"
    } else {
        set hold [get_property SLACK [lindex $hold_paths 0]]
        if {![string is double -strict $hold]} {
            lappend problems "invalid_hold_slack"
        } elseif {$hold < 0} {lappend problems "negative_hold_slack"}
    }
    if {[llength $bad_nets]} {lappend problems "incomplete_or_invalid_routing"}
    if {[llength $errors]} {lappend problems "drc_errors"}
    set status [expr {[llength $problems] ? "FAIL" : "PASS"}]
    set rows [list \
        "metric\tvalue" "status\t$status" "top\t$top" "part\t$part" \
        "vivado_version\t[version -short]" "period_ns\t$period" \
        "ooc_clock_source\tBUFGCTRL_X0Y0" \
        "input_max_delay_ns\t4.0" "input_min_delay_ns\t0.0" \
        "output_max_delay_ns\t4.0" "output_min_delay_ns\t0.0" \
        "clock_uncertainty_ns\t0.1" "setup_wns_ns\t$setup" \
        "hold_whs_ns\t$hold" "sta_fmax_estimate_mhz\t$estimate" \
        "fmax_method\t1000/(20-worst_setup_slack_ns); fixed IO delays; not a sweep" \
        "bad_route_net_count\t[llength $bad_nets]" \
        "drc_error_count\t[llength $errors]" "problems\t[join $problems ,]"]
    set rows [concat $rows $coverage_rows]
    foreach {key pattern} {lut_primitive_count LUT* ff_primitive_count FD* bram36_count RAMB36* bram18_count RAMB18* dsp_count DSP48*} {
        set count [llength [get_cells -hier -filter "IS_PRIMITIVE == 1 && REF_NAME =~ $pattern"]]
        lappend rows "$key\t$count"
    }
    # Primitive histogram complements Vivado's authoritative resource report;
    # LUT primitive count alone excludes distributed RAM/SRL occupancy.
    set histogram [dict create]
    foreach cell [get_cells -hier -filter {IS_PRIMITIVE == 1}] {
        dict incr histogram [get_property REF_NAME $cell]
    }
    set histrows [list "primitive\tcount"]
    foreach ref [lsort [dict keys $histogram]] {lappend histrows "$ref\t[dict get $histogram $ref]"}
    write_text [file join $out primitive-counts.tsv] [join $histrows \n]
    write_text [file join $out summary.tsv] [join $rows \n]
    puts "RESULT: $status top=$top part=$part setup=$setup hold=$hold"
    if {[llength $problems]} {error "OOC checks failed: [join $problems ,]"}
}

if {[catch {main {*}$argv} message options]} {
    puts stderr "FAIL: $message"
    puts stderr [dict get $options -errorinfo]
    exit 1
}
exit 0
