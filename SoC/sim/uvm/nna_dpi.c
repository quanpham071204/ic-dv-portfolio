#include <stdint.h>
#include "nna_ref.h"

/* Fixed-size unpacked SV arrays use contiguous element storage, not
 * svOpenArrayHandle. Keep this ABI in sync with the SV imports. */
typedef char nna_unsigned_int_must_be_32_bits[
    sizeof(unsigned int) == sizeof(uint32_t) ? 1 : -1
];

static nna_cfg_t decode_cfg(const unsigned int *w)
{
    nna_cfg_t c;
    c.src_addr  = w[0];
    c.wgt_addr  = w[1];
    c.bias_addr = w[2];
    c.dst_addr  = w[3];
    c.height   = w[4];
    c.width    = w[5];
    c.cin      = w[6];
    c.cout     = w[7];
    c.kernel   = w[8];
    c.shift    = w[9];
    c.relu     = w[10];
    c.pool     = w[11];
    return c;
}

int nna_dpi_run(const unsigned int *cfg12, unsigned char *mem)
{
    nna_cfg_t c = decode_cfg(cfg12);
    int illegal = nna_cfg_illegal(&c);

    if (illegal)
        return illegal;

    return nna_run(&c, mem);
}

void nna_dpi_out_dims(const unsigned int *cfg12, int *hout, int *wout)
{
    nna_cfg_t c = decode_cfg(cfg12);
    uint32_t h = 0;
    uint32_t w = 0;

    if (!nna_cfg_illegal(&c))
        nna_out_dims(&c, &h, &w);

    *hout = (int)h;
    *wout = (int)w;
}
