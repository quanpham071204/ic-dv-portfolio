module nna_engine (
    input  logic        clk,
    input  logic        resetn,
    input  logic        start,
    input  logic        soft_reset,
    input  logic [31:0] src_addr,
    input  logic [31:0] wgt_addr,
    input  logic [31:0] bias_addr,
    input  logic [31:0] dst_addr,
    input  logic [5:0]  width,
    input  logic [5:0]  height,
    input  logic [9:0]  cin,
    input  logic [5:0]  cout,
    input  logic [1:0]  kernel,
    input  logic [4:0]  shift,
    input  logic        relu,
    input  logic        pool,
    output logic        mem_valid,
    input  logic        mem_ready,
    output logic [31:0] mem_addr,
    output logic [31:0] mem_wdata,
    output logic [3:0]  mem_wstrb,
    input  logic [31:0] mem_rdata,
    output logic        busy,
    output logic        finish
);

    typedef enum logic [2:0] {
        S_IDLE   = 3'd0,
        S_BIAS   = 3'd1,
        S_MAC    = 3'd2,
        S_RD_SRC = 3'd3,
        S_RD_WGT = 3'd4,
        S_POST   = 3'd5,
        S_WRITE  = 3'd6
    } state_t;

    state_t state;
    logic [5:0]  ph;
    logic [5:0]  pw;
    logic [5:0]  co;
    logic [1:0]  sub;
    logic [1:0]  kh;
    logic [1:0]  kw;
    logic [9:0]  ci;
    logic [14:0] row_stride;
    logic [31:0] row_ptr;
    logic [31:0] col_ptr;
    logic [31:0] krow_ptr;
    logic [31:0] in_ptr;
    logic [31:0] w_co_base;
    logic [31:0] w_ptr;
    logic [31:0] out_ptr;
    logic [31:0] bias_reg;
    logic signed [32:0] acc;
    logic signed [7:0]  pmax;
    logic        src_valid;
    logic [29:0] src_tag;
    logic [31:0] src_word;
    logic        wgt_valid;
    logic [29:0] wgt_tag;
    logic [31:0] wgt_word;

    logic [1:0]  kh_dim;
    logic [1:0]  kw_dim;
    logic [5:0]  hc;
    logic [5:0]  wc;
    logic [5:0]  hout;
    logic [5:0]  wout;
    logic [31:0] row_stride_ext;
    logic [31:0] col_step;
    logic [31:0] row_step;
    logic [1:0]  next_sub;
    logic [31:0] sub_ptr;
    logic        src_hit;
    logic        wgt_hit;
    logic        last_output;
    logic signed [7:0]  src_byte;
    logic signed [7:0]  wgt_byte;
    logic signed [15:0] mac_product;
    logic signed [32:0] round_term;
    logic signed [32:0] rounded;
    logic signed [32:0] shifted;
    logic signed [7:0]  v8;

    assign kh_dim = (kernel == 2'd1) ? 2'd3 : 2'd1;
    assign kw_dim = (kernel == 2'd0) ? 2'd1 : 2'd3;
    assign hc = height - {4'd0, kh_dim} + 6'd1;
    assign wc = width  - {4'd0, kw_dim} + 6'd1;
    assign hout = pool ? (hc >> 1'b1) : hc;
    assign wout = pool ? (wc >> 1'b1) : wc;

    assign row_stride_ext = {17'd0, row_stride};
    assign col_step = pool ? {21'd0, cin, 1'b0} : {22'd0, cin};
    assign row_step = pool ? {16'd0, row_stride, 1'b0} : row_stride_ext;
    assign next_sub = sub + 2'd1;
    assign sub_ptr = col_ptr +
                     (next_sub[1] ? row_stride_ext : 32'd0) +
                     (next_sub[0] ? {22'd0, cin} : 32'd0);

    assign src_hit = src_valid && (src_tag == in_ptr[31:2]);
    assign wgt_hit = wgt_valid && (wgt_tag == w_ptr[31:2]);
    assign last_output = (co == (cout - 6'd1)) &&
                         (pw == (wout - 6'd1)) &&
                         (ph == (hout - 6'd1));

    assign busy = (state != S_IDLE);
    assign finish = (state == S_WRITE) && mem_valid && mem_ready &&
                    last_output && !soft_reset;

    always_comb begin
        mem_valid = 1'b0;
        mem_addr  = 32'd0;
        mem_wdata = 32'd0;
        mem_wstrb = 4'b0000;

        case (state)
            S_BIAS: begin
                mem_valid = 1'b1;
                mem_addr  = bias_addr + {24'd0, co, 2'b00};
            end
            S_RD_SRC: begin
                mem_valid = 1'b1;
                mem_addr  = {in_ptr[31:2], 2'b00};
            end
            S_RD_WGT: begin
                mem_valid = 1'b1;
                mem_addr  = {w_ptr[31:2], 2'b00};
            end
            S_WRITE: begin
                mem_valid = 1'b1;
                mem_addr  = {out_ptr[31:2], 2'b00};
                mem_wdata = {4{pmax}};
                mem_wstrb = 4'b0001 << out_ptr[1:0];
            end
            default: begin
            end
        endcase
    end

    always_comb begin
        src_byte = 8'sd0;
        wgt_byte = 8'sd0;

        case (in_ptr[1:0])
            2'd0: src_byte = $signed(src_word[7:0]);
            2'd1: src_byte = $signed(src_word[15:8]);
            2'd2: src_byte = $signed(src_word[23:16]);
            default: src_byte = $signed(src_word[31:24]);
        endcase

        case (w_ptr[1:0])
            2'd0: wgt_byte = $signed(wgt_word[7:0]);
            2'd1: wgt_byte = $signed(wgt_word[15:8]);
            2'd2: wgt_byte = $signed(wgt_word[23:16]);
            default: wgt_byte = $signed(wgt_word[31:24]);
        endcase
    end

    assign mac_product = 16'($signed(src_byte) * $signed(wgt_byte));

    // Keep the rounding addition wide before arithmetic shifting.
    assign round_term = (shift == 5'd0) ? 33'sd0 :
                        ($signed(33'sd1) << (shift - 5'd1));
    assign rounded = $signed(acc) + $signed(round_term);
    assign shifted = $signed(rounded) >>> shift;

    always_comb begin
        v8 = 8'sd0;

        if ($signed(shifted) > $signed(33'sd127)) begin
            v8 = 8'sd127;
        end else if ($signed(shifted) < $signed(-33'sd128)) begin
            v8 = 8'sh80;
        end else begin
            v8 = $signed(shifted[7:0]);
        end

        if (relu && v8[7]) begin
            v8 = 8'sd0;
        end
    end

    always_ff @(posedge clk) begin
        if (!resetn) begin
            state      <= S_IDLE;
            ph         <= 6'd0;
            pw         <= 6'd0;
            co         <= 6'd0;
            sub        <= 2'd0;
            kh         <= 2'd0;
            kw         <= 2'd0;
            ci         <= 10'd0;
            row_stride <= 15'd0;
            row_ptr    <= 32'd0;
            col_ptr    <= 32'd0;
            krow_ptr   <= 32'd0;
            in_ptr     <= 32'd0;
            w_co_base  <= 32'd0;
            w_ptr      <= 32'd0;
            out_ptr    <= 32'd0;
            bias_reg   <= 32'd0;
            acc        <= 33'sd0;
            pmax       <= 8'sd0;
            src_valid  <= 1'b0;
            src_tag    <= 30'd0;
            src_word   <= 32'd0;
            wgt_valid  <= 1'b0;
            wgt_tag    <= 30'd0;
            wgt_word   <= 32'd0;
        end else if (soft_reset) begin
            state <= S_IDLE;
        end else begin
            case (state)
                S_IDLE: begin
                    if (start) begin
                        ph         <= 6'd0;
                        pw         <= 6'd0;
                        co         <= 6'd0;
                        row_ptr    <= src_addr;
                        col_ptr    <= src_addr;
                        w_co_base  <= wgt_addr;
                        out_ptr    <= dst_addr;
                        row_stride <= 15'(width * cin);
                        src_valid  <= 1'b0;
                        wgt_valid  <= 1'b0;
                        state      <= S_BIAS;
                    end
                end

                S_BIAS: begin
                    if (mem_ready) begin
                        bias_reg <= mem_rdata;
                        acc      <= $signed({mem_rdata[31], mem_rdata});
                        sub      <= 2'd0;
                        kh       <= 2'd0;
                        kw       <= 2'd0;
                        ci       <= 10'd0;
                        w_ptr    <= w_co_base;
                        krow_ptr <= col_ptr;
                        in_ptr   <= col_ptr;
                        state    <= S_MAC;
                    end
                end

                S_MAC: begin
                    if (!src_hit) begin
                        state <= S_RD_SRC;
                    end else if (!wgt_hit) begin
                        state <= S_RD_WGT;
                    end else begin
                        acc <= $signed(acc) +
                               $signed({{17{mac_product[15]}}, mac_product});
                        w_ptr <= w_ptr + 32'd1;

                        if (ci != (cin - 10'd1)) begin
                            ci     <= ci + 10'd1;
                            in_ptr <= in_ptr + 32'd1;
                        end else begin
                            ci <= 10'd0;
                            if (kw != (kw_dim - 2'd1)) begin
                                kw     <= kw + 2'd1;
                                in_ptr <= in_ptr + 32'd1;
                            end else begin
                                kw <= 2'd0;
                                if (kh != (kh_dim - 2'd1)) begin
                                    kh       <= kh + 2'd1;
                                    krow_ptr <= krow_ptr + row_stride_ext;
                                    in_ptr   <= krow_ptr + row_stride_ext;
                                end else begin
                                    state <= S_POST;
                                end
                            end
                        end
                    end
                end

                S_RD_SRC: begin
                    if (mem_ready) begin
                        src_word  <= mem_rdata;
                        src_tag   <= in_ptr[31:2];
                        src_valid <= 1'b1;
                        state     <= S_MAC;
                    end
                end

                S_RD_WGT: begin
                    if (mem_ready) begin
                        wgt_word  <= mem_rdata;
                        wgt_tag   <= w_ptr[31:2];
                        wgt_valid <= 1'b1;
                        state     <= S_MAC;
                    end
                end

                S_POST: begin
                    if (!pool || (sub == 2'd0)) begin
                        pmax <= v8;
                    end else if ($signed(v8) > $signed(pmax)) begin
                        pmax <= v8;
                    end

                    if (pool && (sub != 2'd3)) begin
                        sub      <= next_sub;
                        acc      <= $signed({bias_reg[31], bias_reg});
                        kh       <= 2'd0;
                        kw       <= 2'd0;
                        ci       <= 10'd0;
                        w_ptr    <= w_co_base;
                        krow_ptr <= sub_ptr;
                        in_ptr   <= sub_ptr;
                        state    <= S_MAC;
                    end else begin
                        state <= S_WRITE;
                    end
                end

                S_WRITE: begin
                    if (mem_ready) begin
                        out_ptr <= out_ptr + 32'd1;

                        if (co != (cout - 6'd1)) begin
                            co        <= co + 6'd1;
                            w_co_base <= w_ptr;
                            state     <= S_BIAS;
                        end else begin
                            co        <= 6'd0;
                            w_co_base <= wgt_addr;

                            if (pw != (wout - 6'd1)) begin
                                pw      <= pw + 6'd1;
                                col_ptr <= col_ptr + col_step;
                                state   <= S_BIAS;
                            end else begin
                                pw <= 6'd0;
                                if (ph != (hout - 6'd1)) begin
                                    ph      <= ph + 6'd1;
                                    row_ptr <= row_ptr + row_step;
                                    col_ptr <= row_ptr + row_step;
                                    state   <= S_BIAS;
                                end else begin
                                    state <= S_IDLE;
                                end
                            end
                        end
                    end
                end

                default: begin
                    state <= S_IDLE;
                end
            endcase
        end
    end

`ifdef FORMAL
    // Formal properties live in formal/; they see this module's signals.
`ifndef NNA_RUN_ONLY
`include "nna_engine_props.svh"
`endif
`endif

endmodule
