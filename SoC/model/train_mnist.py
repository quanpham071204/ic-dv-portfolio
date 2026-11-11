#!/usr/bin/env python3
"""Train, quantize, and verify the MNIST int8 CNN against nna_py.nna_run (SPEC §5-7)."""

import multiprocessing as mp
import os
import random
import struct
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset
from torchvision import datasets

# Ensure we can import nna_py from the same directory
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import nna_py

# Fixed seeds and training configuration
SEED = 42
BATCH_SIZE = 128
EPOCHS = 10
QAT_EPOCHS = 5
LR = 1.5e-3
CALIB_COUNT = 1000
FIN_IMG = 7  # x_q = pixel >> 1 in 0..127, float x = x_q / 128.0 = x_q * 2^-7

# Memory layout offsets relative to NNA_TENSOR_BASE (0x1000_0000), matching mnist_layout.h
OFF_W1 = 0x0000
OFF_B1 = 0x0048
OFF_W2 = 0x0080
OFF_B2 = 0x0500
OFF_W3 = 0x0540
OFF_B3 = 0x14E0
OFF_IMG = 0x1800
OFF_FM1 = 0x1C00
OFF_FM2 = 0x2200
OFF_OUT = 0x2400

PARAMS_BYTES = 5384  # 0x14E0 + 40 = 0x1508 = 5384

ADDR_W1 = nna_py.NNA_TENSOR_BASE + OFF_W1
ADDR_B1 = nna_py.NNA_TENSOR_BASE + OFF_B1
ADDR_W2 = nna_py.NNA_TENSOR_BASE + OFF_W2
ADDR_B2 = nna_py.NNA_TENSOR_BASE + OFF_B2
ADDR_W3 = nna_py.NNA_TENSOR_BASE + OFF_W3
ADDR_B3 = nna_py.NNA_TENSOR_BASE + OFF_B3
ADDR_IMG = nna_py.NNA_TENSOR_BASE + OFF_IMG
ADDR_FM1 = nna_py.NNA_TENSOR_BASE + OFF_FM1
ADDR_FM2 = nna_py.NNA_TENSOR_BASE + OFF_FM2
ADDR_OUT = nna_py.NNA_TENSOR_BASE + OFF_OUT


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True, warn_only=True)


class MnistCNN(nn.Module):
    """MNIST network per SPEC §6:
    Layer 1: Conv 3x3 valid (1 -> 8), ReLU, MaxPool 2x2 -> 13x13x8
    Layer 2: Conv 3x3 valid (8 -> 16), ReLU, MaxPool 2x2 (ceil_mode=False drops odd edge) -> 5x5x16
    Layer 3: Flatten in HWC order (5*5*16 = 400) -> FC 400 -> 10
    No batch normalization.
    """

    def __init__(self) -> None:
        super().__init__()
        self.conv1 = nn.Conv2d(1, 8, kernel_size=3, stride=1, padding=0, bias=True)
        self.conv2 = nn.Conv2d(8, 16, kernel_size=3, stride=1, padding=0, bias=True)
        self.fc = nn.Linear(400, 10, bias=True)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = F.relu(self.conv1(x))
        x = F.max_pool2d(x, kernel_size=2, stride=2, ceil_mode=False)
        x = F.relu(self.conv2(x))
        x = F.max_pool2d(x, kernel_size=2, stride=2, ceil_mode=False)
        # Convert NCHW (N, 16, 5, 5) -> NHWC (N, 5, 5, 16) before flattening
        x = x.permute(0, 2, 3, 1).contiguous().view(x.size(0), -1)
        x = self.fc(x)
        return x


class STEQuantize(torch.autograd.Function):
    """Straight-Through Estimator for symmetric/signed int8 power-of-two quantization."""

    @staticmethod
    def forward(ctx, x: torch.Tensor, scale_bits: int, relu: bool) -> torch.Tensor:
        scale = float(2.0 ** scale_bits)
        q = torch.floor(x * scale + 0.5)
        q = torch.clamp(q, -128.0, 127.0)
        if relu:
            q = torch.clamp(q, 0.0, 127.0)
        return q / scale

    @staticmethod
    def backward(ctx, grad_output: torch.Tensor):
        return grad_output, None, None


