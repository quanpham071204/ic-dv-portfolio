module nna #(
    parameter logic [31:0] TENSOR_BASE      = 32'h1000_0000,
    parameter logic [31:0] TENSOR_RAM_BYTES = 32'd65536
) (
    input  logic        clk,
    input  logic        resetn,
    input  logic        psel,
    input  logic        penable,
    input  logic        pwrite,
    input  logic [11:0] paddr,
    input  logic [31:0] pwdata,
    input  logic [3:0]  pstrb,
    input  logic [2:0]  pprot,
    output logic [31:0] prdata,
    output logic        pready,
    output logic        pslverr,
    output logic        mem_valid,
    input  logic        mem_ready,
    output logic [31:0] mem_addr,
    output logic [31:0] mem_wdata,
    output logic [3:0]  mem_wstrb,
    input  logic [31:0] mem_rdata,
    output logic        irq,
    output logic        busy
);

    logic [31:0] src_addr;
    logic [31:0] wgt_addr;
    logic [31:0] bias_addr;
    logic [31:0] dst_addr;
    logic [5:0]  width;
    logic [5:0]  height;
    logic [9:0]  cin;
    logic [5:0]  cout;
    logic [1:0]  kernel;
    logic [4:0]  shift;
    logic        relu;
    logic        pool;
    logic        start;
    logic        soft_reset;
    logic        finish;

    nna_regs #(
        .TENSOR_BASE      (TENSOR_BASE),
        .TENSOR_RAM_BYTES (TENSOR_RAM_BYTES)
    ) u_regs (
        .clk        (clk),
        .resetn     (resetn),
        .psel       (psel),
        .penable    (penable),
        .pwrite     (pwrite),
        .paddr      (paddr),
        .pwdata     (pwdata),
        .pstrb      (pstrb),
        .pprot      (pprot),
        .prdata     (prdata),
        .pready     (pready),
        .pslverr    (pslverr),
        .irq        (irq),
        .src_addr   (src_addr),
        .wgt_addr   (wgt_addr),
        .bias_addr  (bias_addr),
        .dst_addr   (dst_addr),
        .width      (width),
        .height     (height),
        .cin        (cin),
        .cout       (cout),
        .kernel     (kernel),
        .shift      (shift),
        .relu       (relu),
        .pool       (pool),
        .start      (start),
        .soft_reset (soft_reset),
        .busy       (busy),
        .finish     (finish)
    );

    nna_engine u_engine (
        .clk        (clk),
        .resetn     (resetn),
        .start      (start),
        .soft_reset (soft_reset),
        .src_addr   (src_addr),
        .wgt_addr   (wgt_addr),
        .bias_addr  (bias_addr),
        .dst_addr   (dst_addr),
        .width      (width),
        .height     (height),
        .cin        (cin),
        .cout       (cout),
        .kernel     (kernel),
        .shift      (shift),
        .relu       (relu),
        .pool       (pool),
        .mem_valid  (mem_valid),
        .mem_ready  (mem_ready),
        .mem_addr   (mem_addr),
        .mem_wdata  (mem_wdata),
        .mem_wstrb  (mem_wstrb),
        .mem_rdata  (mem_rdata),
        .busy       (busy),
        .finish     (finish)
    );

endmodule
