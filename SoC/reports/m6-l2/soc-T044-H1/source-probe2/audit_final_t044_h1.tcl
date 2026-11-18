# Read-only final audit after filler insertion, before fresh final RCX.
source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
read_current_odb
source $::env(SCRIPTS_DIR)/openroad/common/set_power_nets.tcl
set_global_connections
check_placement -verbose
set path $::env(STEP_DIR)/final
write_db $path.odb
set seeds [glob -nocomplain /out/runs/soc-T044-H1-2/*-soc-t044h1repair/repair.json.gz]
if {[llength $seeds] != 1} {error "Missing unique H1 seed manifest"}
set diodes [glob -nocomplain /out/runs/soc-T044-H1-2/*-soc-t044h1repair/antenna-diodes.json]
if {[llength $diodes] != 1} {error "Missing unique antenna diode ledger"}
set log [open $path-audit.log w]
set result [catch {
    exec openroad -exit -python /work/reports/m6-l2/soc-T044-H1/source-probe2/audit_t044_h1.py \
        $path.odb $path --before /out/d42-manifest.json.gz --mode restored --probe2 \
        --seeds [lindex $seeds 0] --antenna-diodes [lindex $diodes 0] >@ $log 2>@ $log
} why]
close $log
if {$result} {error "H1_FINAL_AUDIT_FAIL $why"}
puts "H1_FINAL_AUDIT_PASS"
write_views
