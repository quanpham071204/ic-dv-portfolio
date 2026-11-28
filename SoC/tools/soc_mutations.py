#!/usr/bin/env python3
"""Mutation audit of the SoC test bench (milestone M4).

For each entry of MUTANTS the script copies the SoC tree to a scratch
directory, replaces one piece of RTL text (one deliberate bug), builds the
simulation and runs `make soc-test`. It then reports, per mutant:

  BUILD     the mutant did not build (Verilator or the C++ compiler refused
            it). This says nothing about the test bench and is not counted
            as "caught".
  CAUGHT    the simulation ran and the test bench printed RESULT: FAIL.
  SURVIVED  the simulation ran and the test bench printed RESULT: PASS.

A run with zero simulations executed is an error, never a success (see L16
in SO-TAY-HOC.md).

Usage (from the SoC directory):
    python3 tools/soc_mutations.py [--jobs N] [--only ID,ID] [--workdir DIR]
"""
import argparse
import concurrent.futures
import os
import shutil
import subprocess
import sys
import tempfile

MUX = "rtl/soc/soc_tensor_mux.sv"
BRIDGE = "rtl/soc/soc_apb_bridge.sv"
UART = "rtl/soc/soc_uart_tx.sv"
TOP = "rtl/soc/soc_top.sv"

