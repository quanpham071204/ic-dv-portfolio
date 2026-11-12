`timescale 1ns/1ps

module tb_top;
    import uvm_pkg::*;
    import nna_uvm_pkg::*;

    logic clk = 0;
    logic resetn = 0;

    always #5ns clk = ~clk;

    initial begin
        // Reset is held across rising edges and released on a falling edge.
        repeat (5) @(posedge clk);
        @(negedge clk);
        resetn = 1;
    end

    apb_if apb(clk, resetn);
    mem_if mem(clk, resetn);

    nna #(
        .TENSOR_BASE(32'h1000_0000),
        .TENSOR_RAM_BYTES(32'd65536)
    ) dut (
        .clk(clk),
        .resetn(resetn),
        .psel(apb.psel),
        .penable(apb.penable),
        .pwrite(apb.pwrite),
        .paddr(apb.paddr),
        .pwdata(apb.pwdata),
        .pstrb(apb.pstrb),
        .pprot(apb.pprot),
        .prdata(apb.prdata),
        .pready(apb.pready),
        .pslverr(apb.pslverr),
        .mem_valid(mem.mem_valid),
        .mem_ready(mem.mem_ready),
        .mem_addr(mem.mem_addr),
        .mem_wdata(mem.mem_wdata),
        .mem_wstrb(mem.mem_wstrb),
        .mem_rdata(mem.mem_rdata),
        .irq(apb.irq),
        .busy(apb.busy)
    );

    assign mem.busy = apb.busy;
    assign apb.mem_wait = mem.mem_valid && !mem.mem_ready;

    nna_sva assertions(apb, mem);

    initial begin
        uvm_config_db#(virtual apb_if)::set(null, "*", "apb_vif", apb);
        uvm_config_db#(virtual mem_if)::set(null, "*", "mem_vif", mem);
        uvm_top.set_timeout(1s, 0);
        run_test();
    end
endmodule
