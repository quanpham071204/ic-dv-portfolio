# Read the selected stage07 view; snapshot/hash/forest before fresh RCX.
source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
read_current_odb
exec openroad -exit -python /work/reports/m6-l2/soc-T045/source/audit_t045.py \
    $::env(CURRENT_ODB) /out/parent
puts "T045_PARENT_SNAPSHOT_COMPLETE"
