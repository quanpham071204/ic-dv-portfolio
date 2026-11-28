// Arbiter in front of the single-port tensor RAM (SPEC section 4).
//
// Two masters use the PicoRV32 native protocol (valid/ready):
//   - the CPU   (c_*), already decoded: c_valid is 1 only for tensor RAM
//     addresses;
//   - the NNA   (n_*), its memory master port.
// Rule: while `nna_busy` is 1 the NNA owns the RAM and a CPU request waits
// (c_ready stays 0). When `nna_busy` is 0 the CPU owns the RAM.
//
// Every access takes two cycles: the request cycle (RAM enable) and the
// response cycle (ready = 1, read data valid). The response is routed by a
// registered copy of the owner, so a response that belongs to the NNA can
// never be taken by the CPU when ownership changes in between (this happens
// when a soft reset withdraws an NNA request).
module soc_tensor_mux #(
    parameter int unsigned WORD_ADDR_BITS = 14   // 2**14 words = 64 KB
) (
    input  logic        clk,
    input  logic        resetn,
    input  logic        nna_busy,

    input  logic        c_valid,
    output logic        c_ready,
    input  logic [31:0] c_addr,
    input  logic [31:0] c_wdata,
    input  logic [3:0]  c_wstrb,

    input  logic        n_valid,
    output logic        n_ready,
    input  logic [31:0] n_addr,
    input  logic [31:0] n_wdata,
    input  logic [3:0]  n_wstrb,

    output logic                      ram_en,
    output logic [3:0]                ram_wstrb,
    output logic [WORD_ADDR_BITS-1:0] ram_addr,
    output logic [31:0]               ram_wdata
);

    logic c_req;
    logic n_req;

    // A request is new only when its response is not being given right now:
    // the master still shows valid = 1 during its own response cycle.
    assign n_req = nna_busy  && n_valid && !n_ready;
    assign c_req = !nna_busy && c_valid && !c_ready;

    assign ram_en    = n_req || c_req;
    assign ram_wstrb = nna_busy ? n_wstrb : c_wstrb;
    assign ram_addr  = nna_busy ? n_addr[WORD_ADDR_BITS+1:2] : c_addr[WORD_ADDR_BITS+1:2];
    assign ram_wdata = nna_busy ? n_wdata : c_wdata;

    always_ff @(posedge clk) begin
        if (!resetn) begin
            c_ready <= 1'b0;
            n_ready <= 1'b0;
        end else begin
            c_ready <= c_req;
            n_ready <= n_req;
        end
    end

    // Only the low address bits select a word (the RAM wraps around, SPEC 5).
    logic unused;
    assign unused = &{1'b0, c_addr[31:WORD_ADDR_BITS+2], c_addr[1:0],
                      n_addr[31:WORD_ADDR_BITS+2], n_addr[1:0]};

endmodule