class STEQuantizeBias(torch.autograd.Function):
    """Straight-Through Estimator for signed int32 power-of-two bias quantization."""

    @staticmethod
    def forward(ctx, bias: torch.Tensor, scale_bits: int) -> torch.Tensor:
        scale = float(2.0 ** scale_bits)
        b64 = bias.to(torch.float64)
        q = torch.floor(b64 * scale + 0.5)
        q = torch.clamp(q, -float(1 << 31), float((1 << 31) - 1))
        return (q / scale).to(bias.dtype)

    @staticmethod
    def backward(ctx, grad_output: torch.Tensor):
        return grad_output, None


def fake_quant_int8(x: torch.Tensor, scale_bits: int, relu: bool = False) -> torch.Tensor:
    """Fake-quantize weights or activations to signed int8 (or uint7 after ReLU) with STE."""
    return STEQuantize.apply(x, scale_bits, relu)


def fake_quant_bias(bias: torch.Tensor, scale_bits: int) -> torch.Tensor:
    """Fake-quantize bias in signed int32 domain using float64 intermediate and STE gradient."""
    return STEQuantizeBias.apply(bias, scale_bits)


def round_half_up_tensor(x: torch.Tensor) -> torch.Tensor:
    return torch.floor(x + 0.5)


def choose_weight_fw(w: torch.Tensor) -> int:
    """Pick the largest fw in [0..14] such that round(w * 2^fw) fits in [-127, 127] without clipping."""
    max_abs = float(w.detach().abs().max().item())
    if max_abs <= 0.0:
        return 7
    best_fw = 0
    for fw in range(0, 15):
        if max_abs * (2.0 ** fw) <= 127.0:
            best_fw = fw
    return best_fw


def quantize_weight_hwc(w_torch: torch.Tensor, fw: int, is_fc: bool = False) -> tuple[np.ndarray, torch.Tensor]:
    """Quantize PyTorch weights to int8 and export in [Cout][Kh][Kw][Cin] order.
    For Conv2d: w_torch has shape (Cout, Cin, Kh, Kw) -> permute(0, 2, 3, 1) -> (Cout, Kh, Kw, Cin).
    For FC (after HWC flatten): w_torch has shape (Cout=10, Cin=400), corresponding to (10, 1, 1, 400).
    """
    scale = float(2.0 ** fw)
    q = torch.clamp(round_half_up_tensor(w_torch.detach().cpu() * scale), -128, 127).to(torch.int8)
    if is_fc:
        q_export = q.contiguous().numpy().astype(np.int8)
    else:
        q_export = q.permute(0, 2, 3, 1).contiguous().numpy().astype(np.int8)
    return q_export, q.to(torch.int32)


def quantize_bias_s32(b_torch: torch.Tensor, fin: int, fw: int) -> tuple[np.ndarray, torch.Tensor]:
    """Quantize bias to int32 with bias_q = round_half_up(b * 2^(fin + fw))."""
    scale = float(2.0 ** (fin + fw))
    b_q = torch.clamp(
        round_half_up_tensor(b_torch.detach().cpu().to(torch.float64) * scale),
        -(1 << 31),
        (1 << 31) - 1,
    ).to(torch.int32)
    return b_q.contiguous().numpy().astype("<i4"), b_q.to(torch.int64)


