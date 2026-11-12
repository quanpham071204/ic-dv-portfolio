`timescale 1ns/1ps
`include "uvm_macros.svh"

interface apb_if(input logic clk, input logic resetn);
    logic        psel;
    logic        penable;
    logic        pwrite;
    logic [11:0] paddr;
    logic [31:0] pwdata;
    logic [3:0]  pstrb;
    logic [2:0]  pprot;
    logic [31:0] prdata;
    logic        pready;
    logic        pslverr;

    // Observation-only DUT signals; no hierarchical RTL references.
    logic        busy;
    logic        irq;
    logic        mem_wait;
endinterface

interface mem_if(input logic clk, input logic resetn);
    logic        mem_valid;
    logic        mem_ready;
    logic [31:0] mem_addr;
    logic [31:0] mem_wdata;
    logic [3:0]  mem_wstrb;
    logic [31:0] mem_rdata;
    logic        busy;
endinterface

module nna_sva(apb_if apb, mem_if mem);
    import uvm_pkg::*;

    wire soft_write =
        apb.psel && apb.penable && apb.pready && apb.pwrite &&
        apb.paddr == 12'h000 && apb.pwdata[1];

    wire accepted_start =
        apb.psel && apb.penable && apb.pready && apb.pwrite &&
        apb.paddr == 12'h000 && apb.pwdata[0] &&
        !apb.pwdata[1] && !apb.busy;

    A1: assert property (
        @(posedge apb.clk) disable iff (!apb.resetn)
        mem.mem_valid |-> apb.busy
    ) else `uvm_error("A1", "Memory request without busy")

    A2: assert property (
        @(posedge apb.clk) disable iff (!apb.resetn)
        mem.mem_valid |-> mem.mem_addr[1:0] == 2'b00
    ) else `uvm_error("A2", "Unaligned memory request")

    A3: assert property (
        @(posedge apb.clk) disable iff (!apb.resetn)
        (mem.mem_valid && !mem.mem_ready) |=>
            ($past(soft_write) ||
             (mem.mem_valid &&
              $stable({mem.mem_addr, mem.mem_wdata, mem.mem_wstrb})))
    ) else `uvm_error("A3", "Waiting request changed or was withdrawn")

    A4_IDLE: assert property (
        @(posedge apb.clk) disable iff (!apb.resetn)
        !mem.mem_valid |-> mem.mem_wstrb == 4'b0000
    ) else `uvm_error("A4_IDLE", "Write strobes asserted without valid")

    A4_ONEHOT: assert property (
        @(posedge apb.clk) disable iff (!apb.resetn)
        $onehot0(mem.mem_wstrb)
    ) else `uvm_error("A4_ONEHOT", "More than one byte write strobe")

    A5: assert property (
        @(posedge apb.clk) disable iff (!apb.resetn)
        apb.pready && !apb.pslverr
    ) else `uvm_error("A5", "APB wait state or slave error")

    A6: assert property (
        @(posedge apb.clk) disable iff (!apb.resetn)
        soft_write |-> ##[1:4] (!apb.busy && !mem.mem_valid)
    ) else `uvm_error("A6", "Soft reset did not release the engine in four cycles")

    A7: assert property (
        @(posedge apb.clk) disable iff (!apb.resetn)
        $rose(apb.busy) |-> $past(accepted_start)
    ) else `uvm_error("A7", "Busy rose without a preceding accepted start")

    A8_SELECT: assert property (
        @(posedge apb.clk) disable iff (!apb.resetn)
        apb.penable |-> apb.psel
    ) else `uvm_error("A8_SELECT", "PENABLE without PSEL")

    A8_SETUP: assert property (
        @(posedge apb.clk) disable iff (!apb.resetn)
        (apb.psel && !apb.penable) |=>
            (apb.psel && apb.penable &&
             $stable({apb.paddr, apb.pwrite, apb.pwdata,
                      apb.pstrb, apb.pprot}))
    ) else `uvm_error("A8_SETUP", "APB setup not followed by stable access")

    A8_ACCESS: assert property (
        @(posedge apb.clk) disable iff (!apb.resetn)
        (apb.psel && apb.penable) |->
            ($past(apb.psel && !apb.penable) &&
             $stable({apb.paddr, apb.pwrite, apb.pwdata,
                      apb.pstrb, apb.pprot}))
    ) else `uvm_error("A8_ACCESS", "APB access without matching setup")
endmodule
