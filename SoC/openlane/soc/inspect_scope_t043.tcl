# Read-only name/guide inspection. No protection flags or topology are changed.
read_db /work/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.odb
set missing 0
set power 0
set total 0
foreach n [[ord::get_db_block] getNets] {
    incr total
    set name [string map {\\ {}} [$n getName]]
    set objects [get_nets -quiet [list $name]]
    if {[$n getSigType] in {POWER GROUND}} {incr power}
    if {[llength $objects] != 1} {
        incr missing
        puts "T043 UNRESOLVED [$n getSigType] {$name}"
    }
}
puts "T043 READONLY SCOPE COMPLETE NETS $total POWER_GROUND $power UNRESOLVED $missing"