def calibrate_scales(
    model: MnistCNN,
    calib_x_q: torch.Tensor,
    calib_y: torch.Tensor,
) -> dict:
    """Select fw1, fw2, fw3 and fout1, fout2, fout3 layer-by-layer on the 1,000 fixed training
    calibration images using the fake-quantized PyTorch model (float conv/linear with fake-quantized
    weights/biases and fake-quantized activations).
    """
    model.eval()
    w1_f = model.conv1.weight.detach().cpu()
    b1_f = model.conv1.bias.detach().cpu()
    w2_f = model.conv2.weight.detach().cpu()
    b2_f = model.conv2.bias.detach().cpu()
    w3_f = model.fc.weight.detach().cpu()
    b3_f = model.fc.bias.detach().cpu()

    fw1_base = choose_weight_fw(w1_f)
    fw2_base = choose_weight_fw(w2_f)
    fw3_base = choose_weight_fw(w3_f)

    fw1_candidates = sorted(set([max(0, fw1_base - 1), fw1_base, min(14, fw1_base + 1)]))
    fw2_candidates = sorted(set([max(0, fw2_base - 1), fw2_base, min(14, fw2_base + 1)]))
    fw3_candidates = sorted(set([max(0, fw3_base - 1), fw3_base, min(14, fw3_base + 1)]))

    with torch.no_grad():
        x_flt = calib_x_q.to(torch.float32) / float(2.0 ** FIN_IMG)
        ref1 = F.max_pool2d(F.relu(model.conv1(x_flt)), kernel_size=2, stride=2, ceil_mode=False)
        ref2 = F.max_pool2d(F.relu(model.conv2(ref1)), kernel_size=2, stride=2, ceil_mode=False)
        ref2_flat = ref2.permute(0, 2, 3, 1).contiguous().view(ref2.size(0), -1)
        ref3 = model.fc(ref2_flat)
        float_preds = ref3.argmax(dim=1)

        # Layer 1 calibration: choose (fw1, fout1) minimizing float output MSE on calibration set
        best_l1 = None
        for fw1 in fw1_candidates:
            w1_fq = fake_quant_int8(w1_f, fw1, relu=False)
            b1_fq = fake_quant_bias(b1_f, FIN_IMG + fw1)
            conv1_out = F.conv2d(x_flt, w1_fq, b1_fq, stride=1, padding=0)
            for fout1 in range(1, 10):
                shift1 = FIN_IMG + fw1 - fout1
                if not (0 <= shift1 <= 31):
                    continue
                act1_fq = fake_quant_int8(conv1_out, fout1, relu=True)
                fm1_fq = F.max_pool2d(act1_fq, kernel_size=2, stride=2, ceil_mode=False)
                mse1 = float(F.mse_loss(fm1_fq, ref1).item())
                if best_l1 is None or mse1 < best_l1["mse"]:
                    best_l1 = {
                        "fw1": fw1,
                        "fout1": fout1,
                        "shift1": shift1,
                        "mse": mse1,
                        "fm1_fq": fm1_fq,
                    }

        assert best_l1 is not None, "Failed to calibrate layer 1"
        fw1 = best_l1["fw1"]
        fout1 = best_l1["fout1"]
        shift1 = best_l1["shift1"]
        fm1_fq = best_l1["fm1_fq"]

        # Layer 2 calibration: choose (fw2, fout2) minimizing float output MSE on calibration set
        best_l2 = None
        for fw2 in fw2_candidates:
            w2_fq = fake_quant_int8(w2_f, fw2, relu=False)
            b2_fq = fake_quant_bias(b2_f, fout1 + fw2)
            conv2_out = F.conv2d(fm1_fq, w2_fq, b2_fq, stride=1, padding=0)
            for fout2 in range(0, 10):
                shift2 = fout1 + fw2 - fout2
                if not (0 <= shift2 <= 31):
                    continue
                act2_fq = fake_quant_int8(conv2_out, fout2, relu=True)
                fm2_fq = F.max_pool2d(act2_fq, kernel_size=2, stride=2, ceil_mode=False)
                mse2 = float(F.mse_loss(fm2_fq, ref2).item())
                if best_l2 is None or mse2 < best_l2["mse"]:
                    best_l2 = {
                        "fw2": fw2,
                        "fout2": fout2,
                        "shift2": shift2,
                        "mse": mse2,
                        "fm2_fq": fm2_fq,
                    }

        assert best_l2 is not None, "Failed to calibrate layer 2"
        fw2 = best_l2["fw2"]
        fout2 = best_l2["fout2"]
        shift2 = best_l2["shift2"]
        fm2_fq = best_l2["fm2_fq"]
        fm2_flat_fq = fm2_fq.permute(0, 2, 3, 1).contiguous().view(fm2_fq.size(0), -1)

        # Layer 3 calibration: choose (fw3, fout3) minimizing float output MSE on calibration set
        best_l3 = None
        for fw3 in fw3_candidates:
            w3_fq = fake_quant_int8(w3_f, fw3, relu=False)
            b3_fq = fake_quant_bias(b3_f, fout2 + fw3)
            fc_out = F.linear(fm2_flat_fq, w3_fq, b3_fq)
            for fout3 in range(-4, 8):
                shift3 = fout2 + fw3 - fout3
                if not (0 <= shift3 <= 31):
                    continue
                logits_fq = fake_quant_int8(fc_out, fout3, relu=False)
                mse3 = float(F.mse_loss(logits_fq, ref3).item())
                preds_fq = logits_fq.argmax(dim=1)
                correct_gt = int((preds_fq == calib_y).sum().item())
                agree_flt = int((preds_fq == float_preds).sum().item())
                if best_l3 is None or mse3 < best_l3["mse"]:
                    best_l3 = {
                        "fw3": fw3,
                        "fout3": fout3,
                        "shift3": shift3,
                        "mse": mse3,
                        "correct_gt": correct_gt,
                        "agree_flt": agree_flt,
                    }

        assert best_l3 is not None, "Failed to calibrate layer 3"
        fw3 = best_l3["fw3"]
        fout3 = best_l3["fout3"]
        shift3 = best_l3["shift3"]

    w1_hwc, w1_q = quantize_weight_hwc(w1_f, fw1, is_fc=False)
    b1_le, b1_q = quantize_bias_s32(b1_f, FIN_IMG, fw1)
    w2_hwc, w2_q = quantize_weight_hwc(w2_f, fw2, is_fc=False)
    b2_le, b2_q = quantize_bias_s32(b2_f, fout1, fw2)
    w3_hwc, w3_q = quantize_weight_hwc(w3_f, fw3, is_fc=True)
    b3_le, b3_q = quantize_bias_s32(b3_f, fout2, fw3)

    return {
        "fin": FIN_IMG,
        "fw1": fw1,
        "fout1": fout1,
        "shift1": shift1,
        "fw2": fw2,
        "fout2": fout2,
        "shift2": shift2,
        "fw3": fw3,
        "fout3": fout3,
        "shift3": shift3,
        "calib_correct": best_l3["correct_gt"],
        "calib_agree_float": best_l3["agree_flt"],
        "w1_bytes": w1_hwc.tobytes(),
        "b1_bytes": b1_le.tobytes(),
        "w2_bytes": w2_hwc.tobytes(),
        "b2_bytes": b2_le.tobytes(),
        "w3_bytes": w3_hwc.tobytes(),
        "b3_bytes": b3_le.tobytes(),
        "w1_q": w1_q,
        "b1_q": b1_q,
        "w2_q": w2_q,
        "b2_q": b2_q,
        "w3_q": w3_q,
        "b3_q": b3_q,
    }


