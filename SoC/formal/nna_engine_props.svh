// Included inside nna_engine. All property-local names use the f_ prefix.

// These formal-only parameters are overridden only by the progress task.
parameter integer f_LOCAL_PROGRESS = 0;
parameter integer f_MEM_BOUND = 2;

localparam integer f_CFG_W = 165;
wire [f_CFG_W-1:0] f_cfg = {
    src_addr, wgt_addr, bias_addr, dst_addr,
    width, height, cin, cout, kernel, shift, relu, pool
};

// Independent, widened decoding of the legal dimension contract.
wire [6:0] f_legal_kh = (kernel == 2'd1) ? 7'd3 : 7'd1;
wire [6:0] f_legal_kw = (kernel == 2'd0) ? 7'd1 : 7'd3;
wire [6:0] f_conv_h = {1'b0, height} - f_legal_kh + 7'd1;
wire [6:0] f_conv_w = {1'b0, width} - f_legal_kw + 7'd1;
wire f_legal_cfg =
    (kernel != 2'd3) &&
    (height >= 1) && (height <= 32) &&
    ({1'b0, height} >= f_legal_kh) &&
    (width >= 1) && (width <= 32) &&
    ({1'b0, width} >= f_legal_kw) &&
    (cin >= 1) && (cin <= 512) &&
    (cout >= 1) && (cout <= 32) &&
    (!pool || ((f_conv_h >= 2) && (f_conv_w >= 2)));

reg f_past_valid = 1'b0;
logic f_prev_resetn, f_prev_busy, f_prev_start, f_prev_sr;
logic f_prev_ready, f_prev_finish;
logic f_prev_src_hit, f_prev_wgt_hit, f_prev_pool;
logic [2:0] f_prev_state;
logic [f_CFG_W-1:0] f_prev_cfg;
logic [5:0] f_prev_ph, f_prev_pw, f_prev_co;
logic [1:0] f_prev_sub, f_prev_kh, f_prev_kw;
logic [9:0] f_prev_ci;
logic [31:0] f_prev_in_ptr, f_prev_w_ptr, f_prev_out_ptr;
logic signed [7:0] f_prev_pmax;

always @(posedge clk) begin
    f_past_valid <= 1'b1;
    f_prev_resetn <= resetn;
    f_prev_busy <= busy;
    f_prev_start <= start;
    f_prev_sr <= soft_reset;
    f_prev_ready <= mem_ready;
    f_prev_finish <= finish;
    f_prev_src_hit <= src_hit;
    f_prev_wgt_hit <= wgt_hit;
    f_prev_pool <= pool;
    f_prev_state <= state;
    f_prev_cfg <= f_cfg;
    f_prev_ph <= ph;
    f_prev_pw <= pw;
    f_prev_co <= co;
    f_prev_sub <= sub;
    f_prev_kh <= kh;
    f_prev_kw <= kw;
    f_prev_ci <= ci;
    f_prev_in_ptr <= in_ptr;
    f_prev_w_ptr <= w_ptr;
    f_prev_out_ptr <= out_ptr;
    f_prev_pmax <= pmax;

    // The independent register task discharges these start contracts.
    if (resetn) begin
        assume (!start || (state == S_IDLE));
        assume (!start || f_legal_cfg);
    end

    // A busy sample cannot update configuration, including the final busy
    // sample before completion or soft reset returns the engine to idle.
    if (f_past_valid && resetn && f_prev_resetn && f_prev_busy)
        assume (f_cfg == f_prev_cfg);
end

always @(posedge clk) begin
    if (f_past_valid && resetn) begin
        // E1: The unused encoding is unreachable.
        assert (state != 3'd7);

        // E2: Only a completing output write can assert finish.
        assert (!finish || (state == S_WRITE));

        // E4: S_BIAS initializes sub; do not constrain its stale value
        // in S_IDLE or in S_BIAS immediately after a new start.
        if (busy && (state != S_BIAS) && !pool)
            assert (sub == 0);

        // E5: Integration invariant, not an input assumption.
        // Registers admit only aligned bias addresses on an accepted start.
        // Together with frozen configuration this makes S3 inductive.
        if (busy)
            assert (bias_addr[1:0] == 0);

        // ER0: Legality survives throughout the accepted run.
        if (busy)
            assert (f_legal_cfg);

        if (busy) begin
            // ER1: Positive derived dimensions support the range induction.
            assert ((hout >= 1) && (wout >= 1));

            // ER2: Outer indices are initialized on start.
            assert (co < cout);
            assert (pw < wout);
            assert (ph < hout);
        end

        // ER3: Inner indices are initialized on S_BIAS completion, not
        // on start. Their stale values in S_BIAS need not fit a new run.
        if (busy && (state != S_BIAS)) begin
            assert (ci < cin);
            assert (kw < kw_dim);
            assert (kh < kh_dim);
        end

        // E9: Explicit request/state correspondence supports S2 and S3.
        assert (busy == (state != S_IDLE));
        assert (mem_valid ==
            ((state == S_BIAS) || (state == S_RD_SRC) ||
             (state == S_RD_WGT) || (state == S_WRITE)));

        if (state == S_BIAS) begin
            assert (mem_addr == bias_addr + {24'd0, co, 2'b00});
            assert (mem_wstrb == 0);
            assert (mem_wdata == 0);
        end
        if (state == S_RD_SRC) begin
            assert (mem_addr == {in_ptr[31:2], 2'b00});
            assert (mem_wstrb == 0);
            assert (mem_wdata == 0);
        end
        if (state == S_RD_WGT) begin
            assert (mem_addr == {w_ptr[31:2], 2'b00});
            assert (mem_wstrb == 0);
            assert (mem_wdata == 0);
        end
        if (state == S_WRITE) begin
            assert (mem_addr == {out_ptr[31:2], 2'b00});
            assert (mem_wstrb == (4'b0001 << out_ptr[1:0]));
            assert (mem_wdata == {4{pmax}});
        end
        if (!mem_valid)
            assert (mem_wstrb == 0);

        // E10: Completion carries the handshake and reset qualifications.
        if (finish) begin
            assert (busy && mem_valid && mem_ready);
            assert (mem_wstrb != 0);
            assert (!soft_reset);
        end

        if (f_prev_resetn) begin
            // E8: Soft reset returns to idle on the next sampled cycle.
            if (f_prev_sr) begin
                assert (state == S_IDLE);
                assert (!mem_valid);
            end

            // E7: Entry and exit witnesses for the port-level S6 and S7.
            if ((f_prev_state == S_IDLE) && (state != S_IDLE))
                assert (f_prev_start && !f_prev_sr);
            if ((f_prev_state != S_IDLE) && (state == S_IDLE))
                assert (f_prev_sr || f_prev_finish);

            // E3: A stalled transaction holds its state and address source.
            if (!f_prev_sr && !f_prev_ready) begin
                case (f_prev_state)
                    S_BIAS: begin
                        assert (state == S_BIAS);
                        assert (co == f_prev_co);
                        assert (f_cfg == f_prev_cfg);
                    end
                    S_RD_SRC: begin
                        assert (state == S_RD_SRC);
                        assert (in_ptr == f_prev_in_ptr);
                    end
                    S_RD_WGT: begin
                        assert (state == S_RD_WGT);
                        assert (w_ptr == f_prev_w_ptr);
                    end
                    S_WRITE: begin
                        assert (state == S_WRITE);
                        assert (out_ptr == f_prev_out_ptr);
                        // E6: Stalled write data also remains stable.
                        assert (pmax == f_prev_pmax);
                    end
                    default: begin end
                endcase
            end

            if (!f_prev_sr) begin
                if ((f_prev_state == S_MAC) &&
                    f_prev_src_hit && f_prev_wgt_hit) begin
                    // EO1a: An executing MAC continues or reaches POST.
                    assert ((state == S_MAC) || (state == S_POST));

                    // EO1b: A MAC changes an inner index or reaches POST.
                    assert (
                        (ci != f_prev_ci) ||
                        (kw != f_prev_kw) ||
                        (kh != f_prev_kh) ||
                        (state == S_POST)
                    );

                    // EO1c: A continuing MAC strictly advances inner order.
                    if (state != S_POST)
                        assert ({kh, kw, ci} >
                                {f_prev_kh, f_prev_kw, f_prev_ci});
                end

                if ((f_prev_state == S_WRITE) && f_prev_ready) begin
                    // EO2a: A write starts the next output or ends the run.
                    assert ((state == S_BIAS) || (state == S_IDLE));

                    // EO2b: A write changes an outer index or ends the run.
                    assert (
                        (co != f_prev_co) ||
                        (pw != f_prev_pw) ||
                        (ph != f_prev_ph) ||
                        (state == S_IDLE)
                    );

                    // EO2c: Continuing writes strictly advance outer order.
                    if (state != S_IDLE)
                        assert ({ph, pw, co} >
                                {f_prev_ph, f_prev_pw, f_prev_co});
                end

                if ((f_prev_state == S_BIAS) && f_prev_ready) begin
                    // EO3: A bias completion initializes one sub-convolution.
                    assert (state == S_MAC);
                    assert (sub == 0);
                    assert (kh == 0);
                    assert (kw == 0);
                    assert (ci == 0);
                end

                if (f_prev_state == S_POST) begin
                    if (f_prev_pool && (f_prev_sub != 2'd3)) begin
                        // EO4a: Pooling advances sub and restarts inner order.
                        assert (state == S_MAC);
                        assert (sub == (f_prev_sub + 2'd1));
                        assert (kh == 0);
                        assert (kw == 0);
                        assert (ci == 0);
                    end else begin
                        // EO4b: The final POST proceeds directly to WRITE.
                        assert (state == S_WRITE);
                        assert (sub == f_prev_sub);
                    end
                end
            end
        end
    end
end

generate
    if (f_LOCAL_PROGRESS != 0) begin : f_local_progress
        localparam integer f_LIMIT = 2 * f_MEM_BOUND + 5;
        localparam integer f_WAIT_W =
            (f_MEM_BOUND < 1) ? 1 : $clog2(f_MEM_BOUND + 2);
        localparam integer f_STALL_W = $clog2(f_LIMIT + 2);
        localparam logic [f_WAIT_W-1:0] f_WAIT_CAP = f_MEM_BOUND + 1;
        localparam logic [f_STALL_W-1:0] f_STALL_CAP = f_LIMIT + 1;

        logic [f_WAIT_W-1:0] f_wait_count, f_wait_next;
        logic [f_STALL_W-1:0] f_stall_count, f_stall_next;

        wire f_step_event =
            ((state == S_MAC) && src_hit && wgt_hit) ||
            (state == S_POST) ||
            (((state == S_BIAS) || (state == S_WRITE)) &&
             mem_valid && mem_ready);

        always_comb begin
            f_wait_next = 0;
            if (mem_valid && !mem_ready) begin
                f_wait_next = f_wait_count;
                if (f_wait_count < f_WAIT_CAP)
                    f_wait_next = f_wait_count + 1'b1;
            end

            f_stall_next = 0;
            if (busy && !f_step_event) begin
                f_stall_next = f_stall_count;
                if (f_stall_count < f_STALL_CAP)
                    f_stall_next = f_stall_count + 1'b1;
            end
        end

        always @(posedge clk) begin
            if (!resetn) begin
                f_wait_count <= 0;
                f_stall_count <= 0;
            end else begin
                f_wait_count <= f_wait_next;
                f_stall_count <= f_stall_next;

                // LPA1: Local progress excludes software aborts.
                assume (!soft_reset);

                // LPA2: Each request has at most f_MEM_BOUND wait samples.
                // With bound zero, every valid request is answered now.
                assume (f_wait_next <= f_MEM_BOUND);
            end
        end

        always @(posedge clk) begin
            if (f_past_valid && resetn) begin
                // LPH01: The memory-wait history is bounded.
                assert (f_wait_count <= f_MEM_BOUND);

                // LPH02: No old wait count survives outside a request.
                if (!mem_valid)
                    assert (f_wait_count == 0);

                // LPH03: Idle clears the event-gap history.
                if (state == S_IDLE)
                    assert (f_stall_count == 0);

                // LPH04: BIAS has no preceding non-event work.
                if (state == S_BIAS)
                    assert (f_stall_count == f_wait_count);

                // LPH05: POST is an event immediately before WRITE.
                if (state == S_WRITE)
                    assert (f_stall_count == f_wait_count);

                if (state == S_MAC) begin
                    // LPH06: A source miss can only start a fresh MAC.
                    if (!src_hit)
                        assert (f_stall_count == 0);

                    // LPH07: At most one source read preceded this phase.
                    if (src_hit && !wgt_hit)
                        assert (f_stall_count <= f_MEM_BOUND + 2);

                    // LPH08: Two reads can precede an executing MAC.
                    if (src_hit && wgt_hit)
                        assert (f_stall_count <= f_LIMIT - 1);
                end

                if (state == S_RD_SRC) begin
                    // LPH09: The source miss persists until its response.
                    assert (!src_hit);

                    // LPH10: One dispatch cycle precedes the source wait.
                    assert (f_stall_count == f_wait_count + 1);
                end

                if (state == S_RD_WGT) begin
                    // LPH11: Weight reads cannot lose the source hit.
                    assert (src_hit);

                    // LPH12: The weight miss persists until its response.
                    assert (!wgt_hit);

                    // LPH13: Source service plus two dispatches precede
                    // the current weight wait.
                    assert (f_stall_count <=
                            f_wait_count + f_MEM_BOUND + 3);
                end

                // LPH14: An executing MAC is the event preceding POST.
                if (state == S_POST)
                    assert (f_stall_count == 0);

                // LP1: Requested event-gap bound.
                assert (f_stall_count <= f_LIMIT);

                // LP2: Sharp sampled bound: the counter counts preceding
                // non-event busy samples, so event spacing is at most LIMIT.
                assert (f_stall_count < f_LIMIT);
            end
        end
    end
endgenerate
