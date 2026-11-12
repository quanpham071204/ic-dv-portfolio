// Included inside nna_regs. All property-local names use the f_ prefix.

reg f_past_valid = 1'b0;

logic [31:0] f_src, f_wgt, f_bias, f_dst;
logic [5:0]  f_width, f_height, f_cout;
logic [9:0]  f_cin;
logic [1:0]  f_kernel;
logic [4:0]  f_shift;
logic        f_relu, f_pool;
logic        f_irq_en, f_done, f_error;
logic [31:0] f_cycles, f_elapsed;

wire f_write = psel && penable && pwrite;
wire f_ctrl = f_write && (paddr == 12'h000);
wire f_status = f_write && (paddr == 12'h004);
wire f_sr = f_ctrl && pwdata[1];
wire f_attempt = f_ctrl && !pwdata[1] && pwdata[0] && !busy;

wire [6:0] f_kh = (f_kernel == 2'd1) ? 7'd3 : 7'd1;
wire [6:0] f_kw = (f_kernel == 2'd0) ? 7'd1 : 7'd3;
wire [6:0] f_hc = {1'b0, f_height} - f_kh + 7'd1;
wire [6:0] f_wc = {1'b0, f_width} - f_kw + 7'd1;
localparam logic [32:0] f_tensor_end =
    {1'b0, TENSOR_BASE} + {1'b0, TENSOR_RAM_BYTES};

function automatic f_bad_address(input logic [31:0] f_addr);
    begin
        f_bad_address =
            (f_addr[1:0] != 2'b00) ||
            ({1'b0, f_addr} < {1'b0, TENSOR_BASE}) ||
            ({1'b0, f_addr} >= f_tensor_end);
    end
endfunction

// Specification model: dimensions use widened arithmetic, independently
// of the DUT's derived dimensions and cfg_illegal signal.
wire f_bad =
    (f_kernel == 2'd3) ||
    (f_height == 0) || (f_height > 32) ||
    ({1'b0, f_height} < f_kh) ||
    (f_width == 0) || (f_width > 32) ||
    ({1'b0, f_width} < f_kw) ||
    (f_cin == 0) || (f_cin > 512) ||
    (f_cout == 0) || (f_cout > 32) ||
    (f_pool && ((f_hc < 2) || (f_wc < 2))) ||
    f_bad_address(f_src) || f_bad_address(f_wgt) ||
    f_bad_address(f_bias) || f_bad_address(f_dst);

wire f_accept = f_attempt && !f_bad;
wire f_reject = f_attempt && f_bad;
wire f_clear_done = f_status && pwdata[1];
wire f_clear_error = f_status && pwdata[2];

logic        f_prev_resetn, f_prev_sr, f_prev_finish, f_prev_reject;
logic [31:0] f_prev_cycles;

always @(posedge clk) begin
    f_past_valid <= 1'b1;
    f_prev_resetn <= resetn;
    f_prev_sr <= f_sr;
    f_prev_finish <= finish;
    f_prev_reject <= f_reject;
    f_prev_cycles <= cycles;

    // Register-block environment contract; busy is otherwise arbitrary.
    assume (!finish || busy);
end

always @(posedge clk) begin
    if (!resetn) begin
        f_src <= 0;
        f_wgt <= 0;
        f_bias <= 0;
        f_dst <= 0;
        f_width <= 0;
        f_height <= 0;
        f_cin <= 0;
        f_cout <= 0;
        f_kernel <= 0;
        f_shift <= 0;
        f_relu <= 0;
        f_pool <= 0;
        f_irq_en <= 0;
        f_done <= 0;
        f_error <= 0;
        f_cycles <= 0;
        f_elapsed <= 0;
    end else begin
        // Configuration is an idle-only, field-masked register bank.
        if (f_write && !busy) begin
            case (paddr)
                12'h008: f_src <= pwdata;
                12'h00c: f_wgt <= pwdata;
                12'h010: f_bias <= pwdata;
                12'h014: f_dst <= pwdata;
                12'h018: {f_height, f_width} <=
                    {pwdata[13:8], pwdata[5:0]};
                12'h01c: {f_cout, f_cin} <=
                    {pwdata[21:16], pwdata[9:0]};
                12'h020: {f_pool, f_relu, f_shift, f_kernel} <=
                    {pwdata[17:16], pwdata[12:8], pwdata[1:0]};
                default: begin end
            endcase
        end

        if (f_ctrl && !f_sr)
            f_irq_en <= pwdata[2];

        // Event equations express sticky status and its priorities.
        // Completion sets done even when STATUS is cleared simultaneously.
        f_done <= !f_sr &&
            (finish || f_reject ||
             (f_done && !f_accept && !f_clear_done));
        f_error <= !f_sr &&
            (f_reject ||
             (f_error && !f_accept && !f_clear_error));

        // Count busy samples, including the completion sample. Aborted
        // runs do not publish a result; the next accepted start restarts it.
        if (f_accept)
            f_elapsed <= 0;
        else if (busy)
            f_elapsed <= f_elapsed + 32'd1;

        if (!f_sr && finish)
            f_cycles <= f_elapsed + 32'd1;
        else if (!f_sr && f_reject)
            f_cycles <= 0;
    end
end

always @(posedge clk) begin
    if (f_past_valid && resetn) begin
        // RH1: State correspondence closes the induction hypothesis.
        assert (f_src == src_addr);
        assert (f_wgt == wgt_addr);
        assert (f_bias == bias_addr);
        assert (f_dst == dst_addr);
        assert (f_width == width);
        assert (f_height == height);
        assert (f_cin == cin);
        assert (f_cout == cout);
        assert (f_kernel == kernel);
        assert (f_shift == shift);
        assert (f_relu == relu);
        assert (f_pool == pool);
        assert (f_irq_en == irq_en);
        assert (f_done == done);
        assert (f_error == error);
        assert (f_cycles == cycles);
        assert (f_elapsed == cyc_cnt);

        // RH2: Independent specification decoding agrees with DUT events.
        assert (cfg_illegal == f_bad);
        assert (start == f_accept);
        assert (illegal_start == f_reject);
        assert (soft_reset == f_sr);

        // RH4: Discharge the engine's idle/legal-start assumptions.
        assert (!start || (!cfg_illegal && !busy));

        // S8: Non-reset CTRL writes update irq_en, including while busy;
        // soft reset preserves it. The shadow equation checks both cases.
        if (paddr == 12'h000)
            assert (prdata == {29'd0, f_irq_en, 2'b00});
        assert (!irq || f_irq_en);

        // S9: Reserved fields and every unmapped address read zero.
        case (paddr)
            12'h000: assert ((prdata & 32'hffff_fffb) == 0);
            12'h004: begin
                assert (prdata[31:3] == 0);
                assert (prdata[0] == busy);
            end
            12'h018: begin
                assert (prdata[31:14] == 0);
                assert (prdata[7:6] == 0);
            end
            12'h01c: begin
                assert (prdata[31:22] == 0);
                assert (prdata[15:10] == 0);
            end
            12'h020: begin
                assert (prdata[31:18] == 0);
                assert (prdata[15:13] == 0);
                assert (prdata[7:2] == 0);
            end
            12'h008, 12'h00c, 12'h010, 12'h014, 12'h024: begin end
            default: assert (prdata == 0);
        endcase

        // S10: Configuration readback follows only accepted idle writes.
        case (paddr)
            12'h008: assert (prdata == f_src);
            12'h00c: assert (prdata == f_wgt);
            12'h010: assert (prdata == f_bias);
            12'h014: assert (prdata == f_dst);
            12'h018:
                assert (prdata == {18'd0, f_height, 2'd0, f_width});
            12'h01c:
                assert (prdata == {10'd0, f_cout, 6'd0, f_cin});
            12'h020:
                assert (prdata ==
                    {14'd0, f_pool, f_relu, 3'd0,
                     f_shift, 6'd0, f_kernel});
            default: begin end
        endcase

        // S11: Exact sticky status, W1C, start, and completion priorities.
        if (paddr == 12'h004)
            assert (prdata == {29'd0, f_error, f_done, busy});

        // S12: IRQ is exactly enabled completion status.
        assert (irq == (f_done && f_irq_en));

        // RH3: CYCLES readback matches the busy-sample counting model.
        if (paddr == 12'h024)
            assert (prdata == f_cycles);

        if (f_prev_resetn) begin
            // R1: Only completion or an illegal start can publish CYCLES.
            if (cycles != f_prev_cycles)
                assert (
                    (!f_prev_sr && f_prev_finish) ||
                    (!f_prev_sr && f_prev_reject && (cycles == 0))
                );
            if (f_prev_sr)
                assert (cycles == f_prev_cycles);
            if (f_prev_reject && !f_prev_sr) begin
                assert (cycles == 0);
                assert (done && error);
            end

            // R2: Completion is visible on the immediately following sample.
            if (f_prev_finish && !f_prev_sr)
                assert (done);
        end
    end
end
