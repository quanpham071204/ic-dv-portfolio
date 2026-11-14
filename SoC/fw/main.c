/* Firmware for pico-nn-soc: bus self-tests, then MNIST on the NNA and in
 * plain C (the same model/nna_ref.c that is the golden model).
 *
 * Output protocol on the UART (one line per item, read by sim/soc/tb_soc.cpp):
 *   BOOT ...          banner
 *   T <name> ...      self-test result
 *   @DIV <n>          the next characters are sent with CLKDIV = n
 *   @IMG <i>          ask the test bench to load image i into the tensor RAM
 *   R <i> n=<digit> nc=<cycles> [c=<digit> cc=<cycles> eq=<0|1>
 *                                f=<digit> fc=<cycles> feq=<0|1>]
 *     c.. = reference C (model/nna_ref.c), f.. = hand-optimised C
 *   P n1.. n3 (NNA CYCLES register per layer), f1.. f3 (the same layers
 *     timed by the CPU, register writes and polling included), c1.. c3
 *     (plain C per layer); printed once, for image 0
 *   F <filter> nc=<cycles> cc=<cycles> eq=<0|1> sum=<checksum>
 *   @END              finished
 */
#include <stdint.h>
#include "soc.h"
#include "nna_ref.h"
#include "mnist_layout.h"
#include "mnist_cfg.h"
#ifndef FW_L2
#include "filters.h"
#include "mnist_fast.h"
#endif

volatile uint32_t irq_count;
volatile uint32_t irq_pending;

/* GCC may turn loops into calls to these even with -ffreestanding. */
void *memcpy(void *dst, const void *src, unsigned int n)
{
    uint8_t *d = (uint8_t *)dst;
    const uint8_t *s = (const uint8_t *)src;
    while (n-- != 0u) {
        *d++ = *s++;
    }
    return dst;
}

void *memset(void *dst, int c, unsigned int n)
{
    uint8_t *d = (uint8_t *)dst;
    while (n-- != 0u) {
        *d++ = (uint8_t)c;
    }
    return dst;
}

/* ------------------------------------------------------------------ UART */
static void uart_wait_idle(void)
{
    while ((UART_STATUS & 1u) != 0u) {
    }
}

static void put_char(char c)
{
    uart_wait_idle();
    UART_TXDATA = (uint32_t)(uint8_t)c;
}

static void put_str(const char *s)
{
    while (*s != '\0') {
        put_char(*s++);
    }
}

#ifndef FW_L2
static void put_hex(uint32_t v)
{
    int i;
    for (i = 28; i >= 0; i -= 4) {
        put_char("0123456789abcdef"[(v >> i) & 15u]);
    }
}

#endif

static void put_dec(uint32_t v)
{
    char buf[10];
    int n = 0;
    do {
        buf[n++] = (char)('0' + (v % 10u));
        v /= 10u;
    } while (v != 0u);
    while (n > 0) {
        put_char(buf[--n]);
    }
}

#ifndef FW_L2
static void put_kv(const char *key, uint32_t v)
{
    put_str(key);
    put_hex(v);
}

static void set_clkdiv(uint32_t div)
{
    put_str("@DIV ");
    put_dec(div);
    put_char('\n');
    uart_wait_idle();
    UART_CLKDIV = div;
}

#endif

/* ------------------------------------------------------------------- NNA */
static void nna_program(const nna_cfg_t *c)
{
    NNA_SRC  = c->src_addr;
    NNA_WGT  = c->wgt_addr;
    NNA_BIAS = c->bias_addr;
    NNA_DST  = c->dst_addr;
    NNA_DIM  = (c->height << 8) | c->width;
    NNA_CHAN = (c->cout << 16) | c->cin;
    NNA_CFG  = (c->pool << 17) | (c->relu << 16) | (c->shift << 8) | c->kernel;
}

