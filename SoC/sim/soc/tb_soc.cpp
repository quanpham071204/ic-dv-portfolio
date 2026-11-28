// Self-checking Verilator test bench for the whole SoC (soc_top).
//
// What it does:
//   - loads the firmware image into the CPU RAM and a control block into the
//     tensor RAM, then releases reset;
//   - receives the UART line with an independent 8N1 receiver (start bit,
//     8 data bits LSB first, stop bit, framing check);
//   - on "@IMG i" loads test image (first + i) straight into the tensor RAM
//     (the test-bench facility of SPEC section 4);
//   - on every "R ..." result line compares the tensor RAM regions with the
//     C golden model (model/nna_ref.c compiled for the host) and the printed
//     digit with the model's argmax;
//   - checks the self-test lines against expected values;
//   - checks bus rules in every cycle: no trap, no unmapped access, and no
//     CPU access to the tensor RAM completing while the NNA is busy.
//
// Exit code 0 only if every check passed and "@END" was received.
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "Vsoc_top.h"
#include "Vsoc_top_soc_top.h"
#include "verilated.h"
#include "ram_access.h"

extern "C" {
#include "nna_ref.h"
}
#include "mnist_layout.h"
#include "mnist_cfg.h"
#include "filters.h"

namespace {

const uint32_t OFF_C_FM1 = 0x3000, OFF_C_FM2 = 0x3800, OFF_C_OUT = 0x3A00;
const uint32_t OFF_F_FM1 = 0x6000, OFF_F_FM2 = 0x6800, OFF_F_OUT = 0x6A00;
const uint32_t OFF_SCRATCH = 0x8000;
const uint32_t TBC_MAGIC_VALUE = 0x4E4E4131;

struct Options {
    std::string fw = "build/fw/firmware.bin";
    std::string data = "data/mnist";
    uint32_t images = 2;
    uint32_t cimages = 1;
    uint32_t first = 0;
    uint64_t max_cycles = 0;   // 0 = derived from the image counts
    bool quiet = false;
    bool l2 = false;
};

std::vector<uint8_t> read_file(const std::string &path)
{
    std::vector<uint8_t> buf;
    FILE *fp = std::fopen(path.c_str(), "rb");
    if (fp == nullptr) {
        std::fprintf(stderr, "ERROR: cannot open %s\n", path.c_str());
        std::exit(2);
    }
    uint8_t tmp[65536];
    size_t n;
    while ((n = std::fread(tmp, 1, sizeof tmp, fp)) > 0) {
        buf.insert(buf.end(), tmp, tmp + n);
    }
    std::fclose(fp);
    return buf;
}

class Bench {
public:
    explicit Bench(const Options &o) : opt(o)
    {
        top = new Vsoc_top;
        r = top->soc_top;
        const std::string root = std::string(top->name()) + ".soc_top.";
        const bool macros = r->USE_SRAM_MACROS;
        cpu_ram.bind(root + (macros ? "g_cpu_sram" : "g_cpu_ram") + ".u_cpu_ram",
                     r->CPU_RAM_WORD_BITS, macros);
        tensor_ram.bind(root + (macros ? "g_tensor_sram" : "g_tensor_ram") + ".u_tensor_ram",
                        r->TENSOR_RAM_WORD_BITS, macros);
        if (opt.l2 && (r->CPU_RAM_WORD_BITS != 12 || r->TENSOR_RAM_WORD_BITS != 12 || !macros))
            die("--l2 requires 16 KB CPU RAM and 16 KB tensor RAM, both using SRAM macros");
        if (opt.l2 && opt.cimages != 0) die("--l2 requires --cimages 0");
        off_tbc = tensor_ram.bytes() - 0x100u;
        check_tensor_range(off_tbc, 16u);
        check_tensor_range(0, MNIST_PARAMS_BYTES);
        check_tensor_range(MNIST_OFF_IMG, MNIST_IMG_BYTES);
        check_tensor_range(MNIST_OFF_FM1, MNIST_FM1_BYTES);
        check_tensor_range(MNIST_OFF_FM2, MNIST_FM2_BYTES);
        check_tensor_range(MNIST_OFF_OUT, MNIST_OUT_BYTES);
        params = read_file(opt.data + "/mnist_params.bin");
        images = read_file(opt.data + "/test_images_1000.bin");
        labels = read_file(opt.data + "/test_labels_1000.bin");
        logits = read_file(opt.data + "/ref_logits_1000.bin");
        if (params.size() != MNIST_PARAMS_BYTES) die("mnist_params.bin has the wrong size");
        dataset = (uint32_t)(images.size() / MNIST_IMG_BYTES);
        if (opt.first + opt.images > dataset) die("not enough images in the data file");
        if (labels.size() < dataset || logits.size() < (size_t)dataset * 10u) die("label or logit file too short");
        if (opt.cimages > opt.images) opt.cimages = opt.images;
        std::memset(ref, 0, sizeof ref);
        std::memcpy(ref, params.data(), params.size());
    }

