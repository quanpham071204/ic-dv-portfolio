module nna_regs #(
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
    /* verilator lint_off UNUSEDSIGNAL */
    input  logic [3:0]  pstrb,
    /* verilator lint_on UNUSEDSIGNAL */
    /* verilator lint_off UNUSEDSIGNAL */
    input  logic [2:0]  pprot,
    /* verilator lint_on UNUSEDSIGNAL */
    output logic [31:0] prdata,
    output logic        pready,
    output logic        pslverr,
    output logic        irq,
    output logic [31:0] src_addr,
    output logic [31:0] wgt_addr,
    output logic [31:0] bias_addr,
    output logic [31:0] dst_addr,
    output logic [5:0]  width,
    output logic [5:0]  height,
    output logic [9:0]  cin,
    output logic [5:0]  cout,
    output logic [1:0]  kernel,
    output logic [4:0]  shift,
    output logic        relu,
    output logic        pool,
    output logic        start,
    output logic        soft_reset,
    input  logic        busy,
    input  logic        finish
);

    localparam logic [32:0] TENSOR_END =
        {1'b0, TENSOR_BASE} + {1'b0, TENSOR_RAM_BYTES};

    logic        irq_en;
    logic        done;
    logic        error;
    logic [31:0] cycles;
    logic [31:0] cyc_cnt;
    logic        apb_write;
    logic        ctrl_write;
    logic        illegal_start;
    logic        cfg_illegal;
    logic [1:0]  kh_dim;
    logic [1:0]  kw_dim;
    logic [5:0]  hc;
    logic [5:0]  wc;

    assign pready  = 1'b1;
    assign pslverr = 1'b0;
    assign irq     = done & irq_en;

    assign apb_write = psel & penable & pwrite;
    assign ctrl_write = apb_write && (paddr == 12'h000);

    assign kh_dim = (kernel == 2'd1) ? 2'd3 : 2'd1;
    assign kw_dim = (kernel == 2'd0) ? 2'd1 : 2'd3;
    assign hc = height - {4'd0, kh_dim} + 6'd1;
    assign wc = width  - {4'd0, kw_dim} + 6'd1;

    // Widen the upper bound so an endpoint at 4 GiB does not wrap.
    assign cfg_illegal =
        (kernel == 2'd3) ||
        (height == 6'd0) || (height > 6'd32) ||
        (height < {4'd0, kh_dim}) ||
        (width == 6'd0) || (width > 6'd32) ||
        (width < {4'd0, kw_dim}) ||
        (cin == 10'd0) || (cin > 10'd512) ||
        (cout == 6'd0) || (cout > 6'd32) ||
        (pool && ((hc < 6'd2) || (wc < 6'd2))) ||
        (src_addr[1:0] != 2'b00) ||
        ({1'b0, src_addr} < {1'b0, TENSOR_BASE}) ||
        ({1'b0, src_addr} >= TENSOR_END) ||
        (wgt_addr[1:0] != 2'b00) ||
        ({1'b0, wgt_addr} < {1'b0, TENSOR_BASE}) ||
        ({1'b0, wgt_addr} >= TENSOR_END) ||
        (bias_addr[1:0] != 2'b00) ||
        ({1'b0, bias_addr} < {1'b0, TENSOR_BASE}) ||
        ({1'b0, bias_addr} >= TENSOR_END) ||
        (dst_addr[1:0] != 2'b00) ||
        ({1'b0, dst_addr} < {1'b0, TENSOR_BASE}) ||
        ({1'b0, dst_addr} >= TENSOR_END);

    assign soft_reset = ctrl_write && pwdata[1];
    assign start = ctrl_write && !pwdata[1] && pwdata[0] &&
                   !busy && !cfg_illegal;
    assign illegal_start = ctrl_write && !pwdata[1] && pwdata[0] &&
                           !busy && cfg_illegal;

    always_comb begin
        prdata = 32'd0;
        case (paddr)
            12'h000: prdata = {29'd0, irq_en, 2'b00};
            12'h004: prdata = {29'd0, error, done, busy};
            12'h008: prdata = src_addr;
            12'h00c: prdata = wgt_addr;
            12'h010: prdata = bias_addr;
            12'h014: prdata = dst_addr;
            12'h018: prdata = {18'd0, height, 2'd0, width};
            12'h01c: prdata = {10'd0, cout, 6'd0, cin};
            12'h020: prdata = {14'd0, pool, relu, 3'd0,
                              shift, 6'd0, kernel};
            12'h024: prdata = cycles;
            default: prdata = 32'd0;
        endcase
    end

    always_ff @(posedge clk) begin
        if (!resetn) begin
            src_addr  <= 32'd0;
            wgt_addr  <= 32'd0;
            bias_addr <= 32'd0;
            dst_addr  <= 32'd0;
            width     <= 6'd0;
            height    <= 6'd0;
            cin       <= 10'd0;
            cout      <= 6'd0;
            kernel    <= 2'd0;
            shift     <= 5'd0;
            relu      <= 1'b0;
            pool      <= 1'b0;
            irq_en    <= 1'b0;
            done      <= 1'b0;
            error     <= 1'b0;
            cycles    <= 32'd0;
            cyc_cnt   <= 32'd0;
        end else begin
            if (start) begin
                cyc_cnt <= 32'd0;
            end else if (busy) begin
                cyc_cnt <= cyc_cnt + 32'd1;
            end

            if (ctrl_write && !pwdata[1]) begin
                irq_en <= pwdata[2];
            end

            if (apb_write && !busy) begin
                case (paddr)
                    12'h008: src_addr  <= pwdata;
                    12'h00c: wgt_addr  <= pwdata;
                    12'h010: bias_addr <= pwdata;
                    12'h014: dst_addr  <= pwdata;
                    12'h018: begin
                        width  <= pwdata[5:0];
                        height <= pwdata[13:8];
                    end
                    12'h01c: begin
                        cin  <= pwdata[9:0];
                        cout <= pwdata[21:16];
                    end
                    12'h020: begin
                        kernel <= pwdata[1:0];
                        shift  <= pwdata[12:8];
                        relu   <= pwdata[16];
                        pool   <= pwdata[17];
                    end
                    default: begin
                    end
                endcase
            end

            if (soft_reset) begin
                done  <= 1'b0;
                error <= 1'b0;
            end else begin
                if (apb_write && (paddr == 12'h004)) begin
                    if (pwdata[1]) begin
                        done <= 1'b0;
                    end
                    if (pwdata[2]) begin
                        error <= 1'b0;
                    end
                end

                if (start) begin
                    done  <= 1'b0;
                    error <= 1'b0;
                end

                if (illegal_start) begin
                    done   <= 1'b1;
                    error  <= 1'b1;
                    cycles <= 32'd0;
                end

                // Completion wins over a simultaneous status clear.
                if (finish) begin
                    done   <= 1'b1;
                    cycles <= cyc_cnt + 32'd1;
                end
            end
        end
    end

`ifdef FORMAL
    // Formal properties live in formal/; they see this module's signals.
`ifndef NNA_RUN_ONLY
`include "nna_regs_props.svh"
`endif
`endif

endmodule
