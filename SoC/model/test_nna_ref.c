#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "nna_ref.h"

static int g_fails = 0;

static void report_case(const char *name, int ok)
{
    if (ok) {
        printf("PASS  %s\n", name);
    } else {
        printf("FAIL  %s\n", name);
        g_fails++;
    }
}

static void write_s8_buf(uint8_t *ram, uint32_t addr, const int8_t *vals, uint32_t len)
{
    uint32_t i;
    for (i = 0u; i < len; ++i) {
        uint32_t off = (addr + i - NNA_TENSOR_BASE) & (NNA_TENSOR_BYTES - 1u);
        ram[off] = (uint8_t)vals[i];
    }
}

static void write_s32_le(uint8_t *ram, uint32_t addr, uint32_t idx, int32_t val)
{
    uint32_t u = (uint32_t)val;
    uint32_t base = addr + (idx << 2);
    ram[(base + 0u - NNA_TENSOR_BASE) & (NNA_TENSOR_BYTES - 1u)] = (uint8_t)(u & 0xFFu);
    ram[(base + 1u - NNA_TENSOR_BASE) & (NNA_TENSOR_BYTES - 1u)] = (uint8_t)((u >> 8) & 0xFFu);
    ram[(base + 2u - NNA_TENSOR_BASE) & (NNA_TENSOR_BYTES - 1u)] = (uint8_t)((u >> 16) & 0xFFu);
    ram[(base + 3u - NNA_TENSOR_BASE) & (NNA_TENSOR_BYTES - 1u)] = (uint8_t)((u >> 24) & 0xFFu);
}

static int check_out_s8(const uint8_t *ram, uint32_t dst_addr, const int8_t *want, uint32_t len)
{
    uint32_t i;
    for (i = 0u; i < len; ++i) {
        uint32_t off = (dst_addr + i - NNA_TENSOR_BASE) & (NNA_TENSOR_BYTES - 1u);
        int8_t got = (int8_t)ram[off];
        if (got != want[i]) {
            printf("      mismatch at index %u: got %d, want %d\n", i, (int)got, (int)want[i]);
            return 0;
        }
    }
    return 1;
}

/* 1. Bài 7.5 của sổ: ảnh 2x2 [1,-5,5,7], kernel 1x1, wgt=2, bias=-1, shift=1 */
static void test_group_1_notebook_7_5(void)
{
    uint8_t ram[NNA_TENSOR_BYTES];
    const int8_t img[4] = { 1, -5, 5, 7 };
    const int8_t wgt[1] = { 2 };
    const int8_t want_pool1_relu1[1] = { 7 };
    const int8_t want_pool0_relu1[4] = { 1, 0, 5, 7 };
    const int8_t want_pool0_relu0[4] = { 1, -5, 5, 7 };
    uint32_t hout = 0u, wout = 0u;

    nna_cfg_t cfg = {
        0x10000000u, 0x10000100u, 0x10000200u, 0x10000300u,
        2u, 2u, 1u, 1u, NNA_KERNEL_1X1, 1u, 1u, 1u
    };

    memset(ram, 0, sizeof(ram));
    write_s8_buf(ram, cfg.src_addr, img, 4u);
    write_s8_buf(ram, cfg.wgt_addr, wgt, 1u);
    write_s32_le(ram, cfg.bias_addr, 0u, -1);

    nna_out_dims(&cfg, &hout, &wout);
    report_case("1a. Notebook 7.5 (relu=1, pool=1 -> [7])",
                nna_run(&cfg, ram) == 0 && hout == 1u && wout == 1u &&
                check_out_s8(ram, cfg.dst_addr, want_pool1_relu1, 1u));

    cfg.relu = 1u;
    cfg.pool = 0u;
    nna_out_dims(&cfg, &hout, &wout);
    report_case("1b. Notebook 7.5 (relu=1, pool=0 -> [1,0,5,7])",
                nna_run(&cfg, ram) == 0 && hout == 2u && wout == 2u &&
                check_out_s8(ram, cfg.dst_addr, want_pool0_relu1, 4u));

    cfg.relu = 0u;
    cfg.pool = 0u;
    nna_out_dims(&cfg, &hout, &wout);
    report_case("1c. Notebook 7.5 (relu=0, pool=0 -> [1,-5,5,7])",
                nna_run(&cfg, ram) == 0 && hout == 2u && wout == 2u &&
                check_out_s8(ram, cfg.dst_addr, want_pool0_relu0, 4u));
}