    ~Bench() { delete top; }

    int run()
    {
        std::vector<uint8_t> fw = read_file(opt.fw);
        const size_t ram_bytes = cpu_ram.bytes();
        if (fw.size() > ram_bytes) die("firmware larger than the CPU RAM");
        cpu_ram.clear();
        tensor_ram.clear();
        for (size_t i = 0; i < fw.size(); ++i) {
            cpu_ram.write(i >> 2, cpu_ram.read(i >> 2) | ((uint32_t)fw[i] << (8 * (i & 3))));
        }
        tram_w32(off_tbc + 0x0, TBC_MAGIC_VALUE);
        tram_w32(off_tbc + 0x4, opt.images);
        tram_w32(off_tbc + 0x8, opt.cimages);
        tram_w32(off_tbc + 0xC, 0);

        uint64_t limit = opt.max_cycles;
        if (limit == 0) {
            limit = 60000000ull + (uint64_t)opt.images * 3000000ull + (uint64_t)opt.cimages * 80000000ull;
        }

        top->clk = 0;
        top->resetn = 0;
        for (int i = 0; i < 8; ++i) tick();
        top->resetn = 1;

        while (!ended && cycle < limit && errors < 20) {
            tick();
            check_bus();
            uart_sample();
        }
        if (!ended) fail("no @END within %llu cycles (firmware hung or too slow)", (unsigned long long)cycle);
        // Let the line go idle and make sure nothing else is sent.
        for (int i = 0; i < 2000 && errors < 20; ++i) {
            tick();
            check_bus();
            uart_sample();
        }
        final_checks();
        return report();
    }

private:
    Options opt;
    Vsoc_top *top;
    Vsoc_top_soc_top *r;
    RamAccess cpu_ram, tensor_ram;
    std::vector<uint8_t> params, images, labels, logits;
    uint32_t dataset = 0;
    uint32_t off_tbc = 0;
    uint8_t ref[NNA_TENSOR_BYTES];
    uint64_t cycle = 0;
    int errors = 0;
    bool ended = false;

    // UART receiver
    uint32_t div = 4;
    bool rx_active = false;
    uint64_t rx_start = 0;
    uint32_t rx_bit = 0;
    uint32_t rx_shift = 0;
    std::string line;
    std::vector<std::string> selftest_lines;
    uint32_t chars = 0;

    // MNIST bookkeeping
    int loaded = -1;              // firmware index of the image now in the RAM
    uint32_t results = 0;
    uint32_t c_results = 0;
    uint32_t label_ok = 0;
    uint64_t sum_nc = 0, sum_cc = 0, sum_nc_of_c = 0, sum_fc = 0;
    uint32_t min_nc = 0xffffffffu, max_nc = 0;
    uint64_t stalled_cycles = 0;

    // bus monitors
    std::vector<uint32_t> misses;
    bool prev_nm_valid = false, prev_busy = false;
    uint32_t apb_psel = 0, apb_pen = 0, apb_addr = 0, apb_write = 0, apb_wdata = 0;
    uint64_t apb_transfers = 0;
    uint32_t busy_len = 0;
    std::vector<uint32_t> bursts;
    uint32_t profiles = 0, filters = 0;

    [[noreturn]] void die(const char *msg)
    {
        std::fprintf(stderr, "ERROR: %s\n", msg);
        std::exit(2);
    }

    void fail(const char *fmt, ...) __attribute__((format(printf, 2, 3)))
    {
        va_list ap;
        va_start(ap, fmt);
        std::printf("FAIL  [cycle %llu] ", (unsigned long long)cycle);
        std::vprintf(fmt, ap);
        std::printf("\n");
        va_end(ap);
        ++errors;
    }

    void tick()
    {
        top->clk = 1;
        top->eval();
        top->clk = 0;
        top->eval();
        ++cycle;
    }