/* Run one layer on the accelerator, polling STATUS. Returns STATUS at done. */
static uint32_t nna_layer(const nna_cfg_t *c)
{
    uint32_t st;
    nna_program(c);
    NNA_CTRL = NNA_CTRL_START;
    do {
        st = NNA_STATUS;
    } while ((st & NNA_ST_DONE) == 0u);
    NNA_STATUS = NNA_ST_DONE | NNA_ST_ERROR;
    return st;
}

static const nna_cfg_t layer_nna[3] = {
    { MNIST_ADDR_IMG, MNIST_ADDR_W1, MNIST_ADDR_B1, MNIST_ADDR_FM1,
      28u, 28u, 1u, 8u, NNA_KERNEL_3X3, MNIST_SHIFT1, 1u, 1u },
    { MNIST_ADDR_FM1, MNIST_ADDR_W2, MNIST_ADDR_B2, MNIST_ADDR_FM2,
      13u, 13u, 8u, 16u, NNA_KERNEL_3X3, MNIST_SHIFT2, 1u, 1u },
    { MNIST_ADDR_FM2, MNIST_ADDR_W3, MNIST_ADDR_B3, MNIST_ADDR_OUT,
      1u, 1u, 400u, 10u, NNA_KERNEL_1X1, MNIST_SHIFT3, 0u, 0u }
};

#ifndef FW_L2
/* Same network, outputs in separate regions so both results stay visible. */
static const nna_cfg_t layer_c[3] = {
    { MNIST_ADDR_IMG, MNIST_ADDR_W1, MNIST_ADDR_B1, TENSOR_BASE + OFF_C_FM1,
      28u, 28u, 1u, 8u, NNA_KERNEL_3X3, MNIST_SHIFT1, 1u, 1u },
    { TENSOR_BASE + OFF_C_FM1, MNIST_ADDR_W2, MNIST_ADDR_B2, TENSOR_BASE + OFF_C_FM2,
      13u, 13u, 8u, 16u, NNA_KERNEL_3X3, MNIST_SHIFT2, 1u, 1u },
    { TENSOR_BASE + OFF_C_FM2, MNIST_ADDR_W3, MNIST_ADDR_B3, TENSOR_BASE + OFF_C_OUT,
      1u, 1u, 400u, 10u, NNA_KERNEL_1X1, MNIST_SHIFT3, 0u, 0u }
};

#endif

static uint32_t argmax10(uint32_t addr)
{
    const volatile int8_t *p = (const volatile int8_t *)addr;
    uint32_t best = 0u;
    int8_t best_val = p[0];
    uint32_t i;
    for (i = 1u; i < 10u; ++i) {
        int8_t v = p[i];
        if (v > best_val) {
            best_val = v;
            best = i;
        }
    }
    return best;
}

#ifndef FW_L2
/* ------------------------------------------------------------ self-tests */
static void test_uart(void)
{
    uint32_t st;

    put_kv("T uart clkdiv=", UART_CLKDIV);
    uart_wait_idle();                     /* the last digit is still on the line */
    st = UART_STATUS;
    put_kv(" busy=", st);
    put_char('\n');

    /* A write to TXDATA while a character is being sent must be ignored. */
    put_str("T txbusy ");
    uart_wait_idle();
    UART_TXDATA = 'A';
    st = UART_STATUS;
    UART_TXDATA = 'B';
    put_kv(" busy=", st);
    put_char('\n');

    set_clkdiv(7u);
    put_str("T div7 ok\n");
    set_clkdiv(1u);                       /* below 2 behaves as 2 */
    put_kv("T div2 ok clkdiv=", UART_CLKDIV);
    put_char('\n');
    /* Long bits: the next character is written a few cycles after tx_busy
     * falls, so tx_busy must stay 1 until the very end of the stop bit. */
    set_clkdiv(64u);
    put_str("T div64 ok\n");
    set_clkdiv(4u);
}

