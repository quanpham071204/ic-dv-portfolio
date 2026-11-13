/* Hand-optimised plain-C MNIST inference.
 *
 * model/nna_ref.c is the golden model: written to be read and to match the
 * specification line by line. It recomputes every index with multiplications
 * and reads every byte through a helper that masks the address. This file is
 * what a software engineer would write when speed matters, with the same
 * arithmetic (SPEC section 5), so the outputs are bit-identical:
 *
 *   - running pointers instead of index multiplications (the trick the NNA
 *     engine uses, notebook section 7.8);
 *   - a 3x3 window is three contiguous runs of 3*Cin bytes, both in the HWC
 *     input and in the [Cout][Kh][Kw][Cin] weights, so one output point is
 *     three straight dot products;
 *   - the inner dot product is unrolled;
 *   - layer sizes are compile-time constants, so the compiler specialises
 *     each layer;
 *   - pooling takes the maximum of the four raw sums first and rounds,
 *     saturates and applies ReLU once. This is exact because those three
 *     steps never reverse the order of two values (they are monotonic) and
 *     the four sums share one bias.
 */
#include "mnist_fast.h"
#include "mnist_layout.h"
#include "mnist_cfg.h"

#define INLINE static inline __attribute__((always_inline))

INLINE int32_t dot(const int8_t *a, const int8_t *w, uint32_t n)
{
    int32_t s = 0;
    while (n >= 4u) {
        s += a[0] * w[0] + a[1] * w[1] + a[2] * w[2] + a[3] * w[3];
        a += 4;
        w += 4;
        n -= 4u;
    }
    while (n != 0u) {
        s += *a++ * *w++;
        --n;
    }
    return s;
}

/* Round, shift, saturate, ReLU: same exact 33-bit method as nna_ref.c
 * (shift is 1..31 here). */
INLINE int32_t post(int32_t bias, int32_t sum, uint32_t shift, int relu)
{
    int32_t y = sum + (int32_t)(1u << (shift - 1u));
    int32_t half = (bias & y) + ((bias ^ y) >> 1);
    int32_t v = half >> (shift - 1u);
    if (v > 127) {
        v = 127;
    } else if (v < -128) {
        v = -128;
    }
    if (relu && v < 0) {
        v = 0;
    }
    return v;
}

INLINE int32_t win3x3(const int8_t *in, const int8_t *w, uint32_t row_bytes, uint32_t run)
{
    return dot(in, w, run) + dot(in + row_bytes, w + run, run) +
           dot(in + 2u * row_bytes, w + 2u * run, run);
}

/* conv 3x3 + ReLU + 2x2 max-pool; input side x side x cin. */
INLINE void conv3x3_relu_pool(const int8_t *src, const int8_t *wgt, const int32_t *bias,
                              int8_t *dst, uint32_t side, uint32_t cin, uint32_t cout, uint32_t shift)
{
    const uint32_t row_bytes = side * cin;
    const uint32_t run = 3u * cin;
    const uint32_t out_side = (side - 2u) >> 1;
    uint32_t ph, pw, co;

    for (ph = 0u; ph < out_side; ++ph) {
        const int8_t *in = src + 2u * ph * row_bytes;
        for (pw = 0u; pw < out_side; ++pw) {
            const int8_t *w = wgt;
            for (co = 0u; co < cout; ++co) {
                int32_t m = win3x3(in, w, row_bytes, run);
                int32_t s = win3x3(in + cin, w, row_bytes, run);
                if (s > m) {
                    m = s;
                }
                s = win3x3(in + row_bytes, w, row_bytes, run);
                if (s > m) {
                    m = s;
                }
                s = win3x3(in + row_bytes + cin, w, row_bytes, run);
                if (s > m) {
                    m = s;
                }
                *dst++ = (int8_t)post(bias[co], m, shift, 1);
                w += 3u * run;
            }
            in += 2u * cin;
        }
    }
}

void mnist_fast(uint8_t *ram, uint32_t off_fm1, uint32_t off_fm2, uint32_t off_out)
{
    const int8_t *r = (const int8_t *)ram;
    const int8_t *w3 = r + MNIST_OFF_W3;
    const int32_t *b3 = (const int32_t *)(const void *)(ram + MNIST_OFF_B3);
    uint32_t co;

    conv3x3_relu_pool(r + MNIST_OFF_IMG, r + MNIST_OFF_W1,
                      (const int32_t *)(const void *)(ram + MNIST_OFF_B1),
                      (int8_t *)ram + off_fm1, 28u, 1u, 8u, MNIST_SHIFT1);
    conv3x3_relu_pool(r + off_fm1, r + MNIST_OFF_W2,
                      (const int32_t *)(const void *)(ram + MNIST_OFF_B2),
                      (int8_t *)ram + off_fm2, 13u, 8u, 16u, MNIST_SHIFT2);
    for (co = 0u; co < 10u; ++co) {
        ram[off_out + co] = (uint8_t)post(b3[co], dot(r + off_fm2, w3, 400u), MNIST_SHIFT3, 0);
        w3 += 400;
    }
}
