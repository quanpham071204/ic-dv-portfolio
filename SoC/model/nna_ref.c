#include "nna_ref.h"

static void get_kernel_dims(uint32_t kernel, uint32_t *kh, uint32_t *kw)
{
    if (kernel == NNA_KERNEL_1X1) {
        *kh = 1u;
        *kw = 1u;
    } else if (kernel == NNA_KERNEL_3X3) {
        *kh = 3u;
        *kw = 3u;
    } else {
        *kh = 1u;
        *kw = 3u;
    }
}

static int addr_illegal(uint32_t addr)
{
    if ((addr & 3u) != 0u) {
        return 1;
    }
    if (addr < NNA_TENSOR_BASE || addr >= (NNA_TENSOR_BASE + NNA_TENSOR_BYTES)) {
        return 1;
    }
    return 0;
}

static uint8_t read_byte(const uint8_t *tensor_ram, uint32_t addr)
{
    return tensor_ram[(addr - NNA_TENSOR_BASE) & (NNA_TENSOR_BYTES - 1u)];
}

static void write_byte(uint8_t *tensor_ram, uint32_t addr, uint8_t val)
{
    tensor_ram[(addr - NNA_TENSOR_BASE) & (NNA_TENSOR_BYTES - 1u)] = val;
}

static int32_t read_bias_le(const uint8_t *tensor_ram, uint32_t bias_addr, uint32_t co)
{
    uint32_t a = bias_addr + (co << 2);
    uint32_t b0 = (uint32_t)read_byte(tensor_ram, a + 0u);
    uint32_t b1 = (uint32_t)read_byte(tensor_ram, a + 1u);
    uint32_t b2 = (uint32_t)read_byte(tensor_ram, a + 2u);
    uint32_t b3 = (uint32_t)read_byte(tensor_ram, a + 3u);
    uint32_t word = b0 | (b1 << 8) | (b2 << 16) | (b3 << 24);
    return (int32_t)word;
}

static int8_t compute_conv_point(
    const nna_cfg_t *cfg,
    const uint8_t *tensor_ram,
    uint32_t kh_dim,
    uint32_t kw_dim,
    uint32_t oh,
    uint32_t ow,
    uint32_t co,
    int32_t bias)
{
    int32_t sum = 0;
    uint32_t kh;
    for (kh = 0u; kh < kh_dim; ++kh) {
        uint32_t in_row = (oh + kh) * cfg->width;
        uint32_t w_row = (co * kh_dim + kh) * kw_dim;
        uint32_t kw;
        for (kw = 0u; kw < kw_dim; ++kw) {
            uint32_t in_base = (in_row + ow + kw) * cfg->cin;
            uint32_t w_base = (w_row + kw) * cfg->cin;
            uint32_t ci;
            for (ci = 0u; ci < cfg->cin; ++ci) {
                int32_t in_val = (int32_t)(int8_t)read_byte(tensor_ram, cfg->src_addr + in_base + ci);
                int32_t w_val = (int32_t)(int8_t)read_byte(tensor_ram, cfg->wgt_addr + w_base + ci);
                sum += in_val * w_val;
            }
        }
    }

    int32_t v;
    if (cfg->shift == 0u) {
        /* Exact 33-bit sum: bias + sum = 2 * half + ((bias ^ sum) & 1),
         * where half = (bias & sum) + ((bias ^ sum) >> 1) fits in int32_t. */
        int32_t half = (bias & sum) + ((bias ^ sum) >> 1);
        if (half > 63) {
            v = 127;
        } else if (half < -64) {
            v = -128;
        } else {
            v = (int32_t)((uint32_t)bias + (uint32_t)sum);
        }
    } else {
        /* 1 <= shift <= 31:
         * |sum| <= 75,497,472 and (1u << (shift - 1)) <= 2^30, so y = sum + round
         * never overflows int32_t. Then half = (bias & y) + ((bias ^ y) >> 1)
         * is the exact 33-bit value of (bias + y) >>> 1, and shifting right by
         * (shift - 1) yields (bias + sum + (1 << (shift - 1))) >>> shift. */
        int32_t y = sum + (int32_t)(1u << (cfg->shift - 1u));
        int32_t half = (bias & y) + ((bias ^ y) >> 1);
        v = half >> (cfg->shift - 1u);
        if (v > 127) {
            v = 127;
        } else if (v < -128) {
            v = -128;
        }
    }

    if (cfg->relu != 0u && v < 0) {
        v = 0;
    }
    return (int8_t)v;
}

