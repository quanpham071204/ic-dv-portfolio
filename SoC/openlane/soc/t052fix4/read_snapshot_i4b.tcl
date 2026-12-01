# Snapshot immediately after the exact OpenLane read_current_odb procedure.
source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
read_current_odb
set snapshot_file [open "$::env(STEP_DIR)/placement.tsv" w]
foreach inst [[ord::get_db_block] getInsts] {
    puts $snapshot_file [join [list [$inst getName] [[$inst getMaster] getName] \
        {*}[$inst getLocation] [$inst getOrient] [$inst getPlacementStatus] \
        [$inst isDoNotTouch]] "\t"]
}
close $snapshot_file