/* 2. Phản ví dụ tràn 32 bit (L08):
 * - Ca 2a: ảnh 1x1 = 0, wgt = 0, bias = 2147483647 (0x7FFFFFFF), shift = 1.
 *   Tính đúng 33 bit: (2147483647 + 1) >>> 1 = 2147483648 >>> 1 = 1073741824,
 *   bão hòa về int8 được 127 (nếu cộng 32 bit có dấu sẽ tràn thành -2147483648,
 *   dịch phải ra -1073741824, bão hòa thành -128).
 * - Ca 2b: ảnh 1x1 = 0, wgt = 0, bias = -2147483648 (-2^31), shift = 31.
 *   Phép tính theo công thức SPEC mục 5 bước 3:
 *     acc = bias + sum = -2147483648 + 0 = -2147483648 = -2^31.
 *     Số hạng làm tròn: 1 << (shift - 1) = 1 << 30 = 1073741824 = 2^30.
 *     Tổng trước dịch: acc + (1 << 30) = -2147483648 + 1073741824 = -1073741824 = -2^30.
 *     Dịch phải số học 31 bit: (-1073741824) >>> 31 = floor(-2^30 / 2^31) = floor(-0.5) = -1.
 *     Bão hòa int8: -1. Vậy với relu = 0 kết quả là -1 (với relu = 1 thì max(-1, 0) = 0). */
static void test_group_2_overflow_l08(void)
{
    uint8_t ram[NNA_TENSOR_BYTES];
    const int8_t zero[1] = { 0 };
    const int8_t want_max[1] = { 127 };
    const int8_t want_min_relu0[1] = { -1 };
    const int8_t want_min_relu1[1] = { 0 };

    nna_cfg_t cfg = {
        0x10000000u, 0x10000100u, 0x10000200u, 0x10000300u,
        1u, 1u, 1u, 1u, NNA_KERNEL_1X1, 1u, 0u, 0u
    };

    memset(ram, 0, sizeof(ram));
    write_s8_buf(ram, cfg.src_addr, zero, 1u);
    write_s8_buf(ram, cfg.wgt_addr, zero, 1u);
    write_s32_le(ram, cfg.bias_addr, 0u, 2147483647);

    report_case("2a. L08 overflow counter-example (bias=INT32_MAX, shift=1 -> 127)",
                nna_run(&cfg, ram) == 0 && check_out_s8(ram, cfg.dst_addr, want_max, 1u));

    cfg.shift = 31u;
    cfg.relu = 0u;
    write_s32_le(ram, cfg.bias_addr, 0u, (int32_t)0x80000000u);
    report_case("2b. L08 INT32_MIN (bias=-2147483648, shift=31, relu=0 -> -1)",
                nna_run(&cfg, ram) == 0 && check_out_s8(ram, cfg.dst_addr, want_min_relu0, 1u));

    cfg.relu = 1u;
    report_case("2c. L08 INT32_MIN (bias=-2147483648, shift=31, relu=1 -> 0)",
                nna_run(&cfg, ram) == 0 && check_out_s8(ram, cfg.dst_addr, want_min_relu1, 1u));
}

/* 3. Làm tròn: acc 5, shift 1 -> 3; acc -5, shift 1 -> -2; shift 0 giữ nguyên */
static void test_group_3_rounding(void)
{
    uint8_t ram[NNA_TENSOR_BYTES];
    const int8_t img[2] = { 5, -5 };
    const int8_t wgt[1] = { 1 };
    const int8_t want_s1[2] = { 3, -2 };
    const int8_t want_s0[2] = { 5, -5 };

    nna_cfg_t cfg = {
        0x10000000u, 0x10000100u, 0x10000200u, 0x10000300u,
        1u, 2u, 1u, 1u, NNA_KERNEL_1X1, 1u, 0u, 0u
    };

    memset(ram, 0, sizeof(ram));
    write_s8_buf(ram, cfg.src_addr, img, 2u);
    write_s8_buf(ram, cfg.wgt_addr, wgt, 1u);
    write_s32_le(ram, cfg.bias_addr, 0u, 0);

    report_case("3a. Rounding half up (acc=[5,-5], shift=1 -> [3,-2])",
                nna_run(&cfg, ram) == 0 && check_out_s8(ram, cfg.dst_addr, want_s1, 2u));

    cfg.shift = 0u;
    report_case("3b. Rounding shift=0 unchanged (acc=[5,-5], shift=0 -> [5,-5])",
                nna_run(&cfg, ram) == 0 && check_out_s8(ram, cfg.dst_addr, want_s0, 2u));
}

