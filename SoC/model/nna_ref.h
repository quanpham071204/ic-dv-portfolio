#ifndef NNA_REF_H
#define NNA_REF_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define NNA_TENSOR_BASE  0x10000000u
#define NNA_TENSOR_BYTES 65536u          /* lũy thừa của 2 */
#define NNA_KERNEL_1X1 0u
#define NNA_KERNEL_3X3 1u
#define NNA_KERNEL_1X3 2u

typedef struct {
    uint32_t src_addr, wgt_addr, bias_addr, dst_addr;  /* địa chỉ tuyệt đối */
    uint32_t height, width;   /* trường DIM  */
    uint32_t cin, cout;       /* trường CHAN */
    uint32_t kernel;          /* 0, 1, 2; 3 là illegal */
    uint32_t shift;           /* 0..31 */
    uint32_t relu, pool;      /* 0 hoặc 1 */
} nna_cfg_t;

/* 1 nếu cấu hình illegal theo SPEC mục 5, ngược lại 0 */
int nna_cfg_illegal(const nna_cfg_t *cfg);

/* Chạy một lớp trên ảnh bộ nhớ tensor RAM (mảng NNA_TENSOR_BYTES byte).
 * Trả 1 và KHÔNG đụng bộ nhớ nếu illegal; trả 0 nếu đã chạy. */
int nna_run(const nna_cfg_t *cfg, uint8_t *tensor_ram);

/* Kích thước đầu ra (sau pool nếu bật); chỉ gọi với cấu hình hợp lệ */
void nna_out_dims(const nna_cfg_t *cfg, uint32_t *hout, uint32_t *wout);

#ifdef __cplusplus
}
#endif

#endif /* NNA_REF_H */
