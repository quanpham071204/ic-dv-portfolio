// RAM built from sky130 OpenRAM macros (sky130_sram_2kbyte_1rw1r_32x512_8,
// 512 words of 32 bits each), with the same ports and the same read timing
// as soc_ram. Used only for the M6 Level 2 layout of the whole SoC.
//
// Macro behaviour (vendor model in the PDK, sky130_sram_macros/verilog):
// inputs are registered on the rising edge of clk0; the write and the read
// happen on the following falling edge; dout0 is invalid shortly after every
// rising edge and is driven again only by a read. Read data is therefore
// available one cycle after the access, like soc_ram, but it is not held.
//
// soc_ram holds rdata until the next access, so this wrapper adds a hold
// register: in the cycle right after a read, rdata comes from the selected
// macro; in later cycles it comes from the register. After a write, soc_ram
// returns the old word while this wrapper keeps the last read word; no user
// of either RAM reads rdata after a write.
//
// Port 1 (read-only) of each macro is unused and held deselected.
module soc_sram_bank #(
    parameter int unsigned WORD_ADDR_BITS = 12   // 2**12 words = 16 KB
) (
    input  logic                      clk,
    input  logic                      en,
    input  logic [3:0]                wstrb,
    input  logic [WORD_ADDR_BITS-1:0] addr,     // word address
    input  logic [31:0]               wdata,
    output logic [31:0]               rdata
);

    localparam int unsigned MACRO_ADDR_BITS = 9;                       // 512 words
    localparam int unsigned BANK_BITS       = WORD_ADDR_BITS - MACRO_ADDR_BITS;
    localparam int unsigned NUM_BANKS       = 1 << BANK_BITS;

    // The bank select needs at least one bit; one macro alone is not used.
    if (WORD_ADDR_BITS <= MACRO_ADDR_BITS) begin : g_size_check
        $error("soc_sram_bank: WORD_ADDR_BITS must exceed 9 (one 2 KB macro)");
    end

    logic [BANK_BITS-1:0]       bank;
    logic [MACRO_ADDR_BITS-1:0] macro_addr;
    logic                       is_write;
    logic [31:0]                dout [NUM_BANKS];

    assign bank       = addr[WORD_ADDR_BITS-1:MACRO_ADDR_BITS];
    assign macro_addr = addr[MACRO_ADDR_BITS-1:0];
    assign is_write   = |wstrb;

    for (genvar i = 0; i < NUM_BANKS; i++) begin : g_bank
        logic        csb;
        logic [31:0] dout1_unused;
        assign csb = !(en && (bank == BANK_BITS'(i)));

        // Power pins (vccd1/vssd1) are left out: in the layout flow they are
        // connected to the power grid by PDN_MACRO_CONNECTIONS.
        sky130_sram_2kbyte_1rw1r_32x512_8 u_macro (
            .clk0   (clk),
            .csb0   (csb),
            .web0   (!is_write),
            .wmask0 (wstrb),
            .addr0  (macro_addr),
            .din0   (wdata),
            .dout0  (dout[i]),
            .clk1   (clk),
            .csb1   (1'b1),
            .addr1  ('0),
            .dout1  (dout1_unused)
        );
    end

    // Which macro answered the last read, and whether that read was in the
    // previous cycle.
    logic                 read_q;
    logic [BANK_BITS-1:0] bank_q;
    logic [31:0]          hold_q;

    always_ff @(posedge clk) begin
        read_q <= en && !is_write;
        if (en && !is_write) bank_q <= bank;
        hold_q <= rdata;
    end

    assign rdata = read_q ? dout[bank_q] : hold_q;

endmodule
