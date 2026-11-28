// Test top: soc_ram and soc_sram_bank side by side on the same inputs.
module sram_bank_equiv #(
    parameter int unsigned WORD_ADDR_BITS = 12
) (
    input  logic                      clk,
    input  logic                      en,
    input  logic [3:0]                wstrb,
    input  logic [WORD_ADDR_BITS-1:0] addr,
    input  logic [31:0]               wdata,
    output logic [31:0]               rdata_ref,
    output logic [31:0]               rdata_bank
);
    soc_ram #(.WORD_ADDR_BITS(WORD_ADDR_BITS)) u_ref (
        .clk(clk), .en(en), .wstrb(wstrb), .addr(addr), .wdata(wdata), .rdata(rdata_ref));
    soc_sram_bank #(.WORD_ADDR_BITS(WORD_ADDR_BITS)) u_bank (
        .clk(clk), .en(en), .wstrb(wstrb), .addr(addr), .wdata(wdata), .rdata(rdata_bank));
endmodule
