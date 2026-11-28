
create_clock -name clk -period 20.0 [get_ports clk]
set_property HD.CLK_SRC BUFGCTRL_X0Y0 [get_ports clk]
set_clock_uncertainty 0.1 [get_clocks clk]
set_input_delay -clock clk -max 4.0 [get_ports -filter {DIRECTION == IN && NAME != clk}]
set_input_delay -clock clk -min 0.0 [get_ports -filter {DIRECTION == IN && NAME != clk}]
set_output_delay -clock clk -max 4.0 [all_outputs]
set_output_delay -clock clk -min 0.0 [all_outputs]

