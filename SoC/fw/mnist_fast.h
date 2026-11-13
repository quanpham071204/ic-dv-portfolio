#ifndef MNIST_FAST_H
#define MNIST_FAST_H

#include <stdint.h>

/* Hand-optimised plain-C MNIST inference: the second software baseline for
 * the speed-up measurement (see mnist_fast.c). Reads the image, weights and
 * biases at their usual places in the tensor RAM image `ram` (offsets of
 * model/mnist_layout.h) and writes the three layer outputs at the given
 * offsets. The results are bit-identical to model/nna_ref.c. */
void mnist_fast(uint8_t *ram, uint32_t off_fm1, uint32_t off_fm2, uint32_t off_out);

#endif /* MNIST_FAST_H */
