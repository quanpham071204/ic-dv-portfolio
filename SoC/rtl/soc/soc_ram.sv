// Synchronous single-port RAM, 32-bit words with byte write strobes.
// An access is made in a cycle where `en` is 1; read data appears on `rdata`
// after the next rising clock edge and is held until the next access.
// This is the behaviour of an FPGA block RAM and of a sky130 SRAM macro.
module soc_ram #(
    parameter int unsigned WORD_ADDR_BITS = 13   // 2**13 words = 32 KB
) (
    input  logic                      clk,
    input  logic                      en,
    input  logic [3:0]                wstrb,
    input  logic [WORD_ADDR_BITS-1:0] addr,     // word address
    input  logic [31:0]               wdata,
    output logic [31:0]               rdata
);

    logic [31:0] mem [0:(1 << WORD_ADDR_BITS)-1] /* verilator public */;

    always_ff @(posedge clk) begin
        if (en) begin
            rdata <= mem[addr];
            if (wstrb[0]) mem[addr][7:0]   <= wdata[7:0];
            if (wstrb[1]) mem[addr][15:8]  <= wdata[15:8];
            if (wstrb[2]) mem[addr][23:16] <= wdata[23:16];
            if (wstrb[3]) mem[addr][31:24] <= wdata[31:24];
        end
    end

endmodule
