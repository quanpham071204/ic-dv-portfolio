#!/usr/bin/env python3
"""Independent pure-Python reference model for the NNA (SPEC.md section 5)."""

NNA_TENSOR_BASE = 0x10000000
NNA_TENSOR_BYTES = 65536
NNA_KERNEL_1X1 = 0
NNA_KERNEL_3X3 = 1
NNA_KERNEL_1X3 = 2

_KERNEL_SHAPES = {
    NNA_KERNEL_1X1: (1, 1),
    NNA_KERNEL_3X3: (3, 3),
    NNA_KERNEL_1X3: (1, 3),
}


def _s8(byte_val: int) -> int:
    b = byte_val & 0xFF
    return b - 256 if b >= 128 else b


def _u8(signed_val: int) -> int:
    return signed_val & 0xFF


def _wrap_idx(addr: int) -> int:
    return (addr - NNA_TENSOR_BASE) & (NNA_TENSOR_BYTES - 1)


def _read_s32_le(mem: bytearray, addr: int) -> int:
    raw = bytes(mem[_wrap_idx(addr + k)] for k in range(4))
    return int.from_bytes(raw, byteorder="little", signed=True)


def nna_cfg_illegal(cfg: dict) -> int:
    kernel = cfg["kernel"]
    if kernel not in _KERNEL_SHAPES:
        return 1

    kh_dim, kw_dim = _KERNEL_SHAPES[kernel]
    h = cfg["height"]
    w = cfg["width"]
    cin = cfg["cin"]
    cout = cfg["cout"]
    shift = cfg["shift"]
    relu = cfg["relu"]
    pool = cfg["pool"]

    if not (1 <= h <= 32 and h >= kh_dim):
        return 1
    if not (1 <= w <= 32 and w >= kw_dim):
        return 1
    if not (1 <= cin <= 512):
        return 1
    if not (1 <= cout <= 32):
        return 1
    if not (0 <= shift <= 31 and relu in (0, 1) and pool in (0, 1)):
        return 1

    hc = h - kh_dim + 1
    wc = w - kw_dim + 1
    if pool and (hc < 2 or wc < 2):
        return 1

    for key in ("src_addr", "wgt_addr", "bias_addr", "dst_addr"):
        addr = cfg[key]
        if (addr % 4) != 0:
            return 1
        if not (NNA_TENSOR_BASE <= addr < NNA_TENSOR_BASE + NNA_TENSOR_BYTES):
            return 1

    return 0


def nna_out_dims(cfg: dict) -> tuple:
    kh_dim, kw_dim = _KERNEL_SHAPES[cfg["kernel"]]
    hc = cfg["height"] - kh_dim + 1
    wc = cfg["width"] - kw_dim + 1
    if cfg["pool"]:
        return hc // 2, wc // 2
    return hc, wc


def nna_run(cfg: dict, mem: bytearray) -> int:
    if nna_cfg_illegal(cfg):
        return 1

    src_addr = cfg["src_addr"]
    wgt_addr = cfg["wgt_addr"]
    bias_addr = cfg["bias_addr"]
    dst_addr = cfg["dst_addr"]
    h = cfg["height"]
    w = cfg["width"]
    cin = cfg["cin"]
    cout = cfg["cout"]
    kh_dim, kw_dim = _KERNEL_SHAPES[cfg["kernel"]]
    shift = cfg["shift"]
    relu = cfg["relu"]
    pool = cfg["pool"]

    hc = h - kh_dim + 1
    wc = w - kw_dim + 1
    biases = [_read_s32_le(mem, bias_addr + 4 * co) for co in range(cout)]

    # Steps 1-5: Convolution, rounding shift, int8 saturation, and optional ReLU
    conv_out = [[[0] * cout for _ in range(wc)] for _ in range(hc)]
    for oh in range(hc):
        for ow in range(wc):
            for co in range(cout):
                acc = biases[co]
                for kh in range(kh_dim):
                    for kw in range(kw_dim):
                        for ci in range(cin):
                            in_off = ((oh + kh) * w + (ow + kw)) * cin + ci
                            wgt_off = ((co * kh_dim + kh) * kw_dim + kw) * cin + ci
                            in_val = _s8(mem[_wrap_idx(src_addr + in_off)])
                            wgt_val = _s8(mem[_wrap_idx(wgt_addr + wgt_off)])
                            acc += in_val * wgt_val

                if shift > 0:
                    v = (acc + (1 << (shift - 1))) >> shift
                else:
                    v = acc

                v = max(-128, min(127, v))
                if relu:
                    v = max(v, 0)
                conv_out[oh][ow][co] = v

    # Steps 6-7: Optional 2x2 stride-2 max pooling and output write
    if not pool:
        for oh in range(hc):
            for ow in range(wc):
                for co in range(cout):
                    out_off = (oh * wc + ow) * cout + co
                    mem[_wrap_idx(dst_addr + out_off)] = _u8(conv_out[oh][ow][co])
    else:
        hout = hc // 2
        wout = wc // 2
        for ph in range(hout):
            for pw in range(wout):
                for co in range(cout):
                    v = max(
                        conv_out[2 * ph][2 * pw][co],
                        conv_out[2 * ph][2 * pw + 1][co],
                        conv_out[2 * ph + 1][2 * pw][co],
                        conv_out[2 * ph + 1][2 * pw + 1][co],
                    )
                    out_off = (ph * wout + pw) * cout + co
                    mem[_wrap_idx(dst_addr + out_off)] = _u8(v)

    return 0