/* CPU RAM: the two halves of the 32 KB must be different storage. The test
 * writes only the upper word (0x7000: above the image, below the 2 KB stack
 * area, both guaranteed by ASSERTs in link.ld) and checks that the word
 * 0x4000 below it, which may be part of the firmware image, did not change.
 * An earlier version wrote both words at fixed addresses and destroyed
 * weights when the image grew past 0x3800 (notebook L30). */
static void test_cpu_ram(void)
{
    volatile uint32_t *lo = (volatile uint32_t *)0x3000u;
    volatile uint32_t *hi = (volatile uint32_t *)0x7000u;
    uint32_t before = *lo;
    uint32_t after;

    *hi = ~before;
    after = *lo;
    put_kv("T cram same=", (uint32_t)(after == before));
    put_kv(" hi_ok=", (uint32_t)(*hi == ~before));
    put_char('\n');
}

/* Two deliberate accesses to unmapped addresses: one inside the peripheral
 * region, one outside every region. Both must complete and read 0; the test
 * bench expects exactly these two bus_miss pulses. */
static void test_unmapped(void)
{
    put_kv("T miss apb=", REG32(0x40002000u));
    put_kv(" top=", REG32(0x40010004u));
    put_char('\n');
}

static void test_tensor_ram(void)
{
    volatile uint32_t *w = (volatile uint32_t *)(TENSOR_BASE + OFF_SCRATCH);
    volatile uint16_t *h = (volatile uint16_t *)(TENSOR_BASE + OFF_SCRATCH);
    volatile uint8_t  *b = (volatile uint8_t  *)(TENSOR_BASE + OFF_SCRATCH);

    w[0] = 0xa1b2c3d4u;
    w[1] = 0x01020304u;
    put_kv("T tram w=", w[0]);
    b[0] = 0x55u;                         /* byte lane 0 */
    b[3] = 0x66u;                         /* byte lane 3 */
    put_kv(" b=", w[0]);
    h[1] = 0x7788u;                       /* upper half word */
    put_kv(" h=", w[0]);
    put_kv(" rb=", b[2]);
    put_kv(" rh=", h[0]);
    put_kv(" w1=", w[1]);
    put_char('\n');
}

static void test_apb(void)
{
    NNA_SRC = 0x10001800u;
    NNA_DIM = 0x00001c1cu;
    put_kv("T apb src=", NNA_SRC);
    put_kv(" dim=", NNA_DIM);
    put_kv(" nna28=", REG32(NNA_BASE + 0x28u));    /* unmapped offset reads 0 */
    put_kv(" uart0c=", REG32(UART_BASE + 0x0Cu));
    /* A byte write is still a full 32-bit register write (PSTRB ignored);
     * PicoRV32 drives the byte on all four lanes. */
    *(volatile uint8_t *)(NNA_BASE + 0x08u) = 0x44u;
    put_kv(" byte=", NNA_SRC);
    put_char('\n');

    /* Illegal configuration (kernel = 3): done and error, no memory access. */
    NNA_CFG = 3u;
    NNA_CTRL = NNA_CTRL_START;
    put_kv("T err status=", NNA_STATUS);
    NNA_STATUS = NNA_ST_DONE | NNA_ST_ERROR;
    put_kv(" cleared=", NNA_STATUS);
    put_char('\n');
}

