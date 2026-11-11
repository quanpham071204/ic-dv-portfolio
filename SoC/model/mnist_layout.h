#ifndef MNIST_LAYOUT_H
#define MNIST_LAYOUT_H

#define MNIST_TENSOR_BASE 0x10000000u

/* Offsets relative to MNIST_TENSOR_BASE (0x10000000) */
#define MNIST_OFF_W1   0x0000u  /* 8 * 3 * 3 * 1  =   72 bytes (0x0000..0x0047) */
#define MNIST_OFF_B1   0x0048u  /* 8 * 4          =   32 bytes (0x0048..0x0067) */
#define MNIST_OFF_W2   0x0080u  /* 16 * 3 * 3 * 8 = 1152 bytes (0x0080..0x04FF) */
#define MNIST_OFF_B2   0x0500u  /* 16 * 4         =   64 bytes (0x0500..0x053F) */
#define MNIST_OFF_W3   0x0540u  /* 10 * 1 * 1 * 400 = 4000 bytes (0x0540..0x14DF) */
#define MNIST_OFF_B3   0x14E0u  /* 10 * 4         =   40 bytes (0x14E0..0x1507) */
#define MNIST_OFF_IMG  0x1800u  /* 28 * 28 * 1    =  784 bytes (0x1800..0x1B0F) */
#define MNIST_OFF_FM1  0x1C00u  /* 13 * 13 * 8    = 1352 bytes (0x1C00..0x2147) */
#define MNIST_OFF_FM2  0x2200u  /* 5 * 5 * 16     =  400 bytes (0x2200..0x238F) */
#define MNIST_OFF_OUT  0x2400u  /* 1 * 1 * 10     =   10 bytes (0x2400..0x2409) */

/* Absolute addresses in tensor RAM */
#define MNIST_ADDR_W1  (MNIST_TENSOR_BASE + MNIST_OFF_W1)
#define MNIST_ADDR_B1  (MNIST_TENSOR_BASE + MNIST_OFF_B1)
#define MNIST_ADDR_W2  (MNIST_TENSOR_BASE + MNIST_OFF_W2)
#define MNIST_ADDR_B2  (MNIST_TENSOR_BASE + MNIST_OFF_B2)
#define MNIST_ADDR_W3  (MNIST_TENSOR_BASE + MNIST_OFF_W3)
#define MNIST_ADDR_B3  (MNIST_TENSOR_BASE + MNIST_OFF_B3)
#define MNIST_ADDR_IMG (MNIST_TENSOR_BASE + MNIST_OFF_IMG)
#define MNIST_ADDR_FM1 (MNIST_TENSOR_BASE + MNIST_OFF_FM1)
#define MNIST_ADDR_FM2 (MNIST_TENSOR_BASE + MNIST_OFF_FM2)
#define MNIST_ADDR_OUT (MNIST_TENSOR_BASE + MNIST_OFF_OUT)

/* Region sizes in bytes */
#define MNIST_W1_BYTES      72u
#define MNIST_B1_BYTES      32u
#define MNIST_W2_BYTES      1152u
#define MNIST_B2_BYTES      64u
#define MNIST_W3_BYTES      4000u
#define MNIST_B3_BYTES      40u
#define MNIST_PARAMS_BYTES  5384u  /* 0x0000 to end of B3 (0x14E0 + 40 = 0x1508 = 5384) */

#define MNIST_IMG_BYTES     784u
#define MNIST_FM1_BYTES     1352u
#define MNIST_FM2_BYTES     400u
#define MNIST_OUT_BYTES     10u
#define MNIST_TEST_COUNT    10000u

#endif /* MNIST_LAYOUT_H */
