#!/usr/bin/env python3
"""Check the numbers written in SPEC.md and SO-TAY-HOC.md.

Run: python3 tools/spec_check.py   (exit code 0 means every check passed)
Pure Python, no packages needed.
"""
import sys

fails = []


def check(name, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}")
    if not ok:
        fails.append(name)


def to_int32(x):
    x &= 0xFFFFFFFF
    return x - (1 << 32) if x & 0x80000000 else x


def round_shift(acc, shift):
    """SPEC section 5 step 3, exact arithmetic (Python ints do not wrap)."""
    return acc if shift == 0 else (acc + (1 << (shift - 1))) >> shift


def sat8(v):
    return max(-128, min(127, v))


def signed_bits(lo, hi):
    """Smallest signed width that holds every value in [lo, hi]."""
    n = 1
    while not (-(1 << (n - 1)) <= lo and hi <= (1 << (n - 1)) - 1):
        n += 1
    return n


# --- MNIST layer sizes (SPEC section 6, notebook L03) ---
def conv_out(n, k):
    return n - k + 1


h1 = conv_out(28, 3)
check("layer 1 conv output", h1, 26)
check("layer 1 pooled", h1 // 2, 13)
h2 = conv_out(13, 3)
check("layer 2 conv output", h2, 11)
check("layer 2 pooled (floor)", h2 // 2, 5)
check("FC input size", 5 * 5 * 16, 400)

# --- Parameter count and tensor RAM use (SPEC section 6) ---
w = 8 * 3 * 3 * 1 + 16 * 3 * 3 * 8 + 10 * 400
b = 4 * (8 + 16 + 10)
check("weight bytes", w, 5224)
check("weights + biases bytes", w + b, 5360)
total = w + b + 28 * 28 + 13 * 13 * 8 + 400 + 10
check("MNIST tensor RAM bytes", total, 7906)
check("fits in 64 KB", total <= 65536, True)
check("fits in 16 KB (Level 2)", total <= 16384, True)

# --- Accumulator width (SPEC section 5 step 2, notebook L08) ---
max_sum = 9 * 512 * 128 * 128
check("largest sum of products", max_sum, 75_497_472)
check("bits for sum", signed_bits(-max_sum, max_sum), 28)
lo = -(1 << 31) - max_sum
hi = (1 << 31) - 1 + max_sum + (1 << 30)  # bias + sum + largest rounding term
check("bits for bias + sum + rounding", signed_bits(lo, hi), 33)

# --- Overflow counter-example (notebook L08) ---
acc, shift = 2147483647, 1
exact = round_shift(acc, shift)
wrapped = to_int32(acc + (1 << (shift - 1))) >> shift
check("exact result", exact, 1073741824)
check("exact result saturated", sat8(exact), 127)
check("32-bit wrapped result", wrapped, -1073741824)
check("32-bit wrapped saturated", sat8(wrapped), -128)

# --- Rounding table (notebook L02) ---
check("5 >> 1 (floor)", 5 >> 1, 2)
check("-5 >> 1 (floor)", -5 >> 1, -3)
check("5 round half up", round_shift(5, 1), 3)
check("-5 round half up", round_shift(-5, 1), -2)
check("saturate 140", sat8(140), 127)
check("saturate -150", sat8(-150), -128)
check("140 truncated to 8 bits", to_int32(140 << 24) >> 24, -116)

# --- Worked exercise 7.5 ---
img = [1, -5, 5, 7]
accs = [2 * x - 1 for x in img]
check("7.5 acc", accs, [1, -11, 9, 13])
vals = [sat8(round_shift(a, 1)) for a in accs]
check("7.5 after round and saturate", vals, [1, -5, 5, 7])
check("7.5 after ReLU and pool", max(max(v, 0) for v in vals), 7)
check("7.5 pool without ReLU", max(vals), 7)

# --- Register field widths (SPEC section 5 register map) ---
check("width/height field holds 32", 32 <= (1 << 6) - 1, True)
check("cin field holds 512", 512 <= (1 << 10) - 1, True)
check("cout field holds 32", 32 <= (1 << 6) - 1, True)
check("shift field holds 31", 31 <= (1 << 5) - 1, True)

# --- Largest layer (SPEC section 5 memory layout, notebook L06, L05) ---
check("largest weight set bytes", 32 * 9 * 512, 147_456)
check("largest run multiply-adds", 30 * 30 * 32 * 9 * 512, 132_710_400)
check("1000 MNIST images bytes", 1000 * 784, 784_000)

print()
if fails:
    print(f"{len(fails)} check(s) FAILED: {', '.join(fails)}")
    sys.exit(1)
print("All checks passed.")