    void check_tensor_range(uint32_t off, uint32_t bytes) const
    {
        if (off >= tensor_ram.bytes() || bytes > tensor_ram.bytes() - off) {
            std::fprintf(stderr, "ERROR: tensor RAM range offset=0x%08x bytes=%u outside %u bytes\n",
                         off, bytes, tensor_ram.bytes());
            std::exit(2);
        }
    }

    uint8_t tram_r8(uint32_t off) const
    {
        check_tensor_range(off, 1);
        return (uint8_t)(tensor_ram.read(off >> 2) >> (8 * (off & 3)));
    }

    uint32_t tram_r32(uint32_t off) const
    {
        check_tensor_range(off, 4);
        return tensor_ram.read(off >> 2);
    }

    void tram_w32(uint32_t off, uint32_t v)
    {
        check_tensor_range(off, 4);
        tensor_ram.write(off >> 2, v);
    }

    void tram_w8(uint32_t off, uint8_t v)
    {
        check_tensor_range(off, 1);
        const uint32_t word_off = off & ~3u;
        uint32_t w = tram_r32(word_off);
        const int sh = 8 * (off & 3);
        tram_w32(word_off, (w & ~(0xffu << sh)) | ((uint32_t)v << sh));
    }

    // ---------------------------------------------------------- bus rules
    void check_bus()
    {
        if (top->trap) fail("CPU trap");
        if (top->bus_miss) misses.push_back(r->cpu_addr);

        // Native bus: a response is only given to a master that is asking.
        if (r->cpu_ready && !r->cpu_valid) fail("cpu_ready is 1 while cpu_valid is 0");
        if (r->nm_ready && !(prev_nm_valid && prev_busy)) fail("NNA memory port got ready without a request in the cycle before");
        prev_nm_valid = r->nm_valid;
        prev_busy = r->nna_busy;

        // Length of every busy period, to cross-check the CYCLES register.
        if (r->nna_busy) {
            ++busy_len;
        } else if (busy_len != 0) {
            bursts.push_back(busy_len);
            busy_len = 0;
        }

        // APB protocol (AMBA APB4): SETUP (PSEL, !PENABLE) for exactly one
        // cycle, then ACCESS (PSEL, PENABLE) with address, direction and
        // write data unchanged. Both slaves have PREADY = 1.
        const uint32_t psel = r->psel, pen = r->penable;
        if (psel == 3u) fail("APB: both PSEL lines high");
        if (psel != 0 && pen) {
            if (!(apb_psel == psel && !apb_pen)) fail("APB: ACCESS phase without a SETUP phase in the cycle before");
            else if (apb_addr != r->paddr || apb_write != r->pwrite || (r->pwrite && apb_wdata != r->pwdata))
                fail("APB: address, direction or write data changed between SETUP and ACCESS");
            ++apb_transfers;
        }
        if (apb_psel != 0 && !apb_pen && !(psel == apb_psel && pen)) fail("APB: SETUP phase not followed by ACCESS");
        apb_psel = psel;
        apb_pen = pen;
        apb_addr = r->paddr;
        apb_write = r->pwrite;
        apb_wdata = r->pwdata;
        const bool tensor = r->cpu_addr >= NNA_TENSOR_BASE &&
                            r->cpu_addr - NNA_TENSOR_BASE < tensor_ram.bytes();
        if (r->nna_busy && r->cpu_valid && tensor) {
            ++stalled_cycles;
            if (r->cpu_ready) {
                fail("CPU access to tensor RAM 0x%08x completed while the NNA is busy",
                     (unsigned)r->cpu_addr);
            }
        }
    }

    // -------------------------------------------------------------- UART
    void uart_sample()
    {
        const int tx = top->uart_tx;
        if (!rx_active) {
            if (tx == 0) {
                rx_active = true;
                rx_start = cycle;
                rx_bit = 0;
                rx_shift = 0;
            }
            return;
        }
        // Bit k occupies cycles [start + k*div, start + (k+1)*div).
        if (cycle != rx_start + (uint64_t)rx_bit * div + div / 2) return;
        if (rx_bit == 0) {
            if (tx != 0) fail("UART: start bit not low at its middle");
        } else if (rx_bit <= 8) {
            rx_shift |= (uint32_t)tx << (rx_bit - 1);
        } else {
            if (tx != 1) fail("UART: framing error (stop bit low), data 0x%02x", rx_shift);
            rx_active = false;
            got_char((char)rx_shift);
            return;
        }
        ++rx_bit;
    }

