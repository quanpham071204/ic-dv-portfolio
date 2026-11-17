set ::env(RSZ_CORNER_0) "nom_tt_025C_1v80 /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_sram_macros/lib/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib"
set ::env(RSZ_CORNER_1) "nom_ss_100C_1v60 /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__ss_100C_1v60.lib /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_sram_macros/lib/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib"
set ::env(RSZ_CORNER_2) "nom_ff_n40C_1v95 /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__ff_n40C_1v95.lib /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_sram_macros/lib/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib"
set ::env(STEP_ID) SoC.T043RepairElectrical
set ::env(TECH_LEF) /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/techlef/sky130_fd_sc_hd__nom.tlef
set ::env(MACRO_LEFS) /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_sram_macros/lef/sky130_sram_2kbyte_1rw1r_32x512_8.lef
set ::env(STD_CELL_LIBRARY) sky130_fd_sc_hd
set ::env(VDD_PIN) VPWR
set ::env(VDD_PIN_VOLTAGE) 1.80
set ::env(GND_PIN) VGND
set ::env(TECH_LEFS) "\"nom_*\" /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/techlef/sky130_fd_sc_hd__nom.tlef \"min_*\" /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/techlef/sky130_fd_sc_hd__min.tlef \"max_*\" /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/techlef/sky130_fd_sc_hd__max.tlef"
set ::env(GPIO_PADS_LEF) "/pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_io/lef/sky130_fd_io.lef /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_io/lef/sky130_ef_io.lef"
set ::env(GPIO_PADS_LEF_CORE_SIDE) "/pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.tech/openlane/custom_cells/lef/sky130_fd_io_core.lef /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.tech/openlane/custom_cells/lef/sky130_ef_io_core.lef"
set ::env(GPIO_PADS_VERILOG) /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_io/verilog/sky130_ef_io.v
set ::env(GPIO_PAD_CELLS) "\"sky130_fd_io*\" \"sky130_ef_io*\""
set ::env(PRIMARY_GDSII_STREAMOUT_TOOL) klayout
set ::env(DEFAULT_CORNER) nom_tt_025C_1v80
set ::env(STA_CORNERS) "nom_tt_025C_1v80 nom_ss_100C_1v60 nom_ff_n40C_1v95 min_tt_025C_1v80 min_ss_100C_1v60 min_ff_n40C_1v95 max_tt_025C_1v80 max_ss_100C_1v60 max_ff_n40C_1v95"
set ::env(FP_TRACKS_INFO) /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.tech/openlane/sky130_fd_sc_hd/tracks.info
set ::env(FP_TAPCELL_DIST) 13
set ::env(FP_IO_HLAYER) met3
set ::env(FP_IO_VLAYER) met2
set ::env(RT_MIN_LAYER) met1
set ::env(RT_MAX_LAYER) met5
set ::env(SCL_GROUND_PINS) "VGND VNB"
set ::env(SCL_POWER_PINS) "VPWR VPB"
set ::env(TRISTATE_CELLS) "\"sky130_fd_sc_hd__ebuf*\""
set ::env(FILL_CELL) "\"sky130_fd_sc_hd__fill*\""
set ::env(DECAP_CELL) "sky130_ef_sc_hd__decap_12 sky130_fd_sc_hd__decap_8 sky130_fd_sc_hd__decap_6 sky130_fd_sc_hd__decap_4 sky130_fd_sc_hd__decap_3"
set ::env(LIB) "\"*_tt_025C_1v80\" /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib \"*_ss_100C_1v60\" /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__ss_100C_1v60.lib \"*_ff_n40C_1v95\" /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__ff_n40C_1v95.lib"
set ::env(CELL_LEFS) "/pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/lef/sky130_fd_sc_hd.lef /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/lef/sky130_ef_sc_hd.lef"
set ::env(CELL_GDS) /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/gds/sky130_fd_sc_hd.gds
set ::env(CELL_VERILOG_MODELS) "/pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/verilog/primitives.v /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/verilog/sky130_fd_sc_hd.v"
set ::env(CELL_BB_VERILOG_MODELS) "/pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/verilog/sky130_fd_sc_hd__blackbox.v /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/verilog/sky130_fd_sc_hd__blackbox_pp.v"
set ::env(CELL_SPICE_MODELS) "/pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/spice/sky130_ef_sc_hd__decap_12.spice /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/spice/sky130_ef_sc_hd__fill_12.spice /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/spice/sky130_ef_sc_hd__fill_4.spice /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/spice/sky130_ef_sc_hd__fill_8.spice /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/spice/sky130_fd_sc_hd.spice"
set ::env(SYNTH_EXCLUDED_CELL_FILE) /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.tech/openlane/sky130_fd_sc_hd/no_synth.cells
set ::env(PNR_EXCLUDED_CELL_FILE) /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.tech/openlane/sky130_fd_sc_hd/drc_exclude.cells
set ::env(OUTPUT_CAP_LOAD) 33.442
set ::env(MAX_FANOUT_CONSTRAINT) 10
set ::env(MAX_TRANSITION_CONSTRAINT) 0.75
set ::env(MAX_CAPACITANCE_CONSTRAINT) 0.2
set ::env(CLOCK_UNCERTAINTY_CONSTRAINT) 0.25
set ::env(CLOCK_TRANSITION_CONSTRAINT) 0.1499999999999999944488848768742172978818416595458984375
set ::env(TIME_DERATING_CONSTRAINT) 5
set ::env(IO_DELAY_CONSTRAINT) 20
set ::env(SYNTH_DRIVING_CELL) sky130_fd_sc_hd__inv_2/Y
set ::env(SYNTH_TIEHI_CELL) sky130_fd_sc_hd__conb_1/HI
set ::env(SYNTH_TIELO_CELL) sky130_fd_sc_hd__conb_1/LO
set ::env(SYNTH_BUFFER_CELL) sky130_fd_sc_hd__buf_2/A/X
set ::env(WELLTAP_CELL) sky130_fd_sc_hd__tapvpwrvgnd_1
set ::env(ENDCAP_CELL) sky130_fd_sc_hd__decap_3
set ::env(PLACE_SITE) unithd
set ::env(CELL_PAD_EXCLUDE) "\"sky130_fd_sc_hd__tap*\" \"sky130_fd_sc_hd__decap*\" \"sky130_ef_sc_hd__decap*\" \"sky130_fd_sc_hd__fill*\""
set ::env(DIODE_CELL) sky130_fd_sc_hd__diode_2/DIODE
set ::env(DESIGN_NAME) soc_top
set ::env(CLOCK_PERIOD) 40
set ::env(CLOCK_PORT) clk
set ::env(DIE_AREA) "0 0 3300 3100"
set ::env(MACROS) "sky130_sram_2kbyte_1rw1r_32x512_8 \"gds /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_sram_macros/gds/sky130_sram_2kbyte_1rw1r_32x512_8.gds lef /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_sram_macros/lef/sky130_sram_2kbyte_1rw1r_32x512_8.lef instances \\\"\\\\\\\"g_cpu_sram.u_cpu_ram.g_bank\\\\\\\\\\\\\\\[0].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"119.6 119.68\\\\\\\\\\\\\\\" orientation FS\\\\\\\" \\\\\\\"g_cpu_sram.u_cpu_ram.g_bank\\\\\\\\\\\\\\\[1].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"899.76 119.68\\\\\\\\\\\\\\\" orientation FS\\\\\\\" \\\\\\\"g_cpu_sram.u_cpu_ram.g_bank\\\\\\\\\\\\\\\[2].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"1679.92 119.68\\\\\\\\\\\\\\\" orientation FS\\\\\\\" \\\\\\\"g_cpu_sram.u_cpu_ram.g_bank\\\\\\\\\\\\\\\[3].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"2460.08 119.68\\\\\\\\\\\\\\\" orientation FS\\\\\\\" \\\\\\\"g_cpu_sram.u_cpu_ram.g_bank\\\\\\\\\\\\\\\[4].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"119.6 677.28\\\\\\\\\\\\\\\" orientation FS\\\\\\\" \\\\\\\"g_cpu_sram.u_cpu_ram.g_bank\\\\\\\\\\\\\\\[5].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"899.76 677.28\\\\\\\\\\\\\\\" orientation FS\\\\\\\" \\\\\\\"g_cpu_sram.u_cpu_ram.g_bank\\\\\\\\\\\\\\\[6].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"1679.92 677.28\\\\\\\\\\\\\\\" orientation FS\\\\\\\" \\\\\\\"g_cpu_sram.u_cpu_ram.g_bank\\\\\\\\\\\\\\\[7].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"2460.08 677.28\\\\\\\\\\\\\\\" orientation FS\\\\\\\" \\\\\\\"g_tensor_sram.u_tensor_ram.g_bank\\\\\\\\\\\\\\\[0].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"119.6 2559.52\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"g_tensor_sram.u_tensor_ram.g_bank\\\\\\\\\\\\\\\[1].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"899.76 2559.52\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"g_tensor_sram.u_tensor_ram.g_bank\\\\\\\\\\\\\\\[2].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"1679.92 2559.52\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"g_tensor_sram.u_tensor_ram.g_bank\\\\\\\\\\\\\\\[3].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"2460.08 2559.52\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"g_tensor_sram.u_tensor_ram.g_bank\\\\\\\\\\\\\\\[4].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"119.6 2001.92\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"g_tensor_sram.u_tensor_ram.g_bank\\\\\\\\\\\\\\\[5].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"899.76 2001.92\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"g_tensor_sram.u_tensor_ram.g_bank\\\\\\\\\\\\\\\[6].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"1679.92 2001.92\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"g_tensor_sram.u_tensor_ram.g_bank\\\\\\\\\\\\\\\[7].u_macro\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"2460.08 2001.92\\\\\\\\\\\\\\\" orientation N\\\\\\\"\\\" vh /work/openlane/soc/sram_blackbox.v nl \\\"\\\" pnl \\\"\\\" spef \\\"\\\" lib \\\"\\\\\\\"*\\\\\\\" /pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_sram_macros/lib/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib\\\" spice \\\"\\\" sdf \\\"\\\" json_h None\""
set ::env(FALLBACK_SDC_FILE) /nix/store/ss2cw3sxbrwwx9jl0rrppbw4kgcmgi2n-python3-3.11.9-env/lib/python3.11/site-packages/openlane/scripts/base.sdc
set ::env(PDN_CONNECT_MACROS_TO_GRID) 1
set ::env(PDN_MACRO_CONNECTIONS) "\"g_.*u_macro VPWR VGND vccd1 vssd1\""
set ::env(PDN_ENABLE_GLOBAL_CONNECTIONS) 1
set ::env(GRT_ADJUSTMENT) 0.299999999999999988897769753748434595763683319091796875
set ::env(GRT_MACRO_EXTENSION) 0
set ::env(GRT_LAYER_ADJUSTMENTS) "0.99 0 0 0 0 0"
set ::env(GRT_ALLOW_CONGESTION) 0
set ::env(GRT_ANTENNA_ITERS) 8
set ::env(GRT_OVERFLOW_ITERS) 50
set ::env(GRT_ANTENNA_MARGIN) 10
set ::env(PL_OPTIMIZE_MIRRORING) 1
set ::env(PL_MAX_DISPLACEMENT_X) 500
set ::env(PL_MAX_DISPLACEMENT_Y) 100
set ::env(DPL_CELL_PADDING) 0
set ::env(RSZ_DONT_TOUCH_RX) "\$^"
set ::env(GRT_DESIGN_REPAIR_RUN_GRT) 1
set ::env(GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH) 300
set ::env(GRT_DESIGN_REPAIR_MAX_SLEW_PCT) 40
set ::env(GRT_DESIGN_REPAIR_MAX_CAP_PCT) 40
set ::env(DRT_OPT_ITERS) 64
set ::env(T043_TARGET_FILE) /work/reports/m6-l2/soc-T043/baseline/probe1-nets.tcl
set ::env(T043_SLEW_MARGIN) 40
set ::env(T043_CAP_MARGIN) 40
set ::env(T043_PLACEMENT_PARASITICS) 1
set ::env(CURRENT_ODB) /work/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.odb
set ::env(SAVE_ODB) /work/openlane/soc/runs/soc-T043-probe2/03-soc-t043repairelectrical/soc_top.odb
set ::env(SAVE_DEF) /work/openlane/soc/runs/soc-T043-probe2/03-soc-t043repairelectrical/soc_top.def
set ::env(SAVE_SDC) /work/openlane/soc/runs/soc-T043-probe2/03-soc-t043repairelectrical/soc_top.sdc
set ::env(SAVE_NETLIST) /work/openlane/soc/runs/soc-T043-probe2/03-soc-t043repairelectrical/soc_top.nl.v
set ::env(SAVE_POWERED_NETLIST) /work/openlane/soc/runs/soc-T043-probe2/03-soc-t043repairelectrical/soc_top.pnl.v
