// pico-nn-soc top level (SPEC section 4).
//
//   0x0000_0000  CPU RAM     32 KB   code, constants, data, stack
//   0x1000_0000  tensor RAM  64 KB   shared with the NNA through soc_tensor_mux
//   0x4000_0000  NNA registers (APB slave 0)
//   0x4000_1000  UART          (APB slave 1)
//
// PicoRV32 is RV32IM with the cycle counter and interrupts enabled. The NNA
// interrupt (level-high) is wired to irq[3]. An access to an address outside
// the four regions completes after one wait cycle, reads 0, and pulses
// `bus_miss`; the test bench allows only the two deliberate misses of the
// firmware self-test.
module soc_top #(
    parameter int unsigned CPU_RAM_WORD_BITS /* verilator public */ = 13, // 32 KB
    parameter int unsigned TENSOR_RAM_WORD_BITS /* verilator public */ = 14, // 64 KB
    parameter int unsigned USE_SRAM_MACROS /* verilator public */ = 0
) (
    input  logic clk,
    input  logic resetn,
    output logic uart_tx,
    output logic trap,
    output logic bus_miss
);

    localparam logic [31:0] TENSOR_BASE = 32'h1000_0000;
    localparam logic [31:0] STACK_TOP   = 32'd1 << (CPU_RAM_WORD_BITS + 2);

    // ---------------------------------------------------------------- CPU
    logic        cpu_valid /* verilator public_flat_rd */;
    logic        cpu_ready /* verilator public_flat_rd */;
    logic [31:0] cpu_addr  /* verilator public_flat_rd */;
    logic [31:0] cpu_wdata;
    logic [3:0]  cpu_wstrb;
    logic [31:0] cpu_rdata;
    logic        cpu_instr;
    logic [31:0] irq;

    logic        nna_irq;
    logic        nna_busy  /* verilator public_flat_rd */;

    assign irq = {28'd0, nna_irq, 3'b000};

    // Signals of the CPU that this design does not use.
    logic        nc_la_read, nc_la_write, nc_pcpi_valid, nc_trace_valid;
    logic [31:0] nc_la_addr, nc_la_wdata, nc_pcpi_insn, nc_pcpi_rs1;
    logic [31:0] nc_pcpi_rs2, nc_eoi;
    logic [3:0]  nc_la_wstrb;
    logic [35:0] nc_trace_data;

    picorv32 #(
        .ENABLE_COUNTERS   (1),
        .ENABLE_COUNTERS64 (1),
        .ENABLE_MUL        (0),
        .ENABLE_FAST_MUL   (1),
        .ENABLE_DIV        (1),
        .BARREL_SHIFTER    (1),
        .COMPRESSED_ISA    (0),
        .ENABLE_IRQ        (1),
        .ENABLE_IRQ_QREGS  (1),
        .ENABLE_IRQ_TIMER  (0),
        .LATCHED_IRQ       (32'hffff_fff7),   // irq[3] is level-sensitive
        .PROGADDR_RESET    (32'h0000_0000),
        .PROGADDR_IRQ      (32'h0000_0010),
        .STACKADDR         (STACK_TOP)
    ) u_cpu (
        .clk          (clk),
        .resetn       (resetn),
        .trap         (trap),
        .mem_valid    (cpu_valid),
        .mem_instr    (cpu_instr),
        .mem_ready    (cpu_ready),
        .mem_addr     (cpu_addr),
        .mem_wdata    (cpu_wdata),
        .mem_wstrb    (cpu_wstrb),
        .mem_rdata    (cpu_rdata),
        .mem_la_read  (nc_la_read),
        .mem_la_write (nc_la_write),
        .mem_la_addr  (nc_la_addr),
        .mem_la_wdata (nc_la_wdata),
        .mem_la_wstrb (nc_la_wstrb),
        .pcpi_valid   (nc_pcpi_valid),
        .pcpi_insn    (nc_pcpi_insn),
        .pcpi_rs1     (nc_pcpi_rs1),
        .pcpi_rs2     (nc_pcpi_rs2),
        .pcpi_wr      (1'b0),
        .pcpi_rd      (32'd0),
        .pcpi_wait    (1'b0),
        .pcpi_ready   (1'b0),
        .irq          (irq),
        .eoi          (nc_eoi),
        .trace_valid  (nc_trace_valid),
        .trace_data   (nc_trace_data)
    );

    // ------------------------------------------------------ address decode
    logic sel_ram;
    logic sel_tensor;
    logic sel_apb;
    logic sel_none;

    assign sel_ram    = (cpu_addr[31:CPU_RAM_WORD_BITS+2] == '0);
    assign sel_tensor = (cpu_addr[31:TENSOR_RAM_WORD_BITS+2] == TENSOR_BASE[31:TENSOR_RAM_WORD_BITS+2]);
    assign sel_apb    = (cpu_addr[31:16] == 16'h4000);
    assign sel_none   = !(sel_ram || sel_tensor || sel_apb);

    // ------------------------------------------------------------ CPU RAM
    logic        ram_ready;
    logic        ram_en;
    logic [31:0] ram_rdata;

    assign ram_en = cpu_valid && sel_ram && !ram_ready;

    always_ff @(posedge clk) begin
        if (!resetn) ram_ready <= 1'b0;
        else         ram_ready <= ram_en;
    end

    if (USE_SRAM_MACROS != 0) begin : g_cpu_sram
        soc_sram_bank #(
            .WORD_ADDR_BITS (CPU_RAM_WORD_BITS)
        ) u_cpu_ram (
            .clk(clk), .en(ram_en), .wstrb(cpu_wstrb),
            .addr(cpu_addr[CPU_RAM_WORD_BITS+1:2]),
            .wdata(cpu_wdata), .rdata(ram_rdata)
        );
    end else begin : g_cpu_ram
        soc_ram #(
            .WORD_ADDR_BITS (CPU_RAM_WORD_BITS)
        ) u_cpu_ram (
            .clk   (clk),
            .en    (ram_en),
            .wstrb (cpu_wstrb),
            .addr  (cpu_addr[CPU_RAM_WORD_BITS+1:2]),
            .wdata (cpu_wdata),
            .rdata (ram_rdata)
        );
    end

    // --------------------------------------------------------- tensor RAM
    logic        tc_ready;
    logic        nm_valid  /* verilator public_flat_rd */;
    logic        nm_ready  /* verilator public_flat_rd */;
    logic [31:0] nm_addr;
    logic [31:0] nm_wdata;
    logic [3:0]  nm_wstrb;
    logic        tram_en;
    logic [3:0]  tram_wstrb;
    logic [TENSOR_RAM_WORD_BITS-1:0] tram_addr;
    logic [31:0] tram_wdata;
    logic [31:0] tram_rdata;

    soc_tensor_mux #(
        .WORD_ADDR_BITS (TENSOR_RAM_WORD_BITS)
    ) u_tmux (
        .clk       (clk),
        .resetn    (resetn),
        .nna_busy  (nna_busy),
        .c_valid   (cpu_valid && sel_tensor),
        .c_ready   (tc_ready),
        .c_addr    (cpu_addr),
        .c_wdata   (cpu_wdata),
        .c_wstrb   (cpu_wstrb),
        .n_valid   (nm_valid),
        .n_ready   (nm_ready),
        .n_addr    (nm_addr),
        .n_wdata   (nm_wdata),
        .n_wstrb   (nm_wstrb),
        .ram_en    (tram_en),
        .ram_wstrb (tram_wstrb),
        .ram_addr  (tram_addr),
        .ram_wdata (tram_wdata)
    );

    if (USE_SRAM_MACROS != 0) begin : g_tensor_sram
        soc_sram_bank #(
            .WORD_ADDR_BITS (TENSOR_RAM_WORD_BITS)
        ) u_tensor_ram (
            .clk(clk), .en(tram_en), .wstrb(tram_wstrb), .addr(tram_addr),
            .wdata(tram_wdata), .rdata(tram_rdata)
        );
    end else begin : g_tensor_ram
        soc_ram #(
            .WORD_ADDR_BITS (TENSOR_RAM_WORD_BITS)
        ) u_tensor_ram (
            .clk   (clk),
            .en    (tram_en),
            .wstrb (tram_wstrb),
            .addr  (tram_addr),
            .wdata (tram_wdata),
            .rdata (tram_rdata)
        );
    end

    // ------------------------------------------------- APB bridge + slaves
    logic        apb_ready;
    logic [31:0] apb_rdata;
    logic        apb_miss;
    logic [1:0]  psel    /* verilator public_flat_rd */;
    logic        penable /* verilator public_flat_rd */;
    logic        pwrite  /* verilator public_flat_rd */;
    logic [11:0] paddr   /* verilator public_flat_rd */;
    logic [31:0] pwdata  /* verilator public_flat_rd */;
    logic [3:0]  pstrb;
    logic [2:0]  pprot;
    logic [31:0] prdata_nna;
    logic        pready_nna;
    logic        pslverr_nna;
    logic [31:0] prdata_uart;
    logic        pready_uart;
    logic        pslverr_uart;

    soc_apb_bridge u_bridge (
        .clk         (clk),
        .resetn      (resetn),
        .m_valid     (cpu_valid && sel_apb),
        .m_ready     (apb_ready),
        .m_addr      (cpu_addr),
        .m_wdata     (cpu_wdata),
        .m_wstrb     (cpu_wstrb),
        .m_rdata     (apb_rdata),
        .psel        (psel),
        .penable     (penable),
        .pwrite      (pwrite),
        .paddr       (paddr),
        .pwdata      (pwdata),
        .pstrb       (pstrb),
        .pprot       (pprot),
        .prdata0     (prdata_nna),
        .pready0     (pready_nna),
        .prdata1     (prdata_uart),
        .pready1     (pready_uart),
        .decode_miss (apb_miss)
    );

    nna #(
        .TENSOR_BASE      (TENSOR_BASE),
        .TENSOR_RAM_BYTES (32'd1 << (TENSOR_RAM_WORD_BITS + 2))
    ) u_nna (
        .clk       (clk),
        .resetn    (resetn),
        .psel      (psel[0]),
        .penable   (penable),
        .pwrite    (pwrite),
        .paddr     (paddr),
        .pwdata    (pwdata),
        .pstrb     (pstrb),
        .pprot     (pprot),
        .prdata    (prdata_nna),
        .pready    (pready_nna),
        .pslverr   (pslverr_nna),
        .mem_valid (nm_valid),
        .mem_ready (nm_ready),
        .mem_addr  (nm_addr),
        .mem_wdata (nm_wdata),
        .mem_wstrb (nm_wstrb),
        .mem_rdata (tram_rdata),
        .irq       (nna_irq),
        .busy      (nna_busy)
    );

    soc_uart_tx u_uart (
        .clk     (clk),
        .resetn  (resetn),
        .psel    (psel[1]),
        .penable (penable),
        .pwrite  (pwrite),
        .paddr   (paddr),
        .pwdata  (pwdata),
        .pstrb   (pstrb),
        .pprot   (pprot),
        .prdata  (prdata_uart),
        .pready  (pready_uart),
        .pslverr (pslverr_uart),
        .tx      (uart_tx)
    );

    // ------------------------------------------------ unmapped addresses
    logic none_ready;

    always_ff @(posedge clk) begin
        if (!resetn) none_ready <= 1'b0;
        else         none_ready <= cpu_valid && sel_none && !none_ready;
    end

    assign bus_miss = none_ready || apb_miss;

    // ------------------------------------------------- CPU response mux
    // At most one of the ready signals is 1 in any cycle, because cpu_addr
    // selects exactly one region and stays stable while cpu_valid is 1.
    // The signals marked "verilator public_flat_rd" in this file are read by
    // the test bench monitors; the marks do not change the hardware.
    assign cpu_ready = ram_ready || tc_ready || apb_ready || none_ready;

    always_comb begin
        if (ram_ready)      cpu_rdata = ram_rdata;
        else if (tc_ready)  cpu_rdata = tram_rdata;
        else if (apb_ready) cpu_rdata = apb_rdata;
        else                cpu_rdata = 32'd0;
    end

    logic unused;
    assign unused = &{1'b0, cpu_instr, pslverr_nna, pslverr_uart,
                      nc_la_read, nc_la_write, nc_la_addr, nc_la_wdata,
                      nc_la_wstrb, nc_pcpi_valid, nc_pcpi_insn, nc_pcpi_rs1,
                      nc_pcpi_rs2, nc_eoi, nc_trace_valid, nc_trace_data};

endmodule
