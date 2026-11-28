// Transmit-only UART, 8N1, APB4 slave (SPEC section 4).
//
//   0x00 TXDATA  [7:0]  write starts transmission; ignored while tx_busy
//   0x04 STATUS  [0]    tx_busy, read only
//   0x08 CLKDIV  [15:0] clock cycles per bit, reset 4, below 2 behaves as 2
//
// PREADY is always 1, PSLVERR is always 0, PSTRB and PPROT are ignored and
// every write is a full 32-bit write. Unmapped offsets read 0.
//
// Frame on `tx` (idle level 1), least significant data bit first:
//   start(0) d0 d1 d2 d3 d4 d5 d6 d7 stop(1), each bit CLKDIV cycles long.
// tx_busy is 1 from the cycle after the TXDATA write to the end of the stop
// bit.
module soc_uart_tx (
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
    output logic        tx
);

    localparam logic [11:0] ADDR_TXDATA = 12'h000;
    localparam logic [11:0] ADDR_STATUS = 12'h004;
    localparam logic [11:0] ADDR_CLKDIV = 12'h008;

    logic [15:0] clkdiv;
    logic [15:0] div_eff;
    logic [15:0] cnt;
    logic [9:0]  shreg;
    logic [3:0]  bits_left;
    logic        tx_busy;
    logic        wr;

    assign pready  = 1'b1;
    assign pslverr = 1'b0;
    assign wr      = psel && penable && pwrite;
    assign tx_busy = (bits_left != 4'd0);
    assign div_eff = (clkdiv < 16'd2) ? 16'd2 : clkdiv;
    assign tx      = shreg[0];

    always_comb begin
        prdata = 32'd0;
        if (psel) begin
            unique case (paddr)
                ADDR_STATUS: prdata = {31'd0, tx_busy};
                ADDR_CLKDIV: prdata = {16'd0, clkdiv};
                default:     prdata = 32'd0;
            endcase
        end
    end

    always_ff @(posedge clk) begin
        if (!resetn) begin
            clkdiv    <= 16'd4;
            cnt       <= 16'd0;
            shreg     <= 10'h3ff;
            bits_left <= 4'd0;
        end else begin
            if (wr && paddr == ADDR_CLKDIV) begin
                clkdiv <= pwdata[15:0];
            end

            if (tx_busy) begin
                if (cnt == 16'd0) begin
                    shreg     <= {1'b1, shreg[9:1]};
                    bits_left <= bits_left - 4'd1;
                    cnt       <= div_eff - 16'd1;
                end else begin
                    cnt <= cnt - 16'd1;
                end
            end else if (wr && paddr == ADDR_TXDATA) begin
                shreg     <= {1'b1, pwdata[7:0], 1'b0};
                bits_left <= 4'd10;
                cnt       <= div_eff - 16'd1;
            end
        end
    end

    logic unused;
    assign unused = &{1'b0, pstrb, pprot, pwdata[31:16]};

endmodule