    void got_char(char c)
    {
        ++chars;
        if (c == '\n') {
            if (!opt.quiet || (line.compare(0, 2, "R ") != 0 && line.compare(0, 5, "@IMG ") != 0)) std::printf("uart| %s\n", line.c_str());
            handle_line(line);
            line.clear();
        } else if ((unsigned char)c < 0x20 || (unsigned char)c > 0x7e) {
            fail("UART: unexpected byte 0x%02x", (unsigned char)c);
        } else {
            line.push_back(c);
            if (line.size() > 200) {
                fail("UART: line longer than 200 characters");
                line.clear();
            }
        }
    }

    void handle_line(const std::string &s)
    {
        if (ended) {
            fail("output after @END: '%s'", s.c_str());
        } else if (s.compare(0, 5, "@DIV ") == 0) {
            const uint32_t d = (uint32_t)std::strtoul(s.c_str() + 5, nullptr, 10);
            div = d < 2 ? 2 : d;          // SPEC: values below 2 behave as 2
        } else if (s.compare(0, 5, "@IMG ") == 0) {
            load_image((uint32_t)std::strtoul(s.c_str() + 5, nullptr, 10));
        } else if (s.compare(0, 2, "R ") == 0) {
            check_result(s);
        } else if (s.compare(0, 2, "P ") == 0) {
            check_profile(s);
        } else if (s.compare(0, 2, "F ") == 0) {
            check_filter(s);
        } else if (s == "@END") {
            ended = true;
        } else {
            selftest_lines.push_back(s);
        }
    }

    // ------------------------------------------------------------- MNIST
    static uint32_t argmax10(const uint8_t *p)
    {
        uint32_t best = 0;
        for (uint32_t i = 1; i < 10; ++i) {
            if ((int8_t)p[i] > (int8_t)p[best]) best = i;
        }
        return best;
    }

    void ref_run(uint32_t fm1, uint32_t fm2, uint32_t out)
    {
        nna_cfg_t c1 = {MNIST_ADDR_IMG, MNIST_ADDR_W1, MNIST_ADDR_B1, NNA_TENSOR_BASE + fm1,
                        28, 28, 1, 8, NNA_KERNEL_3X3, MNIST_SHIFT1, 1, 1};
        nna_cfg_t c2 = {NNA_TENSOR_BASE + fm1, MNIST_ADDR_W2, MNIST_ADDR_B2, NNA_TENSOR_BASE + fm2,
                        13, 13, 8, 16, NNA_KERNEL_3X3, MNIST_SHIFT2, 1, 1};
        nna_cfg_t c3 = {NNA_TENSOR_BASE + fm2, MNIST_ADDR_W3, MNIST_ADDR_B3, NNA_TENSOR_BASE + out,
                        1, 1, 400, 10, NNA_KERNEL_1X1, MNIST_SHIFT3, 0, 0};
        if (nna_run(&c1, ref) || nna_run(&c2, ref) || nna_run(&c3, ref)) die("golden model rejected the MNIST layers");
    }

    void load_image(uint32_t idx)
    {
        if (idx >= opt.images) {
            fail("firmware asked for image %u, only %u configured", idx, opt.images);
            return;
        }
        const uint8_t *img = images.data() + (size_t)(opt.first + idx) * MNIST_IMG_BYTES;
        for (uint32_t i = 0; i < MNIST_IMG_BYTES; ++i) tram_w8(MNIST_OFF_IMG + i, img[i]);
        std::memcpy(ref + MNIST_OFF_IMG, img, MNIST_IMG_BYTES);
        ref_run(MNIST_OFF_FM1, MNIST_OFF_FM2, MNIST_OFF_OUT);
        if (!opt.l2) {
            ref_run(OFF_C_FM1, OFF_C_FM2, OFF_C_OUT);
            ref_run(OFF_F_FM1, OFF_F_FM2, OFF_F_OUT);
        }
        loaded = (int)idx;
        tram_w32(off_tbc + 0xC, idx + 1);
    }

    uint32_t compare_region(const char *name, uint32_t off, uint32_t bytes)
    {
        check_tensor_range(off, bytes);
        uint32_t bad = 0;
        for (uint32_t i = 0; i < bytes; ++i) {
            if (tram_r8(off + i) != ref[off + i]) {
                if (bad == 0) {
                    fail("image %d region %s: byte %u is 0x%02x, golden model 0x%02x",
                         loaded, name, i, tram_r8(off + i), ref[off + i]);
                }
                ++bad;
            }
        }
        if (bad > 1) std::printf("      (%u bytes differ in %s)\n", bad, name);
        return bad;
    }