# (id, file, original text, mutated text, what the bug is)
MUTANTS = [
    # ---- tensor RAM arbiter
    ("A01", MUX, "assign c_req = !nna_busy && c_valid && !c_ready;",
     "assign c_req = c_valid && !c_ready;",
     "CPU request is not held back while the NNA is busy"),
    ("A02", MUX, "assign ram_addr  = nna_busy ? n_addr[WORD_ADDR_BITS+1:2] : c_addr[WORD_ADDR_BITS+1:2];",
     "assign ram_addr  = nna_busy ? c_addr[WORD_ADDR_BITS+1:2] : n_addr[WORD_ADDR_BITS+1:2];",
     "address mux selects the wrong master"),
    ("A03", MUX, "assign ram_wstrb = nna_busy ? n_wstrb : c_wstrb;",
     "assign ram_wstrb = c_wstrb;",
     "write strobes always come from the CPU"),
    ("A04", MUX, "assign ram_wdata = nna_busy ? n_wdata : c_wdata;",
     "assign ram_wdata = c_wdata;",
     "write data always comes from the CPU"),
    ("A05", MUX, "assign n_req = nna_busy  && n_valid && !n_ready;",
     "assign n_req = nna_busy  && n_valid;",
     "NNA request is not masked during its own response cycle"),
    ("A06", MUX, "assign c_req = !nna_busy && c_valid && !c_ready;",
     "assign c_req = !nna_busy && c_valid;",
     "CPU request is not masked during its own response cycle"),
    ("A07", MUX, "c_ready <= c_req;\n            n_ready <= n_req;",
     "c_ready <= c_req || n_req;\n            n_ready <= n_req;",
     "response of an NNA access is also given to the CPU"),
    ("A08", MUX, "c_ready <= c_req;\n            n_ready <= n_req;",
     "c_ready <= c_req;\n            n_ready <= n_req || c_req;",
     "response of a CPU access is also given to the NNA"),
    ("A09", MUX, "assign ram_en    = n_req || c_req;",
     "assign ram_en    = c_req;",
     "RAM is not enabled for NNA accesses"),
    ("A10", MUX, "assign c_req = !nna_busy && c_valid && !c_ready;",
     "assign c_req = !(nna_busy && n_valid) && c_valid && !c_ready;",
     "CPU may use the RAM between two NNA accesses of one run"),
    ("A11", MUX, "assign ram_addr  = nna_busy ? n_addr[WORD_ADDR_BITS+1:2] : c_addr[WORD_ADDR_BITS+1:2];",
     "assign ram_addr  = nna_busy ? n_addr[WORD_ADDR_BITS+1:2] : {1'b0, c_addr[WORD_ADDR_BITS:2]};",
     "CPU address loses its top bit (upper 32 KB aliases the lower)"),
    ("A12", MUX, "assign ram_wstrb = nna_busy ? n_wstrb : c_wstrb;",
     "assign ram_wstrb = nna_busy ? n_wstrb : {c_wstrb[0], c_wstrb[1], c_wstrb[2], c_wstrb[3]};",
     "CPU byte lanes reversed"),
    # ---- native-to-APB bridge
    ("B01", BRIDGE, "B_IDLE:   if (m_valid)     state <= B_SETUP;",
     "B_IDLE:   if (m_valid)     state <= B_ACCESS;",
     "SETUP phase skipped (PENABLE in the first cycle of a transfer)"),
    ("B02", BRIDGE, "assign penable = (state == B_ACCESS);",
     "assign penable = active;",
     "PENABLE already high in the SETUP phase"),
    ("B03", BRIDGE, "assign pwrite  = |m_wstrb;",
     "assign pwrite  = &m_wstrb;",
     "a write with only some byte strobes is turned into a read"),
    ("B04", BRIDGE, "assign psel    = {active && hit1, active && hit0};",
     "assign psel    = {active && hit0, active && hit1};",
     "slave select lines swapped"),
    ("B05", BRIDGE, "assign m_rdata     = hit0 ? prdata0 : (hit1 ? prdata1 : 32'd0);",
     "assign m_rdata     = hit0 ? prdata1 : (hit1 ? prdata0 : 32'd0);",
     "read data taken from the wrong slave"),
    ("B06", BRIDGE, "assign m_ready     = (state == B_ACCESS) && slave_ready;",
     "assign m_ready     = (state == B_ACCESS);",
     "PREADY ignored"),
    ("B07", BRIDGE, "assign m_ready     = (state == B_ACCESS) && slave_ready;",
     "assign m_ready     = active && slave_ready;",
     "CPU gets ready already in the SETUP phase"),
    ("B08", BRIDGE, "assign psel    = {active && hit1, active && hit0};",
     "assign psel    = {(state == B_SETUP) && hit1, (state == B_SETUP) && hit0};",
     "PSEL dropped in the ACCESS phase"),
    ("B09", BRIDGE, "assign hit1   = (m_addr[15:12] == 4'h1);",
     "assign hit1   = (m_addr[15:12] != 4'h0);",
     "UART also answers every other peripheral offset"),
    ("B10", BRIDGE, "assign paddr   = m_addr[11:0];",
     "assign paddr   = {m_addr[11:3], 3'b000};",
     "register offset loses bit 2"),
    ("B11", BRIDGE, "B_ACCESS: if (slave_ready) state <= B_IDLE;",
     "B_ACCESS: if (slave_ready) state <= B_SETUP;",
     "bridge starts a second transfer right after the first"),
    # ---- UART
    ("U01", UART, "shreg     <= {1'b1, pwdata[7:0], 1'b0};",
     "shreg     <= {1'b1, pwdata[0], pwdata[1], pwdata[2], pwdata[3], pwdata[4], pwdata[5], pwdata[6], pwdata[7], 1'b0};",
     "data bits sent most significant first"),
    ("U02", UART, "shreg     <= {1'b1, pwdata[7:0], 1'b0};",
     "shreg     <= {1'b0, pwdata[7:0], 1'b0};",
     "stop bit is 0"),
    ("U03", UART, "bits_left <= bits_left - 4'd1;\n                    cnt       <= div_eff - 16'd1;",
     "bits_left <= bits_left - 4'd1;\n                    cnt       <= div_eff;",
     "every bit after the start bit is one cycle too long"),
    ("U04", UART, "assign div_eff = (clkdiv < 16'd2) ? 16'd2 : clkdiv;",
     "assign div_eff = (clkdiv < 16'd1) ? 16'd1 : clkdiv;",
     "CLKDIV = 1 is not raised to 2"),
    ("U05", UART, "end else if (wr && paddr == ADDR_TXDATA) begin",
     "end\n            if (wr && paddr == ADDR_TXDATA) begin",
     "TXDATA write while busy is not ignored"),
    ("U06", UART, "ADDR_STATUS: prdata = {31'd0, tx_busy};",
     "ADDR_STATUS: prdata = {30'd0, tx_busy, 1'b0};",
     "tx_busy reported in bit 1 instead of bit 0"),
    ("U07", UART, "clkdiv    <= 16'd4;",
     "clkdiv    <= 16'd5;",
     "wrong CLKDIV reset value"),
    ("U08", UART, "if (wr && paddr == ADDR_CLKDIV) begin",
     "if (wr && paddr == ADDR_STATUS) begin",
     "CLKDIV cannot be written"),
    ("U09", UART, "bits_left <= 4'd10;",
     "bits_left <= 4'd9;",
     "tx_busy falls at the start of the stop bit instead of its end"),
    ("U10", UART, "ADDR_CLKDIV: prdata = {16'd0, clkdiv};",
     "ADDR_CLKDIV: prdata = {16'd0, div_eff};",
     "CLKDIV reads back the clamped value, not the written one"),
    ("U11", UART, "assign wr      = psel && penable && pwrite;",
     "assign wr      = psel && pwrite;",
     "write taken in the SETUP phase as well"),
    # ---- top level
    ("T01", TOP, "assign irq = {28'd0, nna_irq, 3'b000};",
     "assign irq = {27'd0, nna_irq, 4'b0000};",
     "NNA interrupt wired to irq[4]"),
    ("T02", TOP, ".LATCHED_IRQ       (32'hffff_fff7),   // irq[3] is level-sensitive",
     ".LATCHED_IRQ       (32'hffff_ffff),",
     "irq[3] treated as edge-latched although the source is a level"),
    ("T03", TOP, "if (ram_ready)      cpu_rdata = ram_rdata;\n        else if (tc_ready)  cpu_rdata = tram_rdata;\n        else if (apb_ready) cpu_rdata = apb_rdata;",
     "if (ram_ready)      cpu_rdata = ram_rdata;\n        else if (tc_ready)  cpu_rdata = apb_rdata;\n        else if (apb_ready) cpu_rdata = tram_rdata;",
     "read data of tensor RAM and peripherals swapped"),
    ("T04", TOP, ".addr  (cpu_addr[CPU_RAM_WORD_BITS+1:2]),",
     ".addr  ({1'b0, cpu_addr[CPU_RAM_WORD_BITS:2]}),",
     "CPU RAM address loses its top bit (upper 16 KB aliases the lower)"),
    ("T05", TOP, ".mem_rdata (tram_rdata),",
     ".mem_rdata (ram_rdata),",
     "NNA reads the CPU RAM output instead of the tensor RAM"),
    ("T06", TOP, "assign sel_apb    = (cpu_addr[31:16] == 16'h4000);",
     "assign sel_apb    = (cpu_addr[31:28] == 4'h4);",
     "peripheral region decoded from 4 address bits only"),
    ("T07", TOP, ".psel      (psel[0]),",
     ".psel      (psel[0] || psel[1]),",
     "NNA is also selected by UART accesses"),
    # ---- variants of the mutants that -Wall rejects at build time (unused
    #      signal): same bug, written so that the design still builds
    ("A03b", MUX, "assign ram_wstrb = nna_busy ? n_wstrb : c_wstrb;",
     "assign ram_wstrb = nna_busy ? c_wstrb : n_wstrb;",
     "write strobes taken from the wrong master"),
    ("A04b", MUX, "assign ram_wdata = nna_busy ? n_wdata : c_wdata;",
     "assign ram_wdata = nna_busy ? c_wdata : n_wdata;",
     "write data taken from the wrong master"),
    ("A11b", MUX, "assign ram_addr  = nna_busy ? n_addr[WORD_ADDR_BITS+1:2] : c_addr[WORD_ADDR_BITS+1:2];",
     "assign ram_addr  = nna_busy ? n_addr[WORD_ADDR_BITS+1:2] : (c_addr[WORD_ADDR_BITS+1:2] & {1'b0, {(WORD_ADDR_BITS-1){1'b1}}});",
     "CPU address loses its top bit (upper 32 KB aliases the lower)"),
    ("B08b", BRIDGE, "assign psel    = {active && hit1, active && hit0};",
     "assign psel    = {active && !penable && hit1, active && !penable && hit0};",
     "PSEL dropped in the ACCESS phase"),
    ("U11b", UART, "assign wr      = psel && penable && pwrite;",
     "assign wr      = psel && (penable || pwrite) && pwrite;",
     "write taken in the SETUP phase as well"),
    ("B10b", BRIDGE, "assign paddr   = m_addr[11:0];",
     "assign paddr   = m_addr[11:0] & 12'hffb;",
     "register offset loses bit 2"),
]