/* 4. Bão hòa: acc 140 -> 127; acc -150 -> -128 */
static void test_group_4_saturation(void)
{
    uint8_t ram[NNA_TENSOR_BYTES];
    const int8_t img[1] = { 0 };
    const int8_t wgt[2] = { 0, 0 };
    const int8_t want[2] = { 127, -128 };

    nna_cfg_t cfg = {
        0x10000000u, 0x10000100u, 0x10000200u, 0x10000300u,
        1u, 1u, 1u, 2u, NNA_KERNEL_1X1, 0u, 0u, 0u
    };

    memset(ram, 0, sizeof(ram));
    write_s8_buf(ram, cfg.src_addr, img, 1u);
    write_s8_buf(ram, cfg.wgt_addr, wgt, 2u);
    write_s32_le(ram, cfg.bias_addr, 0u, 140);
    write_s32_le(ram, cfg.bias_addr, 1u, -150);

    report_case("4. Saturation (acc=140 -> 127, acc=-150 -> -128)",
                nna_run(&cfg, ram) == 0 && check_out_s8(ram, cfg.dst_addr, want, 2u));
}

/* 5. Kích thước lẻ: ảnh 3x3, kernel 1x1, pool=1 -> đầu ra 1x1,
 * đúng bằng max của 4 phần tử góc trên trái, hàng và cột cuối bị bỏ */
static void test_group_5_odd_pool(void)
{
    uint8_t ram[NNA_TENSOR_BYTES];
    /* 4 phần tử góc trên trái là {10, 25, -5, 18} -> max = 25.
     * Hàng cuối và cột cuối đặt bằng 120 để nếu không bỏ sẽ ra 120 (sai). */
    const int8_t img[9] = {
         10,  25, 120,
         -5,  18, 120,
        120, 120, 120
    };
    const int8_t wgt[1] = { 1 };
    const int8_t want[1] = { 25 };
    uint32_t hout = 0u, wout = 0u;

    nna_cfg_t cfg = {
        0x10000000u, 0x10000100u, 0x10000200u, 0x10000300u,
        3u, 3u, 1u, 1u, NNA_KERNEL_1X1, 0u, 0u, 1u
    };

    memset(ram, 0, sizeof(ram));
    write_s8_buf(ram, cfg.src_addr, img, 9u);
    write_s8_buf(ram, cfg.wgt_addr, wgt, 1u);
    write_s32_le(ram, cfg.bias_addr, 0u, 0);

    nna_out_dims(&cfg, &hout, &wout);
    report_case("5. Odd size 3x3 with pool=1 drops last row/col -> 1x1 max=25",
                nna_run(&cfg, ram) == 0 && hout == 1u && wout == 1u &&
                check_out_s8(ram, cfg.dst_addr, want, 1u));
}

/* 6. Kernel 3x3 trên ảnh 4x4, 2 kênh vào (Cin=2), 2 kênh ra (Cout=2):
 * Đặt ảnh đầu vào HWC có giá trị phân biệt tại mọi (h, w, ci):
 *   in[h][w][ci] = (h + 1)*10 + (w + 1)*2 + ci
 * Bảng giá trị in[h][w][ci] (4x4x2 = 32 byte):
 *   h=0: (12,13), (14,15), (16,17), (18,19)
 *   h=1: (22,23), (24,25), (26,27), (28,29)
 *   h=2: (32,33), (34,35), (36,37), (38,39)
 *   h=3: (42,43), (44,45), (46,47), (48,49)
 *
 * - Ca 6a (kiểm thứ tự HWC và [Cout][Kh][Kw][Cin] bằng trọng số chỉ có đúng
 *   1 phần tử khác 0 trên toàn bộ 36 byte trọng số):
 *   Chỉ đặt wgt[co=1][kh=1][kw=2][ci=1] = 1 (tại chỉ số ((1*3 + 1)*3 + 2)*2 + 1 = 29),
 *   mọi trọng số khác bằng 0, bias = {0, 0}, shift = 0, relu = 0, pool = 0.
 *   Khi đó với mỗi (oh, ow) thuộc 2x2:
 *     out[oh][ow][0] = 0
 *     out[oh][ow][1] = in[oh + 1][ow + 2][1]:
 *       (oh=0, ow=0): in[1][2][1] = 27
 *       (oh=0, ow=1): in[1][3][1] = 29
 *       (oh=1, ow=0): in[2][2][1] = 37
 *       (oh=1, ow=1): in[2][3][1] = 39
 *   Dãy 8 byte đầu ra theo HWC: [0, 27, 0, 29, 0, 37, 0, 39].
 *
 * - Ca 6b (kết hợp cả 2 kênh ra và bias):
 *   Đặt thêm wgt[co=0][kh=2][kw=0][ci=0] = 2 (tại chỉ số ((0*3 + 2)*3 + 0)*2 + 0 = 12),
 *   giữ wgt[co=1][kh=1][kw=2][ci=1] = 1 (chỉ số 29), bias = {-10, 5}.
 *   Khi đó:
 *     out[oh][ow][0] = -10 + 2 * in[oh + 2][ow + 0][0]:
 *       (0,0): -10 + 2*32 = 54;  (0,1): -10 + 2*34 = 58
 *       (1,0): -10 + 2*42 = 74;  (1,1): -10 + 2*44 = 78
 *     out[oh][ow][1] = 5 + 1 * in[oh + 1][ow + 2][1]:
 *       (0,0): 5 + 27 = 32;      (0,1): 5 + 29 = 34
 *       (1,0): 5 + 37 = 42;      (1,1): 5 + 39 = 44
 *   Dãy 8 byte đầu ra theo HWC: [54, 32, 58, 34, 74, 42, 78, 44]. */