def build_params_blob(qcfg: dict) -> bytes:
    """Build the 5,384-byte parameter binary from offset 0x0000 to end of B3 (0x1508)."""
    buf = bytearray(PARAMS_BYTES)

    def place(offset: int, data: bytes, expected_len: int) -> None:
        assert len(data) == expected_len, f"Expected {expected_len} bytes at 0x{offset:04X}, got {len(data)}"
        buf[offset : offset + expected_len] = data

    place(OFF_W1, qcfg["w1_bytes"], 72)
    place(OFF_B1, qcfg["b1_bytes"], 32)
    place(OFF_W2, qcfg["w2_bytes"], 1152)
    place(OFF_B2, qcfg["b2_bytes"], 64)
    place(OFF_W3, qcfg["w3_bytes"], 4000)
    place(OFF_B3, qcfg["b3_bytes"], 40)
    return bytes(buf)


# Globals for worker processes in multiprocessing pool
_WORKER_PARAMS_BLOB: bytes = b""
_WORKER_CFGS: tuple[dict, dict, dict] = ({}, {}, {})


def _init_worker(params_blob: bytes, cfg1: dict, cfg2: dict, cfg3: dict) -> None:
    global _WORKER_PARAMS_BLOB, _WORKER_CFGS
    _WORKER_PARAMS_BLOB = params_blob
    _WORKER_CFGS = (cfg1, cfg2, cfg3)