/* CPU access to the tensor RAM while the NNA is busy must wait. */
static void test_stall(void)
{
    volatile uint32_t *last = (volatile uint32_t *)(MNIST_ADDR_FM1 + MNIST_FM1_BYTES - 4u);
    volatile uint32_t *scratch = (volatile uint32_t *)(TENSOR_BASE + OFF_SCRATCH + 8u);
    uint32_t t0, t1, v, st;

    /* Read: the last word the NNA writes holds a marker that no result can
     * equal. A read that is not stalled would return the marker. */
    *last = 0xdeadbeefu;
    nna_program(&layer_nna[0]);
    t0 = rdcycle32();
    NNA_CTRL = NNA_CTRL_START;
    v = *last;
    t1 = rdcycle32();
    put_kv("T stall rd=", v);
    put_kv(" el=", t1 - t0);
    put_kv(" nna=", NNA_CYCLES);
    put_kv(" status=", NNA_STATUS);
    put_char('\n');
    NNA_STATUS = NNA_ST_DONE;

    /* Write: must be delayed, not lost. */
    *scratch = 0u;
    nna_program(&layer_nna[0]);
    t0 = rdcycle32();
    NNA_CTRL = NNA_CTRL_START;
    *scratch = 0xcafef00du;
    t1 = rdcycle32();
    put_kv("T stallw rb=", *scratch);
    put_kv(" el=", t1 - t0);
    put_kv(" nna=", NNA_CYCLES);
    put_char('\n');
    NNA_STATUS = NNA_ST_DONE;

    /* Soft reset while busy releases the RAM: the read returns quickly. */
    nna_program(&layer_nna[0]);
    NNA_CTRL = NNA_CTRL_START;
    t0 = rdcycle32();
    NNA_CTRL = NNA_CTRL_SRST;
    v = *scratch;
    t1 = rdcycle32();
    st = NNA_STATUS;
    put_kv("T srst rd=", v);
    put_kv(" el=", t1 - t0);
    put_kv(" status=", st);
    put_char('\n');
}

/* Interrupt-driven completion of one short layer (the fully connected one). */
static void test_irq(void)
{
    uint32_t guard = 0u;

    irq_count = 0u;
    irq_pending = 0u;
    (void)irq_setmask(~8u);               /* unmask irq[3] only */
    nna_program(&layer_nna[2]);
    NNA_CTRL = NNA_CTRL_IRQEN | NNA_CTRL_START;
    while (irq_count == 0u && guard < 200000u) {
        ++guard;
    }
    (void)irq_setmask(~0u);
    NNA_CTRL = 0u;                        /* irq_en off */
    put_kv("T irq count=", irq_count);
    put_kv(" pend=", irq_pending);
    put_kv(" status=", NNA_STATUS);
    put_char('\n');
    NNA_STATUS = NNA_ST_DONE | NNA_ST_ERROR;
}

/* ------------------------------------------- measurements (milestone M5) */
/* Per-layer cycle counts for the image now in the tensor RAM. */
static void profile_layers(uint32_t with_c)
{
    uint32_t n[3], f[3], c[3];
    uint32_t k, t0;

    for (k = 0u; k < 3u; ++k) {
        t0 = rdcycle32();
        (void)nna_layer(&layer_nna[k]);
        f[k] = rdcycle32() - t0;
        n[k] = NNA_CYCLES;
    }
    put_str("P");
    for (k = 0u; k < 3u; ++k) {
        put_str(" n");
        put_dec(k + 1u);
        put_char('=');
        put_dec(n[k]);
    }
    for (k = 0u; k < 3u; ++k) {
        put_str(" f");
        put_dec(k + 1u);
        put_char('=');
        put_dec(f[k]);
    }
    if (with_c != 0u) {
        uart_wait_idle();
        for (k = 0u; k < 3u; ++k) {
            t0 = rdcycle32();
            (void)nna_run(&layer_c[k], (uint8_t *)TENSOR_BASE);
            c[k] = rdcycle32() - t0;
        }
        for (k = 0u; k < 3u; ++k) {
            put_str(" c");
            put_dec(k + 1u);
            put_char('=');
            put_dec(c[k]);
        }
    }
    put_char('\n');
}