int nna_cfg_illegal(const nna_cfg_t *cfg)
{
    uint32_t kh;
    uint32_t kw;
    uint32_t hc;
    uint32_t wc;

    if (cfg == (const nna_cfg_t *)0) {
        return 1;
    }
    if (cfg->kernel > 2u) {
        return 1;
    }
    get_kernel_dims(cfg->kernel, &kh, &kw);

    if (cfg->height == 0u || cfg->height > 32u || cfg->height < kh) {
        return 1;
    }
    if (cfg->width == 0u || cfg->width > 32u || cfg->width < kw) {
        return 1;
    }
    if (cfg->cin == 0u || cfg->cin > 512u) {
        return 1;
    }
    if (cfg->cout == 0u || cfg->cout > 32u) {
        return 1;
    }
    if (cfg->shift > 31u || cfg->relu > 1u || cfg->pool > 1u) {
        return 1;
    }

    hc = cfg->height - kh + 1u;
    wc = cfg->width - kw + 1u;
    if (cfg->pool != 0u && (hc < 2u || wc < 2u)) {
        return 1;
    }

    if (addr_illegal(cfg->src_addr) ||
        addr_illegal(cfg->wgt_addr) ||
        addr_illegal(cfg->bias_addr) ||
        addr_illegal(cfg->dst_addr)) {
        return 1;
    }

    return 0;
}

void nna_out_dims(const nna_cfg_t *cfg, uint32_t *hout, uint32_t *wout)
{
    uint32_t kh;
    uint32_t kw;
    uint32_t hc;
    uint32_t wc;

    get_kernel_dims(cfg->kernel, &kh, &kw);
    hc = cfg->height - kh + 1u;
    wc = cfg->width - kw + 1u;

    if (cfg->pool != 0u) {
        *hout = hc >> 1;
        *wout = wc >> 1;
    } else {
        *hout = hc;
        *wout = wc;
    }
}

int nna_run(const nna_cfg_t *cfg, uint8_t *tensor_ram)
{
    uint32_t kh_dim;
    uint32_t kw_dim;
    uint32_t hout;
    uint32_t wout;

    if (nna_cfg_illegal(cfg) || tensor_ram == (uint8_t *)0) {
        return 1;
    }

    get_kernel_dims(cfg->kernel, &kh_dim, &kw_dim);
    nna_out_dims(cfg, &hout, &wout);

    if (cfg->pool == 0u) {
        uint32_t oh;
        for (oh = 0u; oh < hout; ++oh) {
            uint32_t ow;
            for (ow = 0u; ow < wout; ++ow) {
                uint32_t co;
                for (co = 0u; co < cfg->cout; ++co) {
                    int32_t bias = read_bias_le(tensor_ram, cfg->bias_addr, co);
                    int8_t v = compute_conv_point(cfg, tensor_ram, kh_dim, kw_dim, oh, ow, co, bias);
                    uint32_t out_off = (oh * wout + ow) * cfg->cout + co;
                    write_byte(tensor_ram, cfg->dst_addr + out_off, (uint8_t)v);
                }
            }
        }
    } else {
        uint32_t ph;
        for (ph = 0u; ph < hout; ++ph) {
            uint32_t pw;
            for (pw = 0u; pw < wout; ++pw) {
                uint32_t co;
                for (co = 0u; co < cfg->cout; ++co) {
                    int32_t bias = read_bias_le(tensor_ram, cfg->bias_addr, co);
                    int8_t v00 = compute_conv_point(cfg, tensor_ram, kh_dim, kw_dim, (ph << 1) + 0u, (pw << 1) + 0u, co, bias);
                    int8_t v01 = compute_conv_point(cfg, tensor_ram, kh_dim, kw_dim, (ph << 1) + 0u, (pw << 1) + 1u, co, bias);
                    int8_t v10 = compute_conv_point(cfg, tensor_ram, kh_dim, kw_dim, (ph << 1) + 1u, (pw << 1) + 0u, co, bias);
                    int8_t v11 = compute_conv_point(cfg, tensor_ram, kh_dim, kw_dim, (ph << 1) + 1u, (pw << 1) + 1u, co, bias);
                    int8_t vmax = v00;
                    if (v01 > vmax) {
                        vmax = v01;
                    }
                    if (v10 > vmax) {
                        vmax = v10;
                    }
                    if (v11 > vmax) {
                        vmax = v11;
                    }
                    uint32_t out_off = (ph * wout + pw) * cfg->cout + co;
                    write_byte(tensor_ram, cfg->dst_addr + out_off, (uint8_t)vmax);
                }
            }
        }
    }

    return 0;
}
