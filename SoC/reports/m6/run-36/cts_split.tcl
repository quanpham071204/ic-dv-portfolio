# Clock buffer cloning after clock tree synthesis (M6 run 21 onwards).
#
# TritonCTS stops splitting the H-tree when a region has at most 15 sinks,
# a limit this OpenROAD version does not expose. In run 19 that left four
# level-3 clock buffers driving 11-15 leaf buffers against a fanout limit
# of 10. This proc clones such a buffer: the clone has the same cell and the
# same input net, so every leaf keeps the same number of buffers on its
# clock path, and it takes the half of the loads on one side of the split.
#
# Sourced by cts.tcl (overlay in openlane/nna/cts.tcl) right after
# clock_tree_synthesis; detailed placement legalizes the clones afterwards.
proc nna_split_clock_buffers {max_fanout} {
    set block [ord::get_db_block]
    set split_count 0
    foreach inst [$block getInsts] {
        set master [$inst getMaster]
        if {![string match "*clkbuf*" [$master getName]]} { continue }
        set out_iterm ""
        set in_iterm ""
        foreach iterm [$inst getITerms] {
            if {[$iterm isOutputSignal]} { set out_iterm $iterm }
            if {[$iterm isInputSignal]} { set in_iterm $iterm }
        }
        if {$out_iterm eq "" || $in_iterm eq ""} { continue }
        set out_net [$out_iterm getNet]
        set in_net [$in_iterm getNet]
        if {$out_net eq "NULL" || $in_net eq "NULL"} { continue }
        set sinks {}
        foreach iterm [$out_net getITerms] {
            if {[$iterm isInputSignal]} { lappend sinks $iterm }
        }
        set n [llength $sinks]
        if {$n <= $max_fanout} { continue }

        # Split along the axis with the larger spread of the sinks.
        set xs {}
        set ys {}
        foreach s $sinks {
            set box [[$s getInst] getBBox]
            lappend xs [expr {([$box xMin] + [$box xMax]) / 2}]
            lappend ys [expr {([$box yMin] + [$box yMax]) / 2}]
        }
        set sx [expr {[tcl::mathfunc::max {*}$xs] - [tcl::mathfunc::min {*}$xs]}]
        set sy [expr {[tcl::mathfunc::max {*}$ys] - [tcl::mathfunc::min {*}$ys]}]
        set keyed {}
        for {set i 0} {$i < $n} {incr i} {
            set k [expr {$sx >= $sy ? [lindex $xs $i] : [lindex $ys $i]}]
            lappend keyed [list $k $i]
        }
        set keyed [lsort -integer -index 0 $keyed]
        set half [expr {$n / 2}]
        set moved [lrange $keyed $half end]

        set name "[$inst getName]_clone"
        set clone [odb::dbInst_create $block $master $name]
        set clone_net [odb::dbNet_create $block "[$out_net getName]_clone"]
        $clone_net setSigType CLOCK
        foreach iterm [$clone getITerms] {
            if {[$iterm isInputSignal]} { $iterm connect $in_net }
            if {[$iterm isOutputSignal]} { $iterm connect $clone_net }
        }
        set cx 0
        set cy 0
        foreach pair $moved {
            set i [lindex $pair 1]
            set s [lindex $sinks $i]
            $s disconnect
            $s connect $clone_net
            set cx [expr {$cx + [lindex $xs $i]}]
            set cy [expr {$cy + [lindex $ys $i]}]
        }
        set m [llength $moved]
        $clone setLocation [expr {$cx / $m}] [expr {$cy / $m}]
        $clone setPlacementStatus PLACED
        puts "\[INFO\] nna_split_clock_buffers: [$inst getName] ($n loads) -> keeps $half, clone $name takes $m"
        incr split_count
    }
    global_connect
    puts "\[INFO\] nna_split_clock_buffers: $split_count buffer(s) cloned"
    return $split_count
}
