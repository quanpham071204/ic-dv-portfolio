#!/usr/bin/env python3
"""Recompute every numeric answer of the exercises in SO-TAY-HOC.md section 9.

Run: python3 tools/exercise_check.py   (exit code 0 means all answers agree)
"""
import sys

fails = []


def check(name, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}")
    if not ok:
        fails.append(name)


def signed_bits(lo, hi):
    n = 1
    while not (-(1 << (n - 1)) <= lo and hi <= (1 << (n - 1)) - 1):
        n += 1
    return n


def to_signed(x, bits):
    x &= (1 << bits) - 1
    return x - (1 << bits) if x >> (bits - 1) else x


def rs(acc, shift):
    return acc if shift == 0 else (acc + (1 << (shift - 1))) >> shift


def sat8(v):
    return max(-128, min(127, v))


def field(x, hi, lo):
    return (x >> lo) & ((1 << (hi - lo + 1)) - 1)


# Group 1
check("1.1 min product", -128 * 127, -16256)
check("1.1 max product", -128 * -128, 16384)
check("1.1 bits", signed_bits(-16256, 16384), 16)
s = 3 * 3 * 512 * 128 * 128
check("1.2 max sum", s, 75_497_472)
check("1.2 bits", signed_bits(-s, s), 28)
hi = 2147483647 + s + (1 << 30)
lo = -2147483648 - s
check("1.3 max", hi, 3_296_722_943)
check("1.3 min", lo, -2_222_981_120)
check("1.3 min with real products", -2147483648 - 4608 * 128 * 127, -2_222_391_296)
check("1.3 bits", signed_bits(lo, hi), 33)

# Group 2
check("2.1 round half up", rs(-5, 1), -2)
check("2.1 floor", -5 >> 1, -3)
check("2.2 saturate", [sat8(v) for v in (140, -150, -18)], [127, -128, -18])
check("2.2 truncate 140", to_signed(140, 8), -116)
check("2.2 difference", 127 - to_signed(140, 8), 243)
check("2.3a", sat8(rs(2147483647, 1)), 127)
check("2.3b", sat8(to_signed(2147483647 + 1, 32) >> 1), -128)

