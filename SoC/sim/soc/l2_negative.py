#!/usr/bin/env python3
"""Exercise Level 2 boundary failures using disposable sources and builds.

Run from SoC/: make soc-build-l2 && python3 sim/soc/l2_negative.py
No tracked source or normal build product is changed.
"""
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build"


def run(args, expected=0):
    result = subprocess.run(args, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)
    if result.returncode != expected:
        raise RuntimeError(f"{args}: expected exit {expected}, got {result.returncode}\n"
                           + result.stdout)
    return result.stdout


def firmware(directory, source):
    main = directory / "main.c"
    main.write_text(source)
    prefix = os.environ.get("RISCV_PREFIX", "riscv64-unknown-elf-")
    run([prefix + "gcc", "-O2", "-march=rv32im", "-mabi=ilp32", "-ffreestanding",
         "-nostdlib", "-std=c99", "-Wall", "-Wextra", "-Werror", "-Imodel", "-Ifw",
         "-Idata/mnist", "-DFW_L2", "-DTENSOR_RAM_WORD_BITS=12", "-c", str(main),
         "-o", str(directory / "main.o")])
    run([prefix + "ld", "-m", "elf32lriscv", "--no-warn-rwx-segments", "-T",
         "fw/link-l2.ld", str(BUILD / "fw-l2/start.o"), str(directory / "main.o"),
         "-o", str(directory / "firmware.elf")])
    binary = directory / "firmware.bin"
    run([prefix + "objcopy", "-O", "binary", str(directory / "firmware.elf"), str(binary)])
    return binary


def simulate(executable, binary, expected):
    return run([str(executable), "--l2", "--fw", str(binary), "--data", "data/mnist",
                "--images", "2", "--cimages", "0", "--quiet"], expected)


def main():
    source = (ROOT / "fw/main.c").read_text()
    bench = (ROOT / "sim/soc/tb_soc.cpp").read_text()
    with tempfile.TemporaryDirectory(prefix="soc-l2-negative-") as temporary:
        directory = Path(temporary)
        # Move the input image in both firmware and bench beyond the real RAM.
        binary = firmware(directory, source.replace(
            "{ MNIST_ADDR_IMG, MNIST_ADDR_W1,", "{ (TENSOR_BASE + 0x4000u), MNIST_ADDR_W1,", 1))
        bad_bench = directory / "tb_soc.cpp"
        bad_bench.write_text(bench.replace(
            "tram_w8(MNIST_OFF_IMG + i, img[i])", "tram_w8(0x4000u + i, img[i])", 1))
        rtl = ["rtl/soc/soc_top.sv", "rtl/soc/soc_ram.sv", "rtl/soc/soc_tensor_mux.sv",
               "rtl/soc/soc_apb_bridge.sv", "rtl/soc/soc_uart_tx.sv", "rtl/soc/soc_sram_bank.sv",
               "sim/sram/sky130_sram_2kbyte_1rw1r_32x512_8.sv", "rtl/nna.sv",
               "rtl/nna_regs.sv", "rtl/nna_engine.sv", "rtl/third_party/picorv32.v"]
        run([os.environ.get("VERILATOR", "verilator"), "-Wall", "--timescale", "1ns/1ps",
             "--cc", "--exe", "--build", "-O3", "--top-module", "soc_top",
             "-GCPU_RAM_WORD_BITS=12", "-GTENSOR_RAM_WORD_BITS=12", "-GUSE_SRAM_MACROS=1",
             "--Mdir", str(directory / "soc"), "-CFLAGS",
             f"-I{ROOT}/model -I{ROOT}/fw -I{ROOT}/data/mnist -I{ROOT}/sim/soc -O2",
             "rtl/soc/soc_lint.vlt", *rtl, str(bad_bench), str(ROOT / "model/nna_ref.c")])
        output = simulate(directory / "soc/Vsoc_top", binary, 2)
        expected = "tensor RAM range offset=0x00004000 bytes=1 outside 16384 bytes"
        if expected not in output:
            raise RuntimeError(output)
        print("PASS boundary: " + expected)

        # Real CPU transactions: read must be zero and write must not alias word 0.
        probe = '''
    {
        uint32_t before = REG32(TENSOR_BASE);
        REG32(TENSOR_BASE + 0x4000u) = ~before;
        uint32_t value = REG32(TENSOR_BASE + 0x4000u);
        put_str("BOUNDARY read=");
        put_dec(value);
        put_str(" alias=");
        put_dec(REG32(TENSOR_BASE) == before);
        put_char('\\n');
    }
'''
        binary = firmware(directory, source.replace(
            '    put_str("BOOT pico-nn-soc\\n");',
            '    put_str("BOOT pico-nn-soc\\n");' + probe, 1))
        output = simulate(BUILD / "soc-l2/Vsoc_top", binary, 1)
        for expected in ("uart| BOUNDARY read=0 alias=1",
                         "Level 2: 2 unexpected unmapped accesses, first 0x10004000"):
            if expected not in output:
                raise RuntimeError(output)
            print("PASS unmapped: " + expected)

        output = run([str(BUILD / "soc-l2/Vsoc_top"), "--l2", "--cimages", "1"], 2)
        if "--l2 requires --cimages 0" not in output:
            raise RuntimeError(output)
        print("PASS options: --l2 rejects --cimages 1")


if __name__ == "__main__":
    main()