static void test_group_6_conv3x3_hwc_layout(void)
{
    uint8_t ram[NNA_TENSOR_BYTES];
    int8_t img[32];
    int8_t wgt[36];
    const int8_t want_6a[8] = { 0, 27, 0, 29, 0, 37, 0, 39 };
    const int8_t want_6b[8] = { 54, 32, 58, 34, 74, 42, 78, 44 };
    uint32_t h, w, ci;

    nna_cfg_t cfg = {
        0x10000000u, 0x10000100u, 0x10000200u, 0x10000300u,
        4u, 4u, 2u, 2u, NNA_KERNEL_3X3, 0u, 0u, 0u
    };

    for (h = 0u; h < 4u; ++h) {
        for (w = 0u; w < 4u; ++w) {
            for (ci = 0u; ci < 2u; ++ci) {
                img[(h * 4u + w) * 2u + ci] = (int8_t)((h + 1u) * 10u + (w + 1u) * 2u + ci);
            }
        }
    }

    memset(ram, 0, sizeof(ram));
    memset(wgt, 0, sizeof(wgt));
    /* Single non-zero weight at co=1, kh=1, kw=2, ci=1 -> offset 29 */
    wgt[((1u * 3u + 1u) * 3u + 2u) * 2u + 1u] = 1;

    write_s8_buf(ram, cfg.src_addr, img, 32u);
    write_s8_buf(ram, cfg.wgt_addr, wgt, 36u);
    write_s32_le(ram, cfg.bias_addr, 0u, 0);
    write_s32_le(ram, cfg.bias_addr, 1u, 0);

    report_case("6a. 3x3 on 4x4x2->2 single non-zero weight checks HWC & [Cout][Kh][Kw][Cin]",
                nna_run(&cfg, ram) == 0 && check_out_s8(ram, cfg.dst_addr, want_6a, 8u));

    /* Add non-zero weight for co=0 at kh=2, kw=0, ci=0 -> offset 12, with biases {-10, 5} */
    wgt[((0u * 3u + 2u) * 3u + 0u) * 2u + 0u] = 2;
    write_s8_buf(ram, cfg.wgt_addr, wgt, 36u);
    write_s32_le(ram, cfg.bias_addr, 0u, -10);
    write_s32_le(ram, cfg.bias_addr, 1u, 5);

    report_case("6b. 3x3 on 4x4x2->2 two channels with biases",
                nna_run(&cfg, ram) == 0 && check_out_s8(ram, cfg.dst_addr, want_6b, 8u));
}

/* 7. Kernel 1x3 trên ảnh 1x5:
 * Ảnh 1x5 = [10, 20, -10, 5, 8], trọng số 1x3 = [1, -2, 3], bias = 4, shift = 0.
 * Đầu ra 1x3:
 *   ow=0: 4 + 10*1 + 20*(-2) + (-10)*3 = -56
 *   ow=1: 4 + 20*1 + (-10)*(-2) + 5*3  =  59
 *   ow=2: 4 + (-10)*1 + 5*(-2) + 8*3   =   8 */