def run(cmd, cwd, timeout):
    try:
        p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=timeout, text=True, errors="replace")
        return p.returncode, p.stdout
    except subprocess.TimeoutExpired as e:
        out = e.stdout if isinstance(e.stdout, str) else (e.stdout or b"").decode(errors="replace")
        return 124, out + "\n[wall-clock timeout]\n"


def one(mut, src, workdir):
    mid, path, old, new, what = mut
    dst = os.path.join(workdir, mid)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("build", "build-*", "__pycache__", "obj_dir"))
    full = os.path.join(dst, path)
    with open(full) as f:
        text = f.read()
    if text.count(old) != 1:
        return mid, "ERROR", "original text found %d times in %s" % (text.count(old), path), what
    with open(full, "w") as f:
        f.write(text.replace(old, new))

    rc, out = run(["make", "soc-build"], dst, 900)
    if rc != 0:
        tail = [l for l in out.splitlines() if "rror" in l][:1]
        return mid, "BUILD", (tail[0].strip() if tail else "build failed")[:150], what

    rc, out = run(["make", "soc-test"], dst, 900)
    with open(os.path.join(workdir, mid + ".log"), "w") as f:
        f.write(out)
    lines = out.splitlines()
    result = [l for l in lines if l.startswith("RESULT:")]
    fails = [l for l in lines if l.startswith("FAIL")]
    if result and "PASS" in result[-1] and rc == 0:
        status, why = "SURVIVED", ""
    elif result and "FAIL" in result[-1] and rc != 0:
        status, why = "CAUGHT", (fails[0] if fails else result[-1])
    else:
        status, why = "ERROR", "no RESULT line (rc=%d)" % rc
    shutil.rmtree(dst, ignore_errors=True)
    return mid, status, why[:170], what


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--only", default="")
    ap.add_argument("--workdir", default="")
    args = ap.parse_args()

    src = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    workdir = args.workdir or tempfile.mkdtemp(prefix="soc-mut-")
    os.makedirs(workdir, exist_ok=True)
    only = set(x for x in args.only.split(",") if x)
    todo = [m for m in MUTANTS if not only or m[0] in only]
    ids = [m[0] for m in MUTANTS]
    assert len(ids) == len(set(ids)), "duplicate mutant id"

    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as ex:
        for mid, status, why, what in ex.map(lambda m: one(m, src, workdir), todo):
            results[mid] = (status, why, what)
            print("%-4s %-8s %s%s" % (mid, status, what, ("  <- " + why) if why else ""), flush=True)

    count = {k: sum(1 for s, _, _ in results.values() if s == k) for k in ("CAUGHT", "SURVIVED", "BUILD", "ERROR")}
    simulated = count["CAUGHT"] + count["SURVIVED"]
    print("\nMUTANTS total=%d simulated=%d caught=%d survived=%d build_errors=%d script_errors=%d"
          % (len(todo), simulated, count["CAUGHT"], count["SURVIVED"], count["BUILD"], count["ERROR"]))
    if count["SURVIVED"]:
        print("survivors: " + " ".join(sorted(k for k, v in results.items() if v[0] == "SURVIVED")))
    print("logs: " + workdir)
    if simulated == 0 or count["ERROR"]:
        print("AUDIT INVALID: nothing was simulated or the script failed on a mutant")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