    void check_result(const std::string &s)
    {
        unsigned idx = 0, n = 0, nc = 0, c = 0, cc = 0, eq = 0, f = 0, fc = 0, feq = 0;
        const int got = std::sscanf(s.c_str(), "R %u n=%u nc=%u c=%u cc=%u eq=%u f=%u fc=%u feq=%u",
                                    &idx, &n, &nc, &c, &cc, &eq, &f, &fc, &feq);
        if (got != 3 && got != 9) {
            fail("malformed result line '%s'", s.c_str());
            return;
        }
        if (s.find("ERROR") != std::string::npos) fail("firmware saw STATUS.error on image %u", idx);
        if ((int)idx != loaded || idx != results) {
            fail("result for image %u, expected image %u (loaded %d)", idx, results, loaded);
            return;
        }
        const uint32_t ds = opt.first + idx;
        const bool want_c = idx < opt.cimages;
        if (want_c != (got == 9)) fail("image %u: plain-C fields %s", idx, want_c ? "missing" : "not expected");

        compare_region("weights+biases", 0, MNIST_PARAMS_BYTES);
        compare_region("image", MNIST_OFF_IMG, MNIST_IMG_BYTES);
        compare_region("NNA FM1", MNIST_OFF_FM1, MNIST_FM1_BYTES);
        compare_region("NNA FM2", MNIST_OFF_FM2, MNIST_FM2_BYTES);
        compare_region("NNA logits", MNIST_OFF_OUT, MNIST_OUT_BYTES);
        if (std::memcmp(ref + MNIST_OFF_OUT, logits.data() + (size_t)ds * 10u, 10) != 0) {
            fail("image %u: golden model differs from ref_logits_1000.bin (data files inconsistent)", ds);
        }
        const uint32_t want = argmax10(ref + MNIST_OFF_OUT);
        if (n != want) fail("image %u: firmware printed NNA digit %u, golden model %u", idx, n, want);
        if (want == labels[ds]) ++label_ok;
        if (nc < 1000u) fail("image %u: implausible NNA cycle count %u", idx, nc);
        sum_nc += nc;
        if (nc < min_nc) min_nc = nc;
        if (nc > max_nc) max_nc = nc;

        if (got == 9) {
            compare_region("fast C FM1", OFF_F_FM1, MNIST_FM1_BYTES);
            compare_region("fast C FM2", OFF_F_FM2, MNIST_FM2_BYTES);
            compare_region("fast C logits", OFF_F_OUT, MNIST_OUT_BYTES);
            if (f != want) fail("image %u: firmware printed fast-C digit %u, golden model %u", idx, f, want);
            if (feq != 1) fail("image %u: firmware reports NNA and fast-C logits differ", idx);
            if (fc >= cc) std::printf("note  image %u: hand-optimised C (%u cycles) not faster than reference C (%u)\n", idx, fc, cc);
            sum_fc += fc;
            compare_region("C FM1", OFF_C_FM1, MNIST_FM1_BYTES);
            compare_region("C FM2", OFF_C_FM2, MNIST_FM2_BYTES);
            compare_region("C logits", OFF_C_OUT, MNIST_OUT_BYTES);
            if (c != want) fail("image %u: firmware printed C digit %u, golden model %u", idx, c, want);
            if (eq != 1) fail("image %u: firmware reports NNA and C logits differ", idx);
            if (cc <= nc) std::printf("note  image %u: plain C (%u cycles) not slower than NNA (%u)\n", idx, cc, nc);
            sum_cc += cc;
            sum_nc_of_c += nc;
            ++c_results;
        }
        ++results;
    }

    // ------------------------------------------------- measurements (M5)
    void check_profile(const std::string &s)
    {
        unsigned n[3], f[3], c[3] = {0, 0, 0};
        const int got = std::sscanf(s.c_str(), "P n1=%u n2=%u n3=%u f1=%u f2=%u f3=%u c1=%u c2=%u c3=%u",
                                    &n[0], &n[1], &n[2], &f[0], &f[1], &f[2], &c[0], &c[1], &c[2]);
        if (got != 6 && got != 9) {
            fail("malformed profile line '%s'", s.c_str());
            return;
        }
        ++profiles;
        // The three most recent busy periods are the three profiled layers.
        const size_t nb = bursts.size();
        for (int k = 0; k < 3; ++k) {
            if (nb < 3 || bursts[nb - 3 + k] != n[k]) {
                fail("layer %d: CYCLES register says %u, test bench counted %u busy cycles",
                     k + 1, n[k], nb < 3 ? 0u : bursts[nb - 3 + k]);
            }
            if (f[k] <= n[k]) fail("layer %d: CPU-side time %u not above the busy time %u", k + 1, f[k], n[k]);
        }
        std::printf("PROFILE nna busy cycles: %u + %u + %u = %u; CPU-side: %u + %u + %u = %u\n",
                    n[0], n[1], n[2], n[0] + n[1] + n[2], f[0], f[1], f[2], f[0] + f[1] + f[2]);
        if (got == 9) {
            std::printf("PROFILE plain C cycles: %u + %u + %u = %u; per-layer speed-up: %.2f %.2f %.2f\n",
                        c[0], c[1], c[2], c[0] + c[1] + c[2],
                        (double)c[0] / f[0], (double)c[1] / f[1], (double)c[2] / f[2]);
        }
    }

