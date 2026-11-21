# Standalone Magic DRC; invoke the image's unchanged DRC Tcl, not a flow.
set ::env(MAGIC_DRC_USE_GDS) 1
set ::env(CURRENT_GDS) /input/56-klayout-streamout/soc_top.gds
set ::env(STEP_DIR) /out
set ::env(DESIGN_NAME) soc_top
puts stdout "T042_MAGIC_BEGIN [clock format [clock seconds] -format {%Y-%m-%dT%H:%M:%S%z}]"
flush stdout
if {[catch {source /out/reference-drc.tcl} err]} {
    puts stderr "T042_MAGIC_ERROR $err"
    puts stderr $::errorInfo
    exit 1
}