def _eval_chunk_nna_py(args: tuple[int, bytes, bytes]) -> tuple[int, int, bytes]:
    """Run nna_py.nna_run 3 times per image on a contiguous chunk of test images."""
    start_idx, images_chunk, labels_chunk = args
    cfg1, cfg2, cfg3 = _WORKER_CFGS
    params_blob = _WORKER_PARAMS_BLOB

    mem = bytearray(nna_py.NNA_TENSOR_BYTES)
    mem[0 : len(params_blob)] = params_blob

    num_imgs = len(labels_chunk)
    logits_out = bytearray(num_imgs * 10)
    correct = 0

    for i in range(num_imgs):
        img_off = i * 784
        mem[OFF_IMG : OFF_IMG + 784] = images_chunk[img_off : img_off + 784]

        rc1 = nna_py.nna_run(cfg1, mem)
        rc2 = nna_py.nna_run(cfg2, mem)
        rc3 = nna_py.nna_run(cfg3, mem)
        if rc1 != 0 or rc2 != 0 or rc3 != 0:
            raise RuntimeError(f"nna_py.nna_run returned illegal config: {(rc1, rc2, rc3)}")

        raw_logits = mem[OFF_OUT : OFF_OUT + 10]
        logits_out[i * 10 : (i + 1) * 10] = raw_logits

        # Signed int8 argmax with lowest index tie-break
        best_cls = 0
        best_val = raw_logits[0] - 256 if raw_logits[0] >= 128 else raw_logits[0]
        for c in range(1, 10):
            b = raw_logits[c]
            val = b - 256 if b >= 128 else b
            if val > best_val:
                best_val = val
                best_cls = c

        if best_cls == labels_chunk[i]:
            correct += 1

    return start_idx, correct, bytes(logits_out)


def make_layer_cfgs(shift1: int, shift2: int, shift3: int) -> tuple[dict, dict, dict]:
    cfg1 = {
        "src_addr": ADDR_IMG,
        "wgt_addr": ADDR_W1,
        "bias_addr": ADDR_B1,
        "dst_addr": ADDR_FM1,
        "height": 28,
        "width": 28,
        "cin": 1,
        "cout": 8,
        "kernel": nna_py.NNA_KERNEL_3X3,
        "shift": shift1,
        "relu": 1,
        "pool": 1,
    }
    cfg2 = {
        "src_addr": ADDR_FM1,
        "wgt_addr": ADDR_W2,
        "bias_addr": ADDR_B2,
        "dst_addr": ADDR_FM2,
        "height": 13,
        "width": 13,
        "cin": 8,
        "cout": 16,
        "kernel": nna_py.NNA_KERNEL_3X3,
        "shift": shift2,
        "relu": 1,
        "pool": 1,
    }
    cfg3 = {
        "src_addr": ADDR_FM2,
        "wgt_addr": ADDR_W3,
        "bias_addr": ADDR_B3,
        "dst_addr": ADDR_OUT,
        "height": 1,
        "width": 1,
        "cin": 400,
        "cout": 10,
        "kernel": nna_py.NNA_KERNEL_1X1,
        "shift": shift3,
        "relu": 0,
        "pool": 0,
    }
    return cfg1, cfg2, cfg3