    void check_filter(const std::string &s)
    {
        char name[16] = {0};
        unsigned nc = 0, cc = 0, eq = 0, sum = 0;
        if (std::sscanf(s.c_str(), "F %15s nc=%u cc=%u eq=%u sum=%x", name, &nc, &cc, &eq, &sum) != 5) {
            fail("malformed filter line '%s'", s.c_str());
            return;
        }
        const bool sobel = std::strcmp(name, "sobel") == 0;
        if (!sobel && std::strcmp(name, "blur") != 0) {
            fail("unknown filter '%s'", name);
            return;
        }
        const uint32_t w = sobel ? FILT_OFF_SOBEL_W : FILT_OFF_BLUR_W;
        const uint32_t b = sobel ? FILT_OFF_SOBEL_B : FILT_OFF_BLUR_B;
        const uint32_t on = sobel ? FILT_OFF_SOBEL_NNA : FILT_OFF_BLUR_NNA;
        const uint32_t oc = sobel ? FILT_OFF_SOBEL_C : FILT_OFF_BLUR_C;
        const uint32_t bytes = sobel ? FILT_SOBEL_BYTES : FILT_BLUR_BYTES;
        const uint32_t nw = sobel ? 18 : 9;
        for (uint32_t i = 0; i < nw; ++i) ref[w + i] = (uint8_t)(sobel ? filt_sobel_w[i] : filt_blur_w[i]);
        std::memset(ref + b, 0, 8);
        for (uint32_t dst : {on, oc}) {
            nna_cfg_t c = {MNIST_ADDR_IMG, NNA_TENSOR_BASE + w, NNA_TENSOR_BASE + b, NNA_TENSOR_BASE + dst,
                           28, 28, 1, sobel ? 2u : 1u, NNA_KERNEL_3X3, sobel ? FILT_SOBEL_SHIFT : FILT_BLUR_SHIFT, 0, 0};
            if (nna_run(&c, ref)) die("golden model rejected a filter layer");
        }
        compare_region("filter weights", w, nw);
        compare_region(sobel ? "sobel NNA" : "blur NNA", on, bytes);
        compare_region(sobel ? "sobel C" : "blur C", oc, bytes);
        uint32_t want = 0, nonzero = 0, neg = 0;
        for (uint32_t i = 0; i < bytes; ++i) {
            want = want * 31u + ref[on + i];
            if (ref[on + i] != 0) ++nonzero;
            if ((int8_t)ref[on + i] < 0) ++neg;
        }
        if (sum != want) fail("filter %s: firmware checksum %08x, golden model %08x", name, sum, want);
        if (eq != 1) fail("filter %s: firmware reports NNA and C outputs differ", name);
        // A filter test on an all-zero output would prove nothing (L15).
        if (nonzero < bytes / 10) fail("filter %s: only %u of %u output bytes are non-zero", name, nonzero, bytes);
        if (sobel && neg == 0) fail("sobel: no negative output value, the signed path is not exercised");
        std::printf("FILTER %s: %u bytes bit-exact (%u non-zero, %u negative); NNA %u cycles, plain C %u cycles, speed-up %.2f\n",
                    name, bytes, nonzero, neg, nc, cc, (double)cc / nc);
        ++filters;
    }

    // ---------------------------------------------------------- self-tests
    bool field(const std::string &s, const char *key, uint32_t *v)
    {
        const size_t p = s.find(key);
        if (p == std::string::npos) return false;
        *v = (uint32_t)std::strtoul(s.c_str() + p + std::strlen(key), nullptr, 16);
        return true;
    }

    const std::string *find_line(const char *prefix)
    {
        for (const std::string &s : selftest_lines) {
            if (s.compare(0, std::strlen(prefix), prefix) == 0) return &s;
        }
        fail("self-test line '%s...' missing", prefix);
        return nullptr;
    }