# Group 3
check("3.1 conv", 28 - 3 + 1, 26)
check("3.1 bytes", (26 // 2) ** 2 * 8, 1352)
check("3.2 conv", 13 - 3 + 1, 11)
check("3.2 dropped per channel", 11 * 11 - (2 * (11 // 2)) ** 2, 21)
check("3.2 bytes", (11 // 2) ** 2 * 16, 400)
check("3.3a width", 15 - 3 + 1, 13)
check("3.3a bytes", 1 * 13 * 8, 104)
check("3.3b STATUS (done|error)", (1 << 1) | (1 << 2), 6)

# Group 4
off = (2 * 4 + 3) * 8 + 5
check("4.1 byte address", hex(0x1000_0000 + off), "0x1000005d")
check("4.1 word address", hex((0x1000_0000 + off) & ~3), "0x1000005c")
check("4.1 lane", off % 4, 1)
check("4.2 size", 16 * 3 * 3 * 8, 1152)
woff = ((3 * 3 + 1) * 3 + 2) * 8 + 6
check("4.2 address", hex(0x1000_0100 + woff), "0x10000206")
check("4.3a address", hex(0x1000_1400 + 2 * 4), "0x10001408")
check("4.3a bytes", list((-258).to_bytes(4, "little", signed=True)), [0xFE, 0xFE, 0xFF, 0xFF])
check("4.3b last word", hex(0x1000_1EC0 + (9 // 4) * 4), "0x10001ec8")
check("4.3b strobe", format((1 << (10 - 8)) - 1, "04b"), "0011")

# Group 5
valid = [1, 1, 1, 1, 1]
ready = [0, 0, 1, 0, 1]
done_cycles = [i + 1 for i in range(5) if valid[i] and ready[i]]
check("5.1 completion cycles", done_cycles, [3, 5])
check("5.1 wait cycles", sum(1 for i in range(5) if valid[i] and not ready[i]), 3)

# Group 6
check("6.1 stall", 50_000 - 10, 49_990)
one = 5224 + 136 + 784 + 1352 + 400 + 10
check("6.3 one image", one, 7906)
allimg = 1000 * 784 + (one - 784)
check("6.3 all images", allimg, 791_122)
check("6.3 excess", allimg - 65_536, 725_586)
check("6.3 images only excess", 784_000 - 65_536, 718_464)

# Group 7
check("7.1 DIM", hex((28 << 8) | 28), "0x1c1c")
check("7.1 CHAN", hex((8 << 16) | 1), "0x80001")
check("7.1 CFG", hex((1 << 17) | (1 << 16) | (7 << 8) | 1), "0x30701")
dim, chan, cfg = 0x0000_020F, 0x0010_0200, 0x0002_0501
check("7.2 fields",
      [field(dim, 5, 0), field(dim, 13, 8), field(chan, 9, 0), field(chan, 21, 16),
       field(cfg, 1, 0), field(cfg, 12, 8), field(cfg, 16, 16), field(cfg, 17, 17)],
      [15, 2, 512, 16, 1, 5, 0, 1])
check("7.2 illegal (height < 3)", field(dim, 13, 8) < 3, True)
check("7.3 CTRL readback (irq_en only)", 1 << 2, 4)

# Group 8
check("8.2 largest", 30 * 30 * 32 * 9 * 512, 132_710_400)
check("8.2 reduced", 2 * 2 * 4 * 9 * 4, 576)
check("8.3 weight bytes", 32 * 3 * 3 * 512, 147_456)

# Group 10 (M2)
l1, l2, l3 = 13 * 13 * 4 * 8 * 9 * 1, 5 * 5 * 4 * 16 * 9 * 8, 400 * 10
check("10.1 MACs", [l1, l2, l3, l1 + l2 + l3], [48_672, 115_200, 4_000, 167_872])
tot = 167_872 + 98_522 * 2 + 1_762 + 7_018 + 1_762
check("10.2 cycles", tot, 375_458)
check("10.2 memory share", (98_522 * 2 + 1_762) * 100 // tot, 52)
check("10.3 max acc and out", [657 * 64 + 32, rs(657 * 64 + 32, 12)], [42_080, 10])
check("10.3 visibility", [rs(600, 12), rs(640, 12), rs(600, 3), rs(640, 3)], [0, 0, 75, 80])

# Group 11 (M3)
check("11.1 illegal cases", [4 * 3, 4 * 3 + 2 * 2], [12, 16])
ev = [13 * 13 * 8 * (2 + 4 * (9 * 1 + 1)), 5 * 5 * 16 * (2 + 4 * (9 * 8 + 1)), 10 * (2 + 1 * (400 + 1))]
check("11.2 events", ev + [sum(ev)], [56_784, 117_600, 4_030, 178_414])
check("11.2 equals cycle-ledger rows", 167_872 + 1_762 + 7_018 + 1_762, 178_414)
check("11.3 gap and bound", [2 * 2 + 5, 4_030 * 9], [9, 36_270])
check("11.4 mutants", [14, 14 + 17 + 2], [14, 33])

# ---- 9.12 SoC integration (milestone M4)
def region(a):
    if a >> 15 == 0:
        return ("cpu_ram", a & 0x7FFF)
    if a >> 16 == 0x1000:
        return ("tensor_ram", a & 0xFFFF)
    if a >> 16 == 0x4000 and (a >> 12) & 0xF == 0:
        return ("nna", a & 0xFFF)
    if a >> 16 == 0x4000 and (a >> 12) & 0xF == 1:
        return ("uart", a & 0xFFF)
    return ("none", 0)


check("12.1 decode", [region(a) for a in (0x0000_7FFC, 0x1000_2400, 0x4000_1004, 0x4001_0004)],
      [("cpu_ram", 0x7FFC), ("tensor_ram", 0x2400), ("uart", 0x004), ("none", 0)])
frame = [0] + [(0x41 >> i) & 1 for i in range(8)] + [1]
check("12.2 frame", frame, [0, 1, 0, 0, 0, 0, 0, 1, 0, 1])
check("12.2 timing", [10 * 4, 4 * 4 + 4 // 2, 30_031 * 40], [40, 18, 1_201_240])
soc_busy = 375_458 + 98_522 + 1_762 + 1_762
check("12.3 busy cycles in the SoC", [soc_busy, 176_254 + 291_200 + 10_050], [477_504, 477_504])
check("12.3 CPU share", [478_347 - soc_busy, (478_347 - soc_busy) * 10_000 // 478_347], [843, 17])
check("12.4 stall", [0x2B09F, 0x2B07E, 0x2B09F - 0x2B07E], [176_287, 176_254, 33])
check("12.5 mutants", [41 - 6 - 24, 24 * 100 // 35, (24 + 6) * 100 // 41, 39 * 100 // (46 - 6)], [11, 68, 73, 97])

# ---- 9.13 speed-up (milestone M5)
check("13.1 speed-up", 16_070_463 * 100 // 478_347, 3359)
check("13.1 per layer", [round(7_948_271 / 176_545, 1), round(7_895_591 / 291_476, 1), round(226_484 / 10_333, 1)],
      [45.0, 27.1, 21.9])
check("13.2 C cycles per MAC", [round(7_948_271 / 48_672, 1), round(7_895_591 / 115_200, 1), round(226_484 / 4_000, 1)],
      [163.3, 68.5, 56.6])
check("13.2 NNA cycles per MAC", [round(176_545 / 48_672, 1), round(291_476 / 115_200, 1), round(10_333 / 4_000, 1)],
      [3.6, 2.5, 2.6])
check("13.3 Amdahl", [round(16_070_346 / (176_545 + 291_476 + 226_484), 1), 16_070_346 // 226_484], [23.1, 70])
check("13.3 C total", 7_948_271 + 7_895_591 + 226_484, 16_070_346)
check("13.5 hand-optimised C", [16_070_463 * 100 // 5_825_509, 5_825_509 * 100 // 478_347, round(5_825_509 / 167_872, 1)],
      [275, 1217, 34.7])
check("13.4 filter MACs", [26 * 26 * 2 * 9, 26 * 26 * 9], [12_168, 6_084])
check("13.4 blur value", rs(9 * 100 * 7, 6), 98)
check("13.4 filter speed-up", [round(2_155_132 / 47_148, 1), round(1_085_024 / 24_728, 1)], [45.7, 43.9])

# ---- 9.14 physical design, power, FPGA (milestone M6)
check("14.1 Fmax estimate", [round(1000 / (20 - 0.3638), 2), round(1000 / (20 + 1.2162), 2)], [50.93, 47.13])
check("14.2 area", [round((91_874.4 - 63_674.8) / 63_674.8 * 100, 1), round(91_874.4 / 208_940 * 100, 1)], [44.3, 44.0])
check("14.3 power", [round(375_560 * 20e-6, 4), round(4.091753 * 375_560 * 20e-6, 2),
                     round((4.091753 - 3.137402) / 4.091753 * 100, 1), round(1.548090 / 4.091753 * 100, 1)],
      [7.5112, 30.73, 23.3, 37.8])
check("14.4 FPGA Fmax", [round(1000 / (20 - 6.173), 2), round(1000 / (20 - 6.201), 2)], [72.32, 72.47])
check("14.6 diode load", [round(0.000878 / 0.001462, 2), round(0.000878 / 0.001678, 2),
                          round((10 * 0.001462 + 11 * 0.000878) / 0.001462, 1), round(338 / 361 * 100, 1)],
      [0.60, 0.52, 16.6, 93.6])
check("14.5 fanout", [361 - 23, round(361 / 39, 1)], [338, 9.3])

print()
if fails:
    print(f"{len(fails)} check(s) FAILED: {', '.join(fails)}")
    sys.exit(1)
print("All checks passed.")