def run_nna_py_dataset(
    params_blob: bytes,
    shift1: int,
    shift2: int,
    shift3: int,
    test_images_bytes: bytes,
    test_labels_bytes: bytes,
) -> tuple[int, bytes]:
    """Run all 10,000 test images through nna_py.nna_run (3 calls per image) using bounded CPU workers."""
    total = len(test_labels_bytes)
    cfg1, cfg2, cfg3 = make_layer_cfgs(shift1, shift2, shift3)

    # Split 10,000 images into chunks of 250 for progress reporting
    chunk_size = 250
    tasks = []
    for start in range(0, total, chunk_size):
        end = min(start + chunk_size, total)
        tasks.append(
            (
                start,
                test_images_bytes[start * 784 : end * 784],
                test_labels_bytes[start:end],
            )
        )

    cpu_count = os.cpu_count() or 4
    num_workers = max(1, min(8, cpu_count))
    print(
        f"[NNA-PY] Evaluating {total} test images via nna_py.nna_run "
        f"(3 calls/image, {num_workers} worker processes)...",
        flush=True,
    )

    t0 = time.time()
    results = {}
    done_images = 0
    running_correct = 0

    with mp.Pool(
        processes=num_workers,
        initializer=_init_worker,
        initargs=(params_blob, cfg1, cfg2, cfg3),
    ) as pool:
        for start_idx, corr, logits_chunk in pool.imap_unordered(_eval_chunk_nna_py, tasks):
            results[start_idx] = (corr, logits_chunk)
            chunk_len = len(logits_chunk) // 10
            done_images += chunk_len
            running_correct += corr
            if done_images % 1000 == 0 or done_images == total:
                elapsed = time.time() - t0
                acc_pct = 100.0 * running_correct / done_images
                print(
                    f"[NNA-PY] Progress: {done_images:5d}/{total} images "
                    f"({acc_pct:.2f}% correct so far, {elapsed:.1f}s elapsed)",
                    flush=True,
                )

    # Reconstruct in exact original dataset order
    all_logits = bytearray(total * 10)
    total_correct = 0
    for start in range(0, total, chunk_size):
        corr, logits_chunk = results[start]
        total_correct += corr
        all_logits[start * 10 : start * 10 + len(logits_chunk)] = logits_chunk

    return total_correct, bytes(all_logits)


def train_float_model(
    model: MnistCNN,
    train_loader: DataLoader,
    calib_x_q: torch.Tensor,
    calib_y: torch.Tensor,
    epochs: int,
    lr: float,
) -> None:
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        total = 0
        correct = 0
        for bx_q, by in train_loader:
            bx = bx_q.to(torch.float32) / float(1 << FIN_IMG)
            optimizer.zero_grad()
            out = model(bx)
            loss = F.cross_entropy(out, by)
            loss.backward()
            optimizer.step()

            running_loss += float(loss.item()) * bx.size(0)
            preds = out.argmax(dim=1)
            correct += int((preds == by).sum().item())
            total += bx.size(0)

        scheduler.step()
        model.eval()
        with torch.no_grad():
            calib_out = model(calib_x_q.to(torch.float32) / float(1 << FIN_IMG))
            calib_acc = 100.0 * float((calib_out.argmax(dim=1) == calib_y).sum().item()) / calib_y.size(0)
        print(
            f"[Train] Epoch {epoch:2d}/{epochs}: loss={running_loss / total:.4f}, "
            f"train_acc={100.0 * correct / total:.2f}%, calib_acc={calib_acc:.2f}%",
            flush=True,
        )