    void expect_exact(const char *text)
    {
        for (const std::string &s : selftest_lines) {
            if (s == text) return;
        }
        fail("expected UART line '%s' not received", text);
    }

    void final_checks()
    {
        expect_exact("BOOT pico-nn-soc");
        if (opt.l2) {
            expect_exact("W copied bytes=5384");
            if (!misses.empty()) fail("Level 2: %zu unexpected unmapped accesses, first 0x%08x",
                                      misses.size(), misses[0]);
            if (selftest_lines.size() != 2) fail("Level 2: expected only boot and weight-copy lines");
            if (profiles != 0 || filters != 0) fail("Level 2: unexpected profile or filter output");
            check_completion();
            return;
        }
        expect_exact("T uart clkdiv=00000004 busy=00000000");
        expect_exact("T txbusy A busy=00000001");
        expect_exact("T div7 ok");
        expect_exact("T div2 ok clkdiv=00000001");
        expect_exact("T div64 ok");
        expect_exact("T cram same=00000001 hi_ok=00000001");
        expect_exact("T miss apb=00000000 top=00000000");
        if (misses.size() != 2 || misses[0] != 0x40002000u || misses[1] != 0x40010004u) {
            fail("%zu unmapped accesses seen%s%08x; expected exactly 0x40002000 then 0x40010004",
                 misses.size(), misses.empty() ? " " : ", first 0x", misses.empty() ? 0u : misses[0]);
        }
        if (apb_transfers < 100) fail("APB monitor saw only %llu transfers", (unsigned long long)apb_transfers);
        // w=a1b2c3d4; byte 0 <- 55, byte 3 <- 66: 66b2c355; upper half <- 7788: 7788c355
        expect_exact("T tram w=a1b2c3d4 b=66b2c355 h=7788c355 rb=00000088 rh=0000c355 w1=01020304");
        expect_exact("T apb src=10001800 dim=00001c1c nna28=00000000 uart0c=00000000 byte=44444444");
        expect_exact("T err status=00000006 cleared=00000000");
        expect_exact("W copied bytes=5384");

        size_t expected_lines = 12;
        if (opt.images != 0) {
            expected_lines += 4;
            uint32_t rd = 0, el = 0, nna = 0, st = 0, rb = 0;
            // The reference for the stall test is the first image (index
            // opt.first); `ref` may hold a later image by now, so recompute.
            uint8_t save[NNA_TENSOR_BYTES];
            std::memcpy(save, ref, sizeof ref);
            std::memcpy(ref + MNIST_OFF_IMG, images.data() + (size_t)opt.first * MNIST_IMG_BYTES, MNIST_IMG_BYTES);
            ref_run(MNIST_OFF_FM1, MNIST_OFF_FM2, MNIST_OFF_OUT);
            const uint32_t o = MNIST_OFF_FM1 + MNIST_FM1_BYTES - 4;
            const uint32_t want_rd = ref[o] | (ref[o + 1] << 8) | (ref[o + 2] << 16) | ((uint32_t)ref[o + 3] << 24);
            std::memcpy(ref, save, sizeof ref);

            if (const std::string *s = find_line("T stall ")) {
                if (!field(*s, "rd=", &rd) || !field(*s, "el=", &el) || !field(*s, "nna=", &nna) || !field(*s, "status=", &st)) {
                    fail("malformed '%s'", s->c_str());
                } else {
                    if (rd != want_rd) fail("stalled read returned 0x%08x, golden model 0x%08x", rd, want_rd);
                    if (nna < 10000u) fail("stall test: NNA CYCLES 0x%x too small", nna);
                    if (el < nna) fail("stalled read took 0x%x cycles, less than the NNA run 0x%x", el, nna);
                    if (st != 2u) fail("stall test: STATUS 0x%x after the read, expected done only", st);
                }
            }
            if (const std::string *s = find_line("T stallw ")) {
                if (!field(*s, "rb=", &rb) || !field(*s, "el=", &el) || !field(*s, "nna=", &nna)) {
                    fail("malformed '%s'", s->c_str());
                } else {
                    if (rb != 0xcafef00du) fail("stalled write lost: read back 0x%08x", rb);
                    if (el < nna) fail("stalled write took 0x%x cycles, less than the NNA run 0x%x", el, nna);
                }
            }
            if (const std::string *s = find_line("T srst ")) {
                if (!field(*s, "rd=", &rd) || !field(*s, "el=", &el) || !field(*s, "status=", &st)) {
                    fail("malformed '%s'", s->c_str());
                } else {
                    if (rd != 0xcafef00du) fail("read after soft reset returned 0x%08x", rd);
                    if (el > 200u) fail("read after soft reset took 0x%x cycles (RAM not released)", el);
                    if (st != 0u) fail("STATUS 0x%x after soft reset, expected 0", st);
                }
            }
            expect_exact("T irq count=00000001 pend=00000008 status=00000000");
            if (stalled_cycles < 20000u) fail("only %llu stalled CPU cycles seen; the stall tests did not stall", (unsigned long long)stalled_cycles);
            if (tram_r32(OFF_SCRATCH + 8) != 0xcafef00du) fail("scratch word in tensor RAM is 0x%08x", tram_r32(OFF_SCRATCH + 8));
        }
        if (selftest_lines.size() != expected_lines) {
            fail("%zu self-test lines received, expected %zu", selftest_lines.size(), expected_lines);
        }
        if (opt.images != 0 && (profiles != 1 || filters != 2)) {
            fail("%u profile lines and %u filter lines, expected 1 and 2", profiles, filters);
        }
        check_completion();
    }

