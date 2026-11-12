// MODE 0: safety and covers. MODE 1: small whole-run BMC cross-check.
// Local progress is selected separately by nna_engine.f_LOCAL_PROGRESS.
module nna_formal #(
    parameter integer MODE      = 0,
    parameter integer MAX_HW    = 4,
    parameter integer MAX_CH    = 4,
    parameter integer MEM_BOUND = 2,
    parameter integer MAX_BUSY  = 4096
) (
    input logic        clk,
    input logic        resetn,
    input logic        psel,
    input logic        penable,
    input logic        pwrite,
    input logic [11:0] paddr,
    input logic [31:0] pwdata,
    input logic [3:0]  pstrb,
    input logic [2:0]  pprot,
    input logic        mem_ready,
    input logic [31:0] mem_rdata
);

    localparam logic [31:0] TENSOR_BASE = 32'h1000_0000;
    localparam logic [31:0] TENSOR_RAM_BYTES = 32'd65536;

    logic [31:0] prdata;
    logic pready, pslverr;
    logic mem_valid;
    logic [31:0] mem_addr, mem_wdata;
    logic [3:0] mem_wstrb;
    logic irq, busy;

    nna #(
        .TENSOR_BASE(TENSOR_BASE),
        .TENSOR_RAM_BYTES(TENSOR_RAM_BYTES)
    ) dut (
        .clk(clk),
        .resetn(resetn),
        .psel(psel),
        .penable(penable),
        .pwrite(pwrite),
        .paddr(paddr),
        .pwdata(pwdata),
        .pstrb(pstrb),
        .pprot(pprot),
        .prdata(prdata),
        .pready(pready),
        .pslverr(pslverr),
        .mem_valid(mem_valid),
        .mem_ready(mem_ready),
        .mem_addr(mem_addr),
        .mem_wdata(mem_wdata),
        .mem_wstrb(mem_wstrb),
        .mem_rdata(mem_rdata),
        .irq(irq),
        .busy(busy)
    );

    wire wr = psel && penable && pwrite;
    wire ctrl_wr = wr && (paddr == 12'h000);
    wire sr = ctrl_wr && pwdata[1];
    wire st = ctrl_wr && !pwdata[1] && pwdata[0];
    wire completed_write =
        mem_valid && mem_ready && (mem_wstrb != 0);

    reg past_valid = 1'b0;
    logic prev_resetn, prev_setup, prev_access;
    logic [11:0] prev_paddr;
    logic prev_pwrite;
    logic [31:0] prev_pwdata;
    logic [3:0] prev_pstrb;
    logic [2:0] prev_pprot;
    logic prev_busy, prev_sr, prev_st, prev_stall;
    logic prev_completed_write;
    logic [31:0] prev_mem_addr, prev_mem_wdata;
    logic [3:0] prev_mem_wstrb;

    initial assume (!resetn);

    always @(posedge clk) begin
        // A1: Exactly the first sampled cycle is in reset.
        if (!past_valid) begin
            assume (!resetn);
            assume (!penable);
        end else begin
            assume (resetn);

            // A2: Setup/access pairing and stable APB payload.
            if (prev_setup) begin
                assume (psel && penable);
                assume (paddr == prev_paddr);
                assume (pwrite == prev_pwrite);
                assume (pwdata == prev_pwdata);
                assume (pstrb == prev_pstrb);
                assume (pprot == prev_pprot);
            end
            if (psel && penable)
                assume (prev_setup);
            if (prev_access)
                assume (!penable);
        end
        assume (!penable || psel);

        past_valid <= 1'b1;
        prev_resetn <= resetn;
        prev_setup <= psel && !penable;
        prev_access <= psel && penable;
        prev_paddr <= paddr;
        prev_pwrite <= pwrite;
        prev_pwdata <= pwdata;
        prev_pstrb <= pstrb;
        prev_pprot <= pprot;
        prev_busy <= busy;
        prev_sr <= sr;
        prev_st <= st;
        prev_stall <= mem_valid && !mem_ready;
        prev_completed_write <= completed_write;
        prev_mem_addr <= mem_addr;
        prev_mem_wdata <= mem_wdata;
        prev_mem_wstrb <= mem_wstrb;
    end

    generate
        if (MODE == 0) begin : g_safety
            always @(posedge clk) begin
                if (past_valid && resetn) begin
                    // S1: APB always responds without an error.
                    assert (pready);
                    assert (!pslverr);

                    // S2: Memory requests belong to an active run.
                    assert (!mem_valid || busy);

                    // S3: Aligned requests and zero-or-one-hot strobes.
                    if (mem_valid)
                        assert (mem_addr[1:0] == 0);
                    assert (
                        (mem_wstrb == 4'b0000) ||
                        (mem_wstrb == 4'b0001) ||
                        (mem_wstrb == 4'b0010) ||
                        (mem_wstrb == 4'b0100) ||
                        (mem_wstrb == 4'b1000)
                    );
                    if (!mem_valid)
                        assert (mem_wstrb == 0);

                    if (prev_resetn) begin
                        // S4: Only soft reset may withdraw a stalled request.
                        if (prev_stall && !prev_sr) begin
                            assert (mem_valid);
                            assert (mem_addr == prev_mem_addr);
                            assert (mem_wdata == prev_mem_wdata);
                            assert (mem_wstrb == prev_mem_wstrb);
                        end

                        // S5: Soft reset releases the engine in one cycle.
                        if (prev_sr) begin
                            assert (!busy);
                            assert (!mem_valid);
                        end

                        // S6: Busy rises only after an idle start write.
                        if (!prev_busy && busy)
                            assert (prev_st);

                        // S7: Busy falls only after reset or an output write.
                        if (prev_busy && !busy)
                            assert (prev_sr || prev_completed_write);
                    end
                end
            end

            logic run_seen;
            logic [1:0] output_writes;

            // Observe a run through ports; no configuration/status shadow
            // is needed to cover a run that writes exactly one output byte.
            always @(posedge clk) begin
                if (!resetn) begin
                    run_seen <= 1'b0;
                    output_writes <= 0;
                end else if (sr || (st && !busy)) begin
                    run_seen <= 1'b0;
                    output_writes <= 0;
                end else if (past_valid && !prev_busy && busy) begin
                    run_seen <= 1'b1;
                    output_writes <= 0;
                end else if (run_seen && completed_write) begin
                    if (output_writes < 2)
                        output_writes <= output_writes + 1'b1;
                end
            end

            always @(posedge clk) begin
                if (past_valid && resetn && prev_resetn) begin
                    // C1: An accepted run completes after one byte write.
                    cover (
                        run_seen && !busy && !mem_valid &&
                        (output_writes == 1) &&
                        (paddr == 12'h004) &&
                        (prdata == 32'h0000_0002)
                    );

                    // C2: An idle start is rejected with error and done.
                    // A legal accepted start would instead raise busy.
                    cover (
                        prev_st && !prev_busy && !busy && !mem_valid &&
                        (paddr == 12'h004) &&
                        (prdata == 32'h0000_0006)
                    );
                end
            end
        end else if (MODE == 1) begin : g_run
            localparam integer WAIT_W =
                (MEM_BOUND < 1) ? 1 : $clog2(MEM_BOUND + 2);
            localparam integer BUSY_W =
                (MAX_BUSY < 1) ? 1 : $clog2(MAX_BUSY + 2);
            localparam logic [WAIT_W-1:0] WAIT_LIMIT = MEM_BOUND + 1;
            localparam logic [BUSY_W-1:0] BUSY_LIMIT = MAX_BUSY + 1;

            logic [WAIT_W-1:0] wait_count, wait_next;
            logic [BUSY_W-1:0] busy_count, busy_next;

            // P1-only APB monitors implement A5 at idle start attempts.
            // These are not safety/readback shadows and are not used by
            // the inductive safety task.
            logic [5:0] limit_height, limit_width, limit_cout;
            logic [9:0] limit_cin;

            always_comb begin
                wait_next = 0;
                if (mem_valid && !mem_ready) begin
                    wait_next = wait_count;
                    if (wait_count < WAIT_LIMIT)
                        wait_next = wait_count + 1'b1;
                end

                busy_next = 0;
                if (busy) begin
                    busy_next = busy_count;
                    if (busy_count < BUSY_LIMIT)
                        busy_next = busy_count + 1'b1;
                end
            end

            always @(posedge clk) begin
                // A3: Progress runs cannot be aborted by soft reset.
                assume (!sr);

                if (!resetn) begin
                    wait_count <= 0;
                    busy_count <= 0;
                    limit_height <= 0;
                    limit_width <= 0;
                    limit_cin <= 0;
                    limit_cout <= 0;
                end else begin
                    wait_count <= wait_next;
                    busy_count <= busy_next;

                    if (wr && !busy) begin
                        case (paddr)
                            12'h018: begin
                                limit_width <= pwdata[5:0];
                                limit_height <= pwdata[13:8];
                            end
                            12'h01c: begin
                                limit_cin <= pwdata[9:0];
                                limit_cout <= pwdata[21:16];
                            end
                            default: begin end
                        endcase
                    end

                    // A4: At most MEM_BOUND consecutive stalled samples.
                    assume (wait_next <= MEM_BOUND);

                    // A5: Bound dimensions at every idle start attempt.
                    if (st && !busy) begin
                        assume (limit_height <= MAX_HW);
                        assume (limit_width <= MAX_HW);
                        assume (limit_cin <= MAX_CH);
                        assume (limit_cout <= MAX_CH);
                    end

                    // P1: No run exceeds MAX_BUSY busy samples.
                    if (past_valid)
                        assert (busy_next <= MAX_BUSY);
                end
            end
        end
    endgenerate
endmodule

// Separate register-block proof prevents the engine's configuration
// assumptions from masking failures of the register-block guarantees.
// APB traffic and busy are unrestricted here; only finish => busy is
// assumed by nna_regs_props.svh.
module nna_regs_formal (
    input logic        clk,
    input logic        resetn,
    input logic        psel,
    input logic        penable,
    input logic        pwrite,
    input logic [11:0] paddr,
    input logic [31:0] pwdata,
    input logic [3:0]  pstrb,
    input logic [2:0]  pprot,
    input logic        busy,
    input logic        finish
);
    reg f_past_valid = 1'b0;

    initial assume (!resetn);

    always @(posedge clk) begin
        if (!f_past_valid)
            assume (!resetn);
        else
            assume (resetn);
        f_past_valid <= 1'b1;
    end

    nna_regs u_regs (
        .clk(clk),
        .resetn(resetn),
        .psel(psel),
        .penable(penable),
        .pwrite(pwrite),
        .paddr(paddr),
        .pwdata(pwdata),
        .pstrb(pstrb),
        .pprot(pprot),
        .prdata(),
        .pready(),
        .pslverr(),
        .irq(),
        .src_addr(),
        .wgt_addr(),
        .bias_addr(),
        .dst_addr(),
        .width(),
        .height(),
        .cin(),
        .cout(),
        .kernel(),
        .shift(),
        .relu(),
        .pool(),
        .start(),
        .soft_reset(),
        .busy(busy),
        .finish(finish)
    );
endmodule