/* One image filter: the same layer on the NNA and in plain C. */
static void run_filter(const char *name, const nna_cfg_t *cfg_nna, const nna_cfg_t *cfg_c, uint32_t bytes)
{
    const volatile uint8_t *a = (const volatile uint8_t *)cfg_nna->dst_addr;
    const volatile uint8_t *b = (const volatile uint8_t *)cfg_c->dst_addr;
    uint32_t t0, nc, cc, st, k;
    uint32_t eq = 1u;
    uint32_t sum = 0u;
    int rc;

    uart_wait_idle();
    t0 = rdcycle32();
    st = nna_layer(cfg_nna);
    nc = rdcycle32() - t0;
    t0 = rdcycle32();
    rc = nna_run(cfg_c, (uint8_t *)TENSOR_BASE);
    cc = rdcycle32() - t0;
    for (k = 0u; k < bytes; ++k) {
        if (a[k] != b[k]) {
            eq = 0u;
        }
        sum = sum * 31u + a[k];
    }
    if (rc != 0 || (st & NNA_ST_ERROR) != 0u) {
        eq = 0u;
    }
    put_str("F ");
    put_str(name);
    put_str(" nc=");
    put_dec(nc);
    put_str(" cc=");
    put_dec(cc);
    put_str(" eq=");
    put_dec(eq);
    put_kv(" sum=", sum);
    put_char('\n');
}

static void filter_demo(void)
{
    static const nna_cfg_t sobel_nna = {
        MNIST_ADDR_IMG, TENSOR_BASE + FILT_OFF_SOBEL_W, TENSOR_BASE + FILT_OFF_SOBEL_B,
        TENSOR_BASE + FILT_OFF_SOBEL_NNA, 28u, 28u, 1u, 2u, NNA_KERNEL_3X3, FILT_SOBEL_SHIFT, 0u, 0u };
    static const nna_cfg_t sobel_c = {
        MNIST_ADDR_IMG, TENSOR_BASE + FILT_OFF_SOBEL_W, TENSOR_BASE + FILT_OFF_SOBEL_B,
        TENSOR_BASE + FILT_OFF_SOBEL_C, 28u, 28u, 1u, 2u, NNA_KERNEL_3X3, FILT_SOBEL_SHIFT, 0u, 0u };
    static const nna_cfg_t blur_nna = {
        MNIST_ADDR_IMG, TENSOR_BASE + FILT_OFF_BLUR_W, TENSOR_BASE + FILT_OFF_BLUR_B,
        TENSOR_BASE + FILT_OFF_BLUR_NNA, 28u, 28u, 1u, 1u, NNA_KERNEL_3X3, FILT_BLUR_SHIFT, 0u, 0u };
    static const nna_cfg_t blur_c = {
        MNIST_ADDR_IMG, TENSOR_BASE + FILT_OFF_BLUR_W, TENSOR_BASE + FILT_OFF_BLUR_B,
        TENSOR_BASE + FILT_OFF_BLUR_C, 28u, 28u, 1u, 1u, NNA_KERNEL_3X3, FILT_BLUR_SHIFT, 0u, 0u };
    volatile uint8_t *ram = (volatile uint8_t *)TENSOR_BASE;
    uint32_t k;

    for (k = 0u; k < 18u; ++k) {
        ram[FILT_OFF_SOBEL_W + k] = (uint8_t)filt_sobel_w[k];
    }
    for (k = 0u; k < 9u; ++k) {
        ram[FILT_OFF_BLUR_W + k] = (uint8_t)filt_blur_w[k];
    }
    REG32(TENSOR_BASE + FILT_OFF_SOBEL_B) = 0u;
    REG32(TENSOR_BASE + FILT_OFF_SOBEL_B + 4u) = 0u;
    REG32(TENSOR_BASE + FILT_OFF_BLUR_B) = 0u;

    run_filter("sobel", &sobel_nna, &sobel_c, FILT_SOBEL_BYTES);
    run_filter("blur", &blur_nna, &blur_c, FILT_BLUR_BYTES);
}

#endif