static void test_group_7_conv1x3(void)
{
    uint8_t ram[NNA_TENSOR_BYTES];
    const int8_t img[5] = { 10, 20, -10, 5, 8 };
    const int8_t wgt[3] = { 1, -2, 3 };
    const int8_t want[3] = { -56, 59, 8 };
    uint32_t hout = 0u, wout = 0u;

    nna_cfg_t cfg = {
        0x10000000u, 0x10000100u, 0x10000200u, 0x10000300u,
        1u, 5u, 1u, 1u, NNA_KERNEL_1X3, 0u, 0u, 0u
    };

    memset(ram, 0, sizeof(ram));
    write_s8_buf(ram, cfg.src_addr, img, 5u);
    write_s8_buf(ram, cfg.wgt_addr, wgt, 3u);
    write_s32_le(ram, cfg.bias_addr, 0u, 4);

    nna_out_dims(&cfg, &hout, &wout);
    report_case("7. Kernel 1x3 on 1x5 -> 1x3 [-56, 59, 8]",
                nna_run(&cfg, ram) == 0 && hout == 1u && wout == 3u &&
                check_out_s8(ram, cfg.dst_addr, want, 3u));
}

/* 8. Mỗi điều kiện illegal trong SPEC một ca:
 * nna_run trả 1 và toàn bộ 65.536 byte không đổi */
static void check_illegal_case(const char *name, const nna_cfg_t *cfg)
{
    uint8_t ram[NNA_TENSOR_BYTES];
    uint8_t ref[NNA_TENSOR_BYTES];
    uint32_t i;

    for (i = 0u; i < NNA_TENSOR_BYTES; ++i) {
        uint8_t v = (uint8_t)((i * 73u + 19u) & 0xFFu);
        ram[i] = v;
        ref[i] = v;
    }

    report_case(name,
                nna_cfg_illegal(cfg) == 1 &&
                nna_run(cfg, ram) == 1 &&
                memcmp(ram, ref, NNA_TENSOR_BYTES) == 0);
}

static void test_group_8_illegal_configs(void)
{
    const nna_cfg_t base = {
        0x10000000u, 0x10000100u, 0x10000200u, 0x10000300u,
        4u, 4u, 1u, 1u, NNA_KERNEL_3X3, 0u, 0u, 0u
    };
    nna_cfg_t c;

    c = base; c.height = 0u;
    check_illegal_case("8a. Illegal height = 0", &c);

    c = base; c.height = 33u;
    check_illegal_case("8b. Illegal height = 33", &c);

    c = base; c.width = 0u;
    check_illegal_case("8c. Illegal width = 0", &c);

    c = base; c.width = 33u;
    check_illegal_case("8d. Illegal width = 33", &c);

    c = base; c.kernel = NNA_KERNEL_3X3; c.height = 2u; c.width = 4u;
    check_illegal_case("8e. Illegal height < kernel (2 < 3)", &c);

    c = base; c.kernel = NNA_KERNEL_1X3; c.height = 1u; c.width = 2u;
    check_illegal_case("8f. Illegal width < kernel (2 < 3 for 1x3)", &c);

    c = base; c.cin = 0u;
    check_illegal_case("8g. Illegal cin = 0", &c);

    c = base; c.cin = 513u;
    check_illegal_case("8h. Illegal cin = 513", &c);

    c = base; c.cout = 0u;
    check_illegal_case("8i. Illegal cout = 0", &c);

    c = base; c.cout = 33u;
    check_illegal_case("8j. Illegal cout = 33", &c);

    c = base; c.kernel = 3u;
    check_illegal_case("8k. Illegal kernel = 3", &c);

    c = base; c.kernel = NNA_KERNEL_3X3; c.height = 3u; c.width = 4u; c.pool = 1u;
    check_illegal_case("8l. Illegal pool=1 with conv output < 2x2 (1x2)", &c);

    c = base; c.kernel = NNA_KERNEL_1X3; c.height = 1u; c.width = 5u; c.pool = 1u;
    check_illegal_case("8m. Illegal pool=1 with 1x3 conv output 1x3 (hc < 2)", &c);

    c = base; c.src_addr = 0x10000002u;
    check_illegal_case("8n. Illegal unaligned src_addr", &c);

    c = base; c.wgt_addr = 0x10000101u;
    check_illegal_case("8o. Illegal unaligned wgt_addr", &c);

    c = base; c.bias_addr = 0x10000203u;
    check_illegal_case("8p. Illegal unaligned bias_addr", &c);

    c = base; c.dst_addr = 0x10000302u;
    check_illegal_case("8q. Illegal unaligned dst_addr", &c);

    c = base; c.src_addr = 0x0FFFFFFCu;
    check_illegal_case("8r. Illegal src_addr below tensor RAM", &c);

    c = base; c.dst_addr = 0x10010000u;
    check_illegal_case("8s. Illegal dst_addr above tensor RAM", &c);
}