def run_qat_finetune(
    model: MnistCNN,
    train_loader: DataLoader,
    qcfg: dict,
    epochs: int = QAT_EPOCHS,
) -> None:
    """Quantization-Aware Training (QAT) using Straight-Through Estimator on power-of-two scales."""
    print(f"[QAT] Starting quantization-aware fine-tuning for {epochs} epochs...", flush=True)
    optimizer = torch.optim.Adam(model.parameters(), lr=3e-4)
    fw1, fout1 = qcfg["fw1"], qcfg["fout1"]
    fw2, fout2 = qcfg["fw2"], qcfg["fout2"]
    fw3, fout3 = qcfg["fw3"], qcfg["fout3"]

    for epoch in range(1, epochs + 1):
        model.train()
        correct = 0
        total = 0
        for bx_q, by in train_loader:
            bx = bx_q.to(torch.float32) / float(2.0 ** FIN_IMG)
            optimizer.zero_grad()

            w1_q = fake_quant_int8(model.conv1.weight, fw1, relu=False)
            b1_q = fake_quant_bias(model.conv1.bias, FIN_IMG + fw1)
            x1 = F.conv2d(bx, w1_q, b1_q, stride=1, padding=0)
            x1 = fake_quant_int8(x1, fout1, relu=True)
            x1 = F.max_pool2d(x1, kernel_size=2, stride=2, ceil_mode=False)

            w2_q = fake_quant_int8(model.conv2.weight, fw2, relu=False)
            b2_q = fake_quant_bias(model.conv2.bias, fout1 + fw2)
            x2 = F.conv2d(x1, w2_q, b2_q, stride=1, padding=0)
            x2 = fake_quant_int8(x2, fout2, relu=True)
            x2 = F.max_pool2d(x2, kernel_size=2, stride=2, ceil_mode=False)

            x2_flat = x2.permute(0, 2, 3, 1).contiguous().view(x2.size(0), -1)
            w3_q = fake_quant_int8(model.fc.weight, fw3, relu=False)
            b3_q = fake_quant_bias(model.fc.bias, fout2 + fw3)
            out = F.linear(x2_flat, w3_q, b3_q)
            out = fake_quant_int8(out, fout3, relu=False)

            loss = F.cross_entropy(out, by)
            loss.backward()
            optimizer.step()

            correct += int((out.argmax(dim=1) == by).sum().item())
            total += bx.size(0)

        print(f"[QAT] Epoch {epoch}/{epochs}: train_acc={100.0 * correct / total:.2f}%", flush=True)