/* ------------------------------------------------------------------ main */
int main(void)
{
    uint32_t images = 0u;
#ifndef FW_L2
    uint32_t cimages = 0u;
#endif
    uint32_t i;

    put_str("BOOT pico-nn-soc\n");
#ifndef FW_L2
    test_uart();
    test_cpu_ram();
    test_unmapped();
    test_tensor_ram();
    test_apb();
#endif

    /* Weights and biases: firmware image -> tensor RAM, once (SPEC 4). */
    {
        const uint32_t *src = (const uint32_t *)(const void *)mnist_params;
        volatile uint32_t *dst = (volatile uint32_t *)MNIST_ADDR_W1;
        uint32_t words = (uint32_t)(mnist_params_end - mnist_params) >> 2;
        for (i = 0u; i < words; ++i) {
            dst[i] = src[i];
        }
        put_str("W copied bytes=");
        put_dec(words << 2);
        put_char('\n');
    }

    if (TBC_MAGIC == TBC_MAGIC_VALUE) {
        images = TBC_IMAGES;
#ifndef FW_L2
        cimages = TBC_CIMAGES;
#endif
    }

#ifndef FW_L2
    if (images != 0u) {
        put_str("@IMG 0\n");
        while (TBC_SEQ != 1u) {
        }
        test_stall();
        test_irq();
    }

#endif

    for (i = 0u; i < images; ++i) {
        uint32_t t0, t1, st, digit;

        put_str("@IMG ");
        put_dec(i);
        put_char('\n');
        while (TBC_SEQ != i + 1u) {
        }
        uart_wait_idle();

        /* Measured interval (SPEC 10): from the first register write of
         * layer 1 to the poll that sees done of layer 3. */
        t0 = rdcycle32();
        st  = nna_layer(&layer_nna[0]);
        st |= nna_layer(&layer_nna[1]);
        st |= nna_layer(&layer_nna[2]);
        t1 = rdcycle32();
        digit = argmax10(MNIST_ADDR_OUT);

        put_str("R ");
        put_dec(i);
        put_str(" n=");
        put_dec(digit);
        put_str(" nc=");
        put_dec(t1 - t0);
        if ((st & NNA_ST_ERROR) != 0u) {
            put_str(" ERROR");
        }

#ifndef FW_L2
        if (i < cimages) {
            uint8_t *ram = (uint8_t *)TENSOR_BASE;
            uint32_t eq = 1u;
            uint32_t k;
            int rc;

            uart_wait_idle();
            t0 = rdcycle32();
            rc  = nna_run(&layer_c[0], ram);
            rc |= nna_run(&layer_c[1], ram);
            rc |= nna_run(&layer_c[2], ram);
            t1 = rdcycle32();
            for (k = 0u; k < 10u; ++k) {
                if (ram[MNIST_OFF_OUT + k] != ram[OFF_C_OUT + k]) {
                    eq = 0u;
                }
            }
            if (rc != 0) {
                eq = 0u;
            }
            put_str(" c=");
            put_dec(argmax10(TENSOR_BASE + OFF_C_OUT));
            put_str(" cc=");
            put_dec(t1 - t0);
            put_str(" eq=");
            put_dec(eq);

            /* Second software baseline: hand-optimised C (fw/mnist_fast.c). */
            uart_wait_idle();
            t0 = rdcycle32();
            mnist_fast(ram, OFF_F_FM1, OFF_F_FM2, OFF_F_OUT);
            t1 = rdcycle32();
            eq = 1u;
            for (k = 0u; k < 10u; ++k) {
                if (ram[MNIST_OFF_OUT + k] != ram[OFF_F_OUT + k]) {
                    eq = 0u;
                }
            }
            put_str(" f=");
            put_dec(argmax10(TENSOR_BASE + OFF_F_OUT));
            put_str(" fc=");
            put_dec(t1 - t0);
            put_str(" feq=");
            put_dec(eq);
        }
#endif
        put_char('\n');

#ifndef FW_L2
        if (i == 0u) {
            profile_layers(cimages);
            filter_demo();
        }
#endif
    }

    put_str("@END\n");
    uart_wait_idle();
    for (;;) {
    }
}
