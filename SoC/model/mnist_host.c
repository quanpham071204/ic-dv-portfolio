#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "nna_ref.h"
#include "mnist_layout.h"
#include "out/mnist_cfg.h"

static int load_exact_file(const char *path, uint8_t *buf, size_t expected_bytes)
{
    FILE *fp = fopen(path, "rb");
    size_t nread;
    int extra;

    if (fp == NULL) {
        fprintf(stderr, "ERROR: cannot open file: %s\n", path);
        return -1;
    }

    nread = fread(buf, 1u, expected_bytes, fp);
    if (nread != expected_bytes) {
        fprintf(stderr, "ERROR: file %s too short (read %zu, expected %zu bytes)\n",
                path, nread, expected_bytes);
        fclose(fp);
        return -1;
    }

    extra = fgetc(fp);
    fclose(fp);
    if (extra != EOF) {
        fprintf(stderr, "ERROR: file %s is larger than expected %zu bytes\n",
                path, expected_bytes);
        return -1;
    }

    return 0;
}

static uint32_t argmax_s8_tie_lowest(const uint8_t *raw_logits, uint32_t count)
{
    uint32_t best_idx = 0u;
    int8_t best_val = (int8_t)raw_logits[0];
    uint32_t i;

    for (i = 1u; i < count; ++i) {
        int8_t val = (int8_t)raw_logits[i];
        if (val > best_val) {
            best_val = val;
            best_idx = i;
        }
    }
    return best_idx;
}

int main(int argc, char **argv)
{
    const char *params_path = (argc > 1) ? argv[1] : "model/out/mnist_params.bin";
    const char *images_path = (argc > 2) ? argv[2] : "model/out/test_images.bin";
    const char *labels_path = (argc > 3) ? argv[3] : "model/out/test_labels.bin";
    const char *logits_path = (argc > 4) ? argv[4] : "model/out/ref_logits.bin";

    const size_t total_images_bytes = (size_t)MNIST_TEST_COUNT * (size_t)MNIST_IMG_BYTES;
    const size_t total_labels_bytes = (size_t)MNIST_TEST_COUNT;
    const size_t total_logits_bytes = (size_t)MNIST_TEST_COUNT * (size_t)MNIST_OUT_BYTES;

    uint8_t *params_buf = NULL;
    uint8_t *images_buf = NULL;
    uint8_t *labels_buf = NULL;
    uint8_t *ref_logits_buf = NULL;
    uint8_t tensor_ram[NNA_TENSOR_BYTES];

    uint32_t mismatch_images = 0u;
    uint32_t correct_images = 0u;
    uint32_t idx;
    int exit_code = 1;

    nna_cfg_t cfg1 = {
        MNIST_ADDR_IMG, MNIST_ADDR_W1, MNIST_ADDR_B1, MNIST_ADDR_FM1,
        28u, 28u, 1u, 8u, NNA_KERNEL_3X3, MNIST_SHIFT1, 1u, 1u
    };
    nna_cfg_t cfg2 = {
        MNIST_ADDR_FM1, MNIST_ADDR_W2, MNIST_ADDR_B2, MNIST_ADDR_FM2,
        13u, 13u, 8u, 16u, NNA_KERNEL_3X3, MNIST_SHIFT2, 1u, 1u
    };
    nna_cfg_t cfg3 = {
        MNIST_ADDR_FM2, MNIST_ADDR_W3, MNIST_ADDR_B3, MNIST_ADDR_OUT,
        1u, 1u, 400u, 10u, NNA_KERNEL_1X1, MNIST_SHIFT3, 0u, 0u
    };

    if (nna_cfg_illegal(&cfg1) || nna_cfg_illegal(&cfg2) || nna_cfg_illegal(&cfg3)) {
        fprintf(stderr, "ERROR: illegal layer configuration (shifts: %u, %u, %u)\n",
                (unsigned)MNIST_SHIFT1, (unsigned)MNIST_SHIFT2, (unsigned)MNIST_SHIFT3);
        return 2;
    }

    params_buf = (uint8_t *)malloc(MNIST_PARAMS_BYTES);
    images_buf = (uint8_t *)malloc(total_images_bytes);
    labels_buf = (uint8_t *)malloc(total_labels_bytes);
    ref_logits_buf = (uint8_t *)malloc(total_logits_bytes);

    if (params_buf == NULL || images_buf == NULL || labels_buf == NULL || ref_logits_buf == NULL) {
        fprintf(stderr, "ERROR: out of host memory\n");
        goto cleanup;
    }

    if (load_exact_file(params_path, params_buf, MNIST_PARAMS_BYTES) != 0 ||
        load_exact_file(images_path, images_buf, total_images_bytes) != 0 ||
        load_exact_file(labels_path, labels_buf, total_labels_bytes) != 0 ||
        load_exact_file(logits_path, ref_logits_buf, total_logits_bytes) != 0) {
        exit_code = 2;
        goto cleanup;
    }

    memset(tensor_ram, 0, sizeof(tensor_ram));
    memcpy(tensor_ram + MNIST_OFF_W1, params_buf, MNIST_PARAMS_BYTES);

    for (idx = 0u; idx < MNIST_TEST_COUNT; ++idx) {
        const uint8_t *img_ptr = images_buf + (size_t)idx * MNIST_IMG_BYTES;
        const uint8_t *ref_ptr = ref_logits_buf + (size_t)idx * MNIST_OUT_BYTES;
        const uint8_t *out_ptr = tensor_ram + MNIST_OFF_OUT;
        uint32_t pred;
        uint32_t c;
        int has_diff = 0;

        memcpy(tensor_ram + MNIST_OFF_IMG, img_ptr, MNIST_IMG_BYTES);

        if (nna_run(&cfg1, tensor_ram) != 0 ||
            nna_run(&cfg2, tensor_ram) != 0 ||
            nna_run(&cfg3, tensor_ram) != 0) {
            fprintf(stderr, "ERROR: nna_run failed at image %u\n", idx);
            exit_code = 2;
            goto cleanup;
        }

        for (c = 0u; c < MNIST_OUT_BYTES; ++c) {
            if ((int8_t)out_ptr[c] != (int8_t)ref_ptr[c]) {
                has_diff = 1;
                break;
            }
        }
        if (has_diff) {
            mismatch_images++;
        }

        pred = argmax_s8_tie_lowest(out_ptr, MNIST_OUT_BYTES);
        if (pred == (uint32_t)labels_buf[idx]) {
            correct_images++;
        }
    }

    printf("MNIST C host check: correct=%u/%u (%.2f%%), mismatch_images=%u, shifts=(%u, %u, %u)\n",
           correct_images,
           MNIST_TEST_COUNT,
           100.0 * (double)correct_images / (double)MNIST_TEST_COUNT,
           mismatch_images,
           (unsigned)MNIST_SHIFT1,
           (unsigned)MNIST_SHIFT2,
           (unsigned)MNIST_SHIFT3);

    exit_code = (mismatch_images == 0u) ? 0 : 1;

cleanup:
    free(params_buf);
    free(images_buf);
    free(labels_buf);
    free(ref_logits_buf);
    return exit_code;
}