    void check_completion()
    {
        if (results != opt.images) fail("%u result lines, expected %u", results, opt.images);
        if (c_results != opt.cimages) fail("%u plain-C results, expected %u", c_results, opt.cimages);
        if (!line.empty()) fail("unterminated UART output '%s'", line.c_str());
        if (top->uart_tx != 1) fail("UART line not idle-high at the end");
    }

    int report()
    {
        std::printf("SUMMARY images=%u..%u nna_bit_exact=%u c_images=%u label_correct=%u uart_chars=%u cycles=%llu\n",
                    opt.first, opt.first + opt.images - (opt.images ? 1 : 0), errors ? 0 : results, c_results,
                    label_ok, chars, (unsigned long long)cycle);
        if (results != 0) {
            std::printf("CYCLES nna: avg=%llu min=%u max=%u over %u images\n",
                        (unsigned long long)(sum_nc / results), min_nc, max_nc, results);
        }
        if (c_results != 0) {
            const uint64_t a = sum_cc / c_results, b = sum_nc_of_c / c_results;
            std::printf("CYCLES hand-optimised C: avg=%llu over %u images; speed-up of the NNA against it=%llu.%02llu\n",
                        (unsigned long long)(sum_fc / c_results), c_results,
                        (unsigned long long)(sum_fc / sum_nc_of_c),
                        (unsigned long long)((sum_fc * 100 / sum_nc_of_c) % 100));
            std::printf("CYCLES plain C: avg=%llu over %u images; NNA on the same images avg=%llu; speed-up=%llu.%02llu\n",
                        (unsigned long long)a, c_results, (unsigned long long)b,
                        (unsigned long long)(sum_cc / sum_nc_of_c),
                        (unsigned long long)((sum_cc * 100 / sum_nc_of_c) % 100));
        }
        std::printf("RESULT: %s  errors=%d\n", errors == 0 ? "PASS" : "FAIL", errors);
        return errors == 0 ? 0 : 1;
    }
};

}  // namespace

int main(int argc, char **argv)
{
    Verilated::commandArgs(argc, argv);
    Options opt;
    for (int i = 1; i < argc; ++i) {
        const std::string a = argv[i];
        auto next = [&](const char *name) -> const char * {
            if (i + 1 >= argc) {
                std::fprintf(stderr, "ERROR: %s needs a value\n", name);
                std::exit(2);
            }
            return argv[++i];
        };
        if (a == "--fw") opt.fw = next("--fw");
        else if (a == "--data") opt.data = next("--data");
        else if (a == "--images") opt.images = (uint32_t)std::strtoul(next("--images"), nullptr, 10);
        else if (a == "--cimages") opt.cimages = (uint32_t)std::strtoul(next("--cimages"), nullptr, 10);
        else if (a == "--first") opt.first = (uint32_t)std::strtoul(next("--first"), nullptr, 10);
        else if (a == "--max-cycles") opt.max_cycles = std::strtoull(next("--max-cycles"), nullptr, 10);
        else if (a == "--quiet") opt.quiet = true;
        else if (a == "--l2") opt.l2 = true;
        else {
            std::fprintf(stderr, "ERROR: unknown option %s\n", a.c_str());
            return 2;
        }
    }
    Bench bench(opt);
    return bench.run();
}
