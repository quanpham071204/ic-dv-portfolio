// Cycle model of the sky130 OpenRAM macro sky130_sram_2kbyte_1rw1r_32x512_8
// for Verilator. Simulation only; the layout uses the real macro from the PDK.
//
// It follows the vendor model (sky130_sram_macros/verilog in the PDK):
// inputs registered on the rising edge, write and read on the falling edge.
// The vendor model drives dout0 to X a short hold time after each rising
// edge, using # delays that Verilator does not run. This model instead puts
// a marker value on dout0 at the falling edge of every cycle without a read
// (including writes), so a design that uses dout0 outside the cycle right
// after its read sees wrong data in simulation. Capturing dout0 on the
// rising edge right after the read is valid, as on silicon.
module sky130_sram_2kbyte_1rw1r_32x512_8 (
    input  logic        clk0,
    input  logic        csb0,
    input  logic        web0,
    input  logic [3:0]  wmask0,
    input  logic [8:0]  addr0,
    input  logic [31:0] din0,
    output logic [31:0] dout0,
    input  logic        clk1,
    input  logic        csb1,
    input  logic [8:0]  addr1,
    output logic [31:0] dout1
);

    localparam logic [31:0] INVALID = 32'hBAD0_BAD0;

    logic [31:0] mem [0:511] /* verilator public */;

    logic        csb0_reg;
    logic        web0_reg;
    logic [3:0]  wmask0_reg;
    logic [8:0]  addr0_reg;
    logic [31:0] din0_reg;

    always_ff @(posedge clk0) begin
        csb0_reg   <= csb0;
        web0_reg   <= web0;
        wmask0_reg <= wmask0;
        addr0_reg  <= addr0;
        din0_reg   <= din0;
    end

    always_ff @(negedge clk0) begin
        if (!csb0_reg && !web0_reg) begin
            if (wmask0_reg[0]) mem[addr0_reg][7:0]   <= din0_reg[7:0];
            if (wmask0_reg[1]) mem[addr0_reg][15:8]  <= din0_reg[15:8];
            if (wmask0_reg[2]) mem[addr0_reg][23:16] <= din0_reg[23:16];
            if (wmask0_reg[3]) mem[addr0_reg][31:24] <= din0_reg[31:24];
        end
        if (!csb0_reg && web0_reg) dout0 <= mem[addr0_reg];
        else                       dout0 <= INVALID;
    end

    // Port 1 is not used by soc_sram_bank; it is modelled as always invalid.
    assign dout1 = INVALID;

    logic unused;
    assign unused = &{1'b0, clk1, csb1, addr1};

endmodule