/* 9. Chỉ ghi đúng vùng đầu ra:
 * Điền toàn bộ 65.536 byte bằng 0xA5 (-91), chạy một ca có đầu ra 10 byte
 * (1x1, cin=1, cout=10, kernel=1x1, shift=31, relu=1 -> mỗi byte đầu ra = 0),
 * kiểm đúng 10 byte đầu ra bằng 0x00 và toàn bộ 65.526 byte còn lại vẫn là 0xA5. */
static void test_group_9_exact_output_write(void)
{
    uint8_t ram[NNA_TENSOR_BYTES];
    uint32_t dst_off = 0x1EC0u;
    uint32_t i;
    int ok = 1;

    nna_cfg_t cfg = {
        0x10000000u, 0x10000100u, 0x10000200u, NNA_TENSOR_BASE + 0x1EC0u,
        1u, 1u, 1u, 10u, NNA_KERNEL_1X1, 31u, 1u, 0u
    };

    memset(ram, 0xA5, sizeof(ram));
    if (nna_run(&cfg, ram) != 0) {
        ok = 0;
    }

    for (i = 0u; i < NNA_TENSOR_BYTES; ++i) {
        if (i >= dst_off && i < dst_off + 10u) {
            if (ram[i] != 0x00u) {
                ok = 0;
                break;
            }
        } else {
            if (ram[i] != 0xA5u) {
                ok = 0;
                break;
            }
        }
    }

    report_case("9. Write only 10 output bytes; all other 65,526 bytes stay 0xA5", ok);
}

/* 10. Cấu hình biên hợp lệ: cin=512 với ảnh 1x1 kernel 1x1 (lớp FC), cout=32 */
static void test_group_10_boundary_fc_512_to_32(void)
{
    uint8_t ram[NNA_TENSOR_BYTES];
    int8_t want[32];
    uint32_t ci, co;

    nna_cfg_t cfg = {
        0x10000000u, 0x10000400u, 0x10004800u, 0x10004900u,
        1u, 1u, 512u, 32u, NNA_KERNEL_1X1, 8u, 0u, 0u
    };

    memset(ram, 0, sizeof(ram));
    /* Đặt in[ci] = 2 với mọi ci = 0..511 */
    for (ci = 0u; ci < 512u; ++ci) {
        ram[(cfg.src_addr + ci - NNA_TENSOR_BASE) & (NNA_TENSOR_BYTES - 1u)] = (uint8_t)2;
    }
    /* Với mỗi kênh ra co = 0..31: đặt wgt[co][ci] = 1, bias[co] = ((int)co - 20) * 256.
     * Khi đó sum = 512 * 2 * 1 = 1024 = 4 * 256,
     * acc = (co - 16) * 256, dịch phải 8 bit có làm tròn ra đúng co - 16. */
    for (co = 0u; co < 32u; ++co) {
        for (ci = 0u; ci < 512u; ++ci) {
            uint32_t w_off = co * 512u + ci;
            ram[(cfg.wgt_addr + w_off - NNA_TENSOR_BASE) & (NNA_TENSOR_BYTES - 1u)] = (uint8_t)1;
        }
        write_s32_le(ram, cfg.bias_addr, co, ((int32_t)co - 20) * 256);
        want[co] = (int8_t)((int32_t)co - 16);
    }

    report_case("10. Max channels valid boundary (1x1, cin=512, cout=32 FC layer)",
                nna_run(&cfg, ram) == 0 && check_out_s8(ram, cfg.dst_addr, want, 32u));
}

int main(void)
{
    test_group_1_notebook_7_5();
    test_group_2_overflow_l08();
    test_group_3_rounding();
    test_group_4_saturation();
    test_group_5_odd_pool();
    test_group_6_conv3x3_hwc_layout();
    test_group_7_conv1x3();
    test_group_8_illegal_configs();
    test_group_9_exact_output_write();
    test_group_10_boundary_fc_512_to_32();

    if (g_fails == 0) {
        printf("ALL PASS\n");
        return 0;
    } else {
        printf("%d FAILED\n", g_fails);
        return 1;
    }
}
