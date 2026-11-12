#ifndef FILTERS_H
#define FILTERS_H

/* Image-filter demo (SPEC section 6): 3x3 Sobel and box blur on the 28x28
 * grayscale image that is in the tensor RAM, one NNA run per filter.
 * This header is shared by the firmware and by the test bench, so both use
 * the same kernels and the same tensor RAM offsets.
 *
 * Sobel: two output channels in one run, channel 0 = horizontal gradient
 * (gx), channel 1 = vertical gradient (gy); result = round(g / 4), signed,
 * ReLU off, saturated to int8. Output 26 x 26 x 2 = 1352 bytes.
 * Blur: nine weights of 7 and shift 6, i.e. sum * 7 / 64, which is within
 * 1.6 % of the true box blur sum / 9 (7 * 9 = 63). Output 26 x 26 = 676 bytes.
 */
#include <stdint.h>

#define FILT_OFF_SOBEL_W   0x4000u   /* 2 * 3 * 3 * 1 = 18 bytes */
#define FILT_OFF_SOBEL_B   0x4020u   /* 2 words, both 0          */
#define FILT_OFF_BLUR_W    0x4040u   /* 9 bytes                  */
#define FILT_OFF_BLUR_B    0x4050u   /* 1 word, 0                */
#define FILT_OFF_SOBEL_NNA 0x4400u   /* 1352 bytes */
#define FILT_OFF_SOBEL_C   0x4C00u   /* 1352 bytes */
#define FILT_OFF_BLUR_NNA  0x5400u   /* 676 bytes  */
#define FILT_OFF_BLUR_C    0x5800u   /* 676 bytes  */

#define FILT_SOBEL_BYTES 1352u
#define FILT_BLUR_BYTES  676u
#define FILT_SOBEL_SHIFT 2u
#define FILT_BLUR_SHIFT  6u

/* Weight order is [Cout][Kh][Kw][Cin] (SPEC section 5). */
static const int8_t filt_sobel_w[18] = {
    -1, 0, 1,  -2, 0, 2,  -1, 0, 1,     /* gx */
    -1, -2, -1,  0, 0, 0,  1, 2, 1      /* gy */
};
static const int8_t filt_blur_w[9] = { 7, 7, 7, 7, 7, 7, 7, 7, 7 };

#endif /* FILTERS_H */