def write_outputs(
    out_dir: Path,
    params_blob: bytes,
    shift1: int,
    shift2: int,
    shift3: int,
    test_images_bytes: bytes,
    test_labels_bytes: bytes,
    ref_logits_bytes: bytes,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    params_path = out_dir / "mnist_params.bin"
    cfg_path = out_dir / "mnist_cfg.h"
    images_path = out_dir / "test_images.bin"
    labels_path = out_dir / "test_labels.bin"
    logits_path = out_dir / "ref_logits.bin"

    assert len(params_blob) == 5384
    assert len(test_images_bytes) == 7_840_000
    assert len(test_labels_bytes) == 10_000
    assert len(ref_logits_bytes) == 100_000

    params_path.write_bytes(params_blob)
    images_path.write_bytes(test_images_bytes)
    labels_path.write_bytes(test_labels_bytes)
    logits_path.write_bytes(ref_logits_bytes)

    cfg_header = (
        "#ifndef MNIST_CFG_H\n"
        "#define MNIST_CFG_H\n\n"
        f"#define MNIST_SHIFT1 {shift1}u\n"
        f"#define MNIST_SHIFT2 {shift2}u\n"
        f"#define MNIST_SHIFT3 {shift3}u\n\n"
        "#endif /* MNIST_CFG_H */\n"
    )
    cfg_path.write_text(cfg_header, encoding="utf-8")


def main() -> int:
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    set_seed(SEED)

    out_dir = SCRIPT_DIR / "out"
    data_dir = out_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    print(
        f"[Config] seed={SEED}, batch_size={BATCH_SIZE}, epochs={EPOCHS}, lr={LR}, "
        f"calib_count={CALIB_COUNT}, fin={FIN_IMG}",
        flush=True,
    )

    train_ds = datasets.MNIST(root=str(data_dir), train=True, download=True)
    test_ds = datasets.MNIST(root=str(data_dir), train=False, download=True)

    # Integer input x_q = pixel >> 1 (0..127), shape (N, 1, 28, 28)
    train_x_q = (train_ds.data.to(torch.uint8) >> 1).unsqueeze(1).to(torch.int16)
    train_y = train_ds.targets.to(torch.long)

    test_x_q = (test_ds.data.to(torch.uint8) >> 1).unsqueeze(1).to(torch.int16)
    test_y = test_ds.targets.to(torch.long)

    # Fixed 1,000 training images for scale calibration (first 1,000 of training set)
    calib_x_q = train_x_q[:CALIB_COUNT]
    calib_y = train_y[:CALIB_COUNT]

    g = torch.Generator()
    g.manual_seed(SEED)
    train_loader = DataLoader(
        TensorDataset(train_x_q, train_y),
        batch_size=BATCH_SIZE,
        shuffle=True,
        generator=g,
    )

    model = MnistCNN()
    train_float_model(model, train_loader, calib_x_q, calib_y, epochs=EPOCHS, lr=LR)

    qcfg = calibrate_scales(model, calib_x_q, calib_y)
    print(
        f"[Calib] 1000 train images: correct={qcfg['calib_correct']}/{CALIB_COUNT} "
        f"({100.0 * qcfg['calib_correct'] / CALIB_COUNT:.2f}%), "
        f"fw=({qcfg['fw1']}, {qcfg['fw2']}, {qcfg['fw3']}), "
        f"fout=({qcfg['fout1']}, {qcfg['fout2']}, {qcfg['fout3']}), "
        f"shifts=({qcfg['shift1']}, {qcfg['shift2']}, {qcfg['shift3']})",
        flush=True,
    )

    # Check calibration accuracy; if below 97.5% on calibration, run QAT before touching test
    if qcfg["calib_correct"] < int(0.975 * CALIB_COUNT):
        run_qat_finetune(model, train_loader, qcfg, epochs=QAT_EPOCHS)
        qcfg = calibrate_scales(model, calib_x_q, calib_y)
        print(
            f"[Calib-QAT] 1000 train images: correct={qcfg['calib_correct']}/{CALIB_COUNT}, "
            f"shifts=({qcfg['shift1']}, {qcfg['shift2']}, {qcfg['shift3']})",
            flush=True,
        )

    # Prepare raw test image bytes (10,000 * 784) and label bytes (10,000) in exact dataset order
    test_images_np = test_x_q.squeeze(1).contiguous().numpy().astype(np.int8)
    test_labels_np = test_y.contiguous().numpy().astype(np.uint8)
    test_images_bytes = test_images_np.tobytes()
    test_labels_bytes = test_labels_np.tobytes()

    params_blob = build_params_blob(qcfg)
    correct_test, ref_logits_bytes = run_nna_py_dataset(
        params_blob,
        qcfg["shift1"],
        qcfg["shift2"],
        qcfg["shift3"],
        test_images_bytes,
        test_labels_bytes,
    )

    # If int8 test accuracy is below 97%, trigger QAT fallback as specified in T022
    if correct_test < 9700:
        print(
            f"[Warn] Post-training int8 accuracy {correct_test}/10000 < 97%. Running QAT...",
            flush=True,
        )
        run_qat_finetune(model, train_loader, qcfg, epochs=QAT_EPOCHS)
        qcfg = calibrate_scales(model, calib_x_q, calib_y)
        params_blob = build_params_blob(qcfg)
        correct_test, ref_logits_bytes = run_nna_py_dataset(
            params_blob,
            qcfg["shift1"],
            qcfg["shift2"],
            qcfg["shift3"],
            test_images_bytes,
            test_labels_bytes,
        )

    write_outputs(
        out_dir=out_dir,
        params_blob=params_blob,
        shift1=qcfg["shift1"],
        shift2=qcfg["shift2"],
        shift3=qcfg["shift3"],
        test_images_bytes=test_images_bytes,
        test_labels_bytes=test_labels_bytes,
        ref_logits_bytes=ref_logits_bytes,
    )

    acc_pct = 100.0 * correct_test / len(test_labels_bytes)
    print(
        f"RESULT: correct={correct_test}/{len(test_labels_bytes)} ({acc_pct:.2f}%), "
        f"shift1={qcfg['shift1']}, shift2={qcfg['shift2']}, shift3={qcfg['shift3']}",
        flush=True,
    )

    if not (0 <= qcfg["shift1"] <= 31 and 0 <= qcfg["shift2"] <= 31 and 0 <= qcfg["shift3"] <= 31):
        print("ERROR: shift out of range 0..31", file=sys.stderr)
        return 1
    if correct_test < 9700:
        print(f"ERROR: int8 accuracy {acc_pct:.2f}% is below 97.00%", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    mp.freeze_support()
    sys.exit(main())
