#!/usr/bin/env python3
"""Differential random test comparing C model (nna_cli) vs Python model (nna_py)."""

import argparse
import os
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nna_py  # noqa: E402

NNA_TENSOR_BASE = nna_py.NNA_TENSOR_BASE
NNA_TENSOR_BYTES = nna_py.NNA_TENSOR_BYTES

FIELD_ORDER = (
    "src_addr",
    "wgt_addr",
    "bias_addr",
    "dst_addr",
    "height",
    "width",
    "cin",
    "cout",
    "kernel",
    "shift",
    "relu",
    "pool",
)

EDGE_BIASES = (
    0,
    1,
    -1,
    2,
    -2,
    5,
    -5,
    127,
    -128,
    128,
    -129,
    140,
    -150,
    32767,
    -32768,
    0x3FFFFFFF,
    -0x40000000,
    0x40000000,
    0x7FFFFFFE,
    0x7FFFFFFF,
    -0x7FFFFFFF,
    -0x80000000,
)

EDGE_SHIFTS = (0, 1, 2, 7, 8, 15, 16, 30, 31)


def _align4(n: int) -> int:
    return max(4, (n + 3) & ~3)


def _gen_valid_cfg(rng: random.Random, force_wrap: bool) -> dict:
    kernel = rng.choice((0, 1, 2))
    kh, kw = (1, 1) if kernel == 0 else ((3, 3) if kernel == 1 else (1, 3))
    pool = rng.choice((0, 1))
    relu = rng.choice((0, 1))
    shift = rng.choice(EDGE_SHIFTS) if rng.random() < 0.45 else rng.randint(0, 31)

    min_h = kh + (1 if pool else 0)
    min_w = kw + (1 if pool else 0)
    height = rng.randint(min_h, 32)
    width = rng.randint(min_w, 32)

    if height * width <= 9 and rng.random() < 0.35:
        cin = rng.choice((1, 2, 4, 8, 16, 32, 64, 128, 256, 512))
        max_cout = min(32, max(1, 48000 // max(1, kh * kw * cin)))
        cout = rng.randint(1, max_cout)
    else:
        cin = rng.randint(1, 32)
        cout = rng.randint(1, 16)

    hc = height - kh + 1
    wc = width - kw + 1
    hout = hc // 2 if pool else hc
    wout = wc // 2 if pool else wc

    sizes = {
        "src_addr": _align4(height * width * cin),
        "wgt_addr": _align4(cout * kh * kw * cin),
        "bias_addr": _align4(4 * cout),
        "dst_addr": _align4(hout * wout * cout),
    }

    keys = ["src_addr", "wgt_addr", "bias_addr", "dst_addr"]
    rng.shuffle(keys)

    total_used = sum(sizes.values())
    slack = (NNA_TENSOR_BYTES - total_used) // 4
    offsets = {}
    cur_word = 0
    for k in keys:
        gap_words = rng.randint(0, max(0, slack // 4))
        cur_word += gap_words
        slack -= gap_words
        offsets[k] = cur_word * 4
        cur_word += sizes[k] // 4

    if force_wrap:
        wrap_key = rng.choice(keys)
        region_len = sizes[wrap_key]
        if region_len < 8:
            # Ensure region has at least 8 bytes so it can straddle the 64 KB boundary
            wrap_off_in_region = 4
        else:
            wrap_off_in_region = rng.randrange(4, region_len, 4)
        target_start = (NNA_TENSOR_BYTES - wrap_off_in_region) & (NNA_TENSOR_BYTES - 1)
        delta = (target_start - offsets[wrap_key]) & (NNA_TENSOR_BYTES - 1)
        for k in keys:
            offsets[k] = (offsets[k] + delta) & (NNA_TENSOR_BYTES - 1)

    return {
        "src_addr": NNA_TENSOR_BASE + offsets["src_addr"],
        "wgt_addr": NNA_TENSOR_BASE + offsets["wgt_addr"],
        "bias_addr": NNA_TENSOR_BASE + offsets["bias_addr"],
        "dst_addr": NNA_TENSOR_BASE + offsets["dst_addr"],
        "height": height,
        "width": width,
        "cin": cin,
        "cout": cout,
        "kernel": kernel,
        "shift": shift,
        "relu": relu,
        "pool": pool,
    }


def _gen_illegal_cfg(rng: random.Random, case_idx: int) -> dict:
    cfg = _gen_valid_cfg(rng, force_wrap=False)
    kind = case_idx % 14
    if kind == 0:
        cfg["height"] = 0
    elif kind == 1:
        cfg["height"] = rng.randint(33, 63)
    elif kind == 2:
        cfg["width"] = 0
    elif kind == 3:
        cfg["width"] = rng.randint(33, 63)
    elif kind == 4:
        cfg["kernel"] = 1
        cfg["height"] = rng.randint(1, 2)
    elif kind == 5:
        cfg["kernel"] = rng.choice((1, 2))
        cfg["width"] = rng.randint(1, 2)
    elif kind == 6:
        cfg["cin"] = 0
    elif kind == 7:
        cfg["cin"] = rng.randint(513, 1023)
    elif kind == 8:
        cfg["cout"] = 0
    elif kind == 9:
        cfg["cout"] = rng.randint(33, 63)
    elif kind == 10:
        cfg["kernel"] = 3
    elif kind == 11:
        cfg["pool"] = 1
        if rng.random() < 0.5:
            cfg["kernel"] = 0
            cfg["height"] = 1
            cfg["width"] = 4
        else:
            cfg["kernel"] = 1
            cfg["height"] = 3
            cfg["width"] = 3
    elif kind == 12:
        addr_key = rng.choice(("src_addr", "wgt_addr", "bias_addr", "dst_addr"))
        cfg[addr_key] = (cfg[addr_key] & ~3) | rng.choice((1, 2, 3))
    else:
        addr_key = rng.choice(("src_addr", "wgt_addr", "bias_addr", "dst_addr"))
        if rng.random() < 0.5:
            cfg[addr_key] = NNA_TENSOR_BASE - 4 * rng.randint(1, 64)
        else:
            cfg[addr_key] = NNA_TENSOR_BASE + NNA_TENSOR_BYTES + 4 * rng.randint(0, 64)
    return cfg


def _make_random_mem(rng: random.Random, cfg: dict) -> bytearray:
    if hasattr(rng, "randbytes"):
        mem = bytearray(rng.randbytes(NNA_TENSOR_BYTES))
    else:
        mem = bytearray(rng.getrandbits(8) for _ in range(NNA_TENSOR_BYTES))

    cout = min(max(cfg["cout"], 0), 32)
    bias_addr = cfg["bias_addr"]
    for co in range(cout):
        if rng.random() < 0.55:
            bval = rng.choice(EDGE_BIASES)
        else:
            bval = rng.randint(-0x80000000, 0x7FFFFFFF)
        b_bytes = int(bval).to_bytes(4, byteorder="little", signed=True)
        for k in range(4):
            idx = (bias_addr + 4 * co + k - NNA_TENSOR_BASE) & (NNA_TENSOR_BYTES - 1)
            mem[idx] = b_bytes[k]

    return mem


def _write_cfg(path: str, cfg: dict) -> None:
    lines = []
    for k in FIELD_ORDER:
        val = cfg[k]
        if k.endswith("_addr"):
            lines.append(f"0x{val:08x}")
        else:
            lines.append(str(val))
    with open(path, "w", encoding="utf-8") as fp:
        fp.write(" ".join(lines) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Random differential test for NNA C vs Python models.")
    parser.add_argument("--cli", default="build/nna_cli", help="Path to nna_cli executable")
    parser.add_argument("--cases", type=int, default=300, help="Number of random cases")
    parser.add_argument("--seed", type=int, default=1, help="Random seed")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    matched = 0
    illegal_count = 0
    wrap_count = 0

    with tempfile.TemporaryDirectory() as tmpdir:
        cfg_path = os.path.join(tmpdir, "cfg.txt")
        mem_in_path = os.path.join(tmpdir, "mem_in.bin")
        mem_out_path = os.path.join(tmpdir, "mem_out.bin")

        for idx in range(args.cases):
            r = rng.random()
            if r < 0.15:
                cfg = _gen_illegal_cfg(rng, idx)
            elif r < 0.30:
                cfg = _gen_valid_cfg(rng, force_wrap=True)
                wrap_count += 1
            else:
                cfg = _gen_valid_cfg(rng, force_wrap=False)

            mem_in = _make_random_mem(rng, cfg)
            _write_cfg(cfg_path, cfg)
            with open(mem_in_path, "wb") as fp:
                fp.write(mem_in)

            proc = subprocess.run(
                [args.cli, cfg_path, mem_in_path, mem_out_path],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                print(f"Case {idx}: nna_cli exited with code {proc.returncode}")
                print(f"stderr: {proc.stderr.strip()}")
                print(f"cfg: {cfg}")
                return 1

            out_line = proc.stdout.strip()
            if out_line == "illegal=1":
                c_illegal = 1
            elif out_line == "illegal=0":
                c_illegal = 0
            else:
                print(f"Case {idx}: unexpected nna_cli stdout: {out_line!r}")
                print(f"cfg: {cfg}")
                return 1

            with open(mem_out_path, "rb") as fp:
                c_mem = bytearray(fp.read())

            py_mem = bytearray(mem_in)
            py_illegal = nna_py.nna_run(cfg, py_mem)
            if py_illegal:
                illegal_count += 1

            if c_illegal != py_illegal:
                print(f"MISMATCH at case {idx}: c_illegal={c_illegal}, py_illegal={py_illegal}")
                print(f"cfg: {cfg}")
                return 1

            if c_mem != py_mem:
                first_off = next(i for i in range(NNA_TENSOR_BYTES) if c_mem[i] != py_mem[i])
                print(f"MISMATCH at case {idx}: first differing byte offset = 0x{first_off:04x} ({first_off})")
                print(f"  C byte = 0x{c_mem[first_off]:02x}, Python byte = 0x{py_mem[first_off]:02x}")
                print(f"cfg: {cfg}")
                return 1

            matched += 1

    print(
        f"PASS: {matched}/{args.cases} random cases matched "
        f"(seed={args.seed}, valid={args.cases - illegal_count}, illegal={illegal_count}, wrap={wrap_count})."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
