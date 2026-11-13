#include <verilated.h>
#include "Vnna.h"
extern "C" {
#include "nna_ref.h"
}

#include <algorithm>
#include <array>
#include <cstdint>
#include <exception>
#include <fstream>
#include <functional>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

constexpr uint32_t BASE = 0x10000000u;
constexpr size_t RAM_BYTES = 65536;
constexpr uint64_t BUSY_LIMIT = 50000000;
constexpr uint32_t CTRL = 0x00, STATUS = 0x04, CYCLES = 0x24;
using Memory = std::array<uint8_t, RAM_BYTES>;

const std::array<uint32_t, 10> MASKS = {{
    0x00000004u, 0x00000007u,
    0xffffffffu, 0xffffffffu, 0xffffffffu, 0xffffffffu,
    0x00003f3fu, 0x003f03ffu, 0x00031f03u, 0xffffffffu
}};

struct Options {
    uint32_t seed = 1;
    uint32_t random = 200;
    uint32_t images = 20;
    std::string mnist;
};

struct Totals {
    uint64_t cycles = 0;
    uint64_t layers = 0;
};

[[noreturn]] void fail(const std::string &s) {
    throw std::runtime_error(s);
}

void require(bool condition, const std::string &s) {
    if (!condition)
        fail(s);
}

std::string hex32(uint32_t n) {
    std::ostringstream s;
    s << "0x" << std::hex << std::setw(8) << std::setfill('0') << n;
    return s.str();
}

std::string describe(const nna_cfg_t &c) {
    std::ostringstream s;
    s << "src=" << hex32(c.src_addr)
      << " wgt=" << hex32(c.wgt_addr)
      << " bias=" << hex32(c.bias_addr)
      << " dst=" << hex32(c.dst_addr)
      << " height=" << c.height << " width=" << c.width
      << " cin=" << c.cin << " cout=" << c.cout
      << " kernel=" << c.kernel << " shift=" << c.shift
      << " relu=" << c.relu << " pool=" << c.pool;
    return s.str();
}

uint32_t number(const std::string &s) {
    require(!s.empty() &&
            s.find_first_not_of("0123456789") == std::string::npos,
            "invalid unsigned decimal argument: " + s);
    size_t used = 0;
    unsigned long long v = std::stoull(s, &used, 10);
    require(used == s.size() && v <= std::numeric_limits<uint32_t>::max(),
            "argument out of range: " + s);
    return static_cast<uint32_t>(v);
}

Options arguments(int argc, char **argv) {
    Options o;
    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        require(i + 1 < argc, "missing value for " + a);
        std::string v = argv[++i];
        if (a == "--seed")
            o.seed = number(v);
        else if (a == "--random")
            o.random = number(v);
        else if (a == "--images")
            o.images = number(v);
        else if (a == "--mnist")
            o.mnist = v;
        else
            fail("unknown option: " + a);
    }
    require(o.images >= 1 && o.images <= 10000, "--images must be in 1..10000");
    return o;
}

struct Request {
    uint32_t addr = 0;
    uint32_t data = 0;
    uint32_t strb = 0;

    bool operator==(const Request &r) const {
        return addr == r.addr && data == r.data && strb == r.strb;
    }
};

struct RunStats {
    uint64_t busy = 0;
    uint64_t requests = 0;
    uint64_t reads = 0;
    uint64_t writes = 0;
    uint64_t waits = 0;
};

struct Expected {
    nna_cfg_t cfg{};
    Memory memory{};
    bool illegal = false;
    uint64_t output_bytes = 0;
};

struct Sizes {
    uint32_t input, weights, biases, output;
};

Sizes sizes(const nna_cfg_t &c) {
    require(!nna_cfg_illegal(&c), "sizes called with illegal configuration");
    uint32_t h = 0, w = 0;
    nna_out_dims(&c, &h, &w);
    uint32_t kh = c.kernel == 1 ? 3u : 1u;
    uint32_t kw = c.kernel == 0 ? 1u : 3u;
    return {c.height * c.width * c.cin,
            c.cout * kh * kw * c.cin, 4u * c.cout, h * w * c.cout};
}

nna_cfg_t config(uint32_t h = 5, uint32_t w = 7,
                 uint32_t ci = 2, uint32_t co = 3,
                 uint32_t kernel = 0, uint32_t shift = 3,
                 uint32_t relu = 0, uint32_t pool = 0) {
    nna_cfg_t c{};
    c.src_addr = BASE + 0x1000;
    c.wgt_addr = BASE + 0x4000;
    c.bias_addr = BASE + 0x8000;
    c.dst_addr = BASE + 0x9000;
    c.height = h;
    c.width = w;
    c.cin = ci;
    c.cout = co;
    c.kernel = kernel;
    c.shift = shift;
    c.relu = relu;
    c.pool = pool;
    return c;
}

class Bench {
public:
    Vnna dut;
    Memory memory{};
    nna_cfg_t context{};
    std::string case_name = "reset";
    unsigned max_wait = 0;
    RunStats stats;
    bool last_soft_wait = false;
    // Optional activity measurement; normal regression keeps random idle inputs.
    bool power_inputs = false;
    std::function<void()> sample_activity;

    Bench(uint32_t seed, Totals &totals)
        : rng(seed), totals(totals) {
        dut.clk = 0;
        dut.resetn = 0;
        dut.psel = 0;
        dut.penable = 0;
        dut.pwrite = 0;
        dut.paddr = 0;
        dut.pwdata = 0;
        dut.pstrb = 0;
        dut.pprot = 0;
        dut.mem_ready = 0;
        dut.mem_rdata = 0;
        cycle();
        cycle();
        dut.resetn = 1;
        cycle();
    }

    ~Bench() {
        dut.final();
    }

    uint32_t random32() {
        return rng();
    }

    uint32_t choose(uint32_t n) {
        require(n != 0, "empty random choice");
        const uint32_t threshold = (uint32_t(0) - n) % n;
        uint32_t x;
        do {
            x = random32();
        } while (x < threshold);
        return x % n;
    }

    void random_memory() {
        require(!dut.busy, "test attempted RAM preload while busy");
        for (auto &v : memory)
            v = static_cast<uint8_t>(random32());
    }

    void store32(uint32_t addr, uint32_t value) {
        for (unsigned i = 0; i < 4; ++i)
            memory[(addr - BASE + i) & 0xffffu] =
                static_cast<uint8_t>(value >> (8 * i));
    }

    nna_cfg_t registers_cfg() const {
        nna_cfg_t c{};
        c.src_addr = shadow[2];
        c.wgt_addr = shadow[3];
        c.bias_addr = shadow[4];
        c.dst_addr = shadow[5];
        c.width = shadow[6] & 63u;
        c.height = (shadow[6] >> 8) & 63u;
        c.cin = shadow[7] & 1023u;
        c.cout = (shadow[7] >> 16) & 63u;
        c.kernel = shadow[8] & 3u;
        c.shift = (shadow[8] >> 8) & 31u;
        c.relu = (shadow[8] >> 16) & 1u;
        c.pool = (shadow[8] >> 17) & 1u;
        return c;
    }

    uint32_t expected_register(uint32_t addr) const {
        if ((addr & 3u) || addr > CYCLES)
            return 0;
        if (addr == CTRL)
            return irq_en ? 4u : 0u;
        if (addr == STATUS)
            return (dut.busy ? 1u : 0u) |
                   (done ? 2u : 0u) | (error ? 4u : 0u);
        if (addr == CYCLES)
            return expected_cycles;
        return shadow[addr / 4];
    }

    void cycle() {
        dut.clk = 0;
        dut.eval();

        const bool initial_valid = dut.mem_valid;
        const Request initial = request();
        if (!initial_valid) {
            pending = false;
            dut.mem_ready = power_inputs ? 0 : choose(2);
            dut.mem_rdata = power_inputs ? 0 : random32();
        } else {
            if (!pending || !(initial == pending_request)) {
                pending = true;
                pending_request = initial;
                remaining_wait = choose(max_wait + 1);
            }
            if (remaining_wait != 0) {
                dut.mem_ready = 0;
                dut.mem_rdata = random32();
                --remaining_wait;
            } else {
                dut.mem_ready = 1;
                dut.mem_rdata = initial.strb == 0
                                    ? load32(initial.addr)
                                    : (power_inputs ? 0 : random32());
            }
        }
        dut.eval();

        const bool valid = dut.mem_valid;
        if (sample_activity) sample_activity();
        const bool ready = dut.mem_ready;
        const bool pre_busy = dut.busy;
        const Request settled = request();
        const bool access = dut.psel && dut.penable;
        const bool write = access && dut.pwrite;
        const uint32_t addr = dut.paddr;
        const uint32_t data = dut.pwdata;
        const bool soft = write && addr == CTRL && (data & 2u);

        require(dut.pready == 1, "PREADY is not 1");
        require(dut.pslverr == 0, "PSLVERR is not 0");
        if (valid) {
            require((settled.addr & 3u) == 0,
                    "unaligned memory request: " + hex32(settled.addr));
            require(pre_busy, "mem_valid asserted while busy is 0");
        }
        if (previous_wait && !previous_soft) {
            require(valid, "memory request withdrawn without soft reset");
            require(settled == previous_request,
                    "stalled memory request changed");
        }
        if (initialized) {
            require(bool(dut.irq) == (done && irq_en),
                    "IRQ differs from expected done && irq_en");
        }

        if (access && !dut.pwrite) {
            sampled_read = dut.prdata;
            const uint32_t expected = expected_register(addr);
            require(sampled_read == expected,
                    "register " + hex32(addr) + " expected " +
                    hex32(expected) + " actual " + hex32(sampled_read));
        }

        if (observing) {
            if (pre_busy)
                ++stats.busy;
            if (valid) {
                ++stats.requests;
                if (!ready) {
                    ++stats.waits;
                } else if (settled.strb == 0) {
                    ++stats.reads;
                } else {
                    ++stats.writes;
                    require((settled.strb & (settled.strb - 1u)) == 0,
                            "write transfer selects more than one byte");
                }
            }
        }
        if (active) {
            ++active_age;
            if (pre_busy)
                ++active_busy;
            require(active_busy <= BUSY_LIMIT,
                    "busy exceeded 50000000 cycles");
            require(active_age <= BUSY_LIMIT + 1024,
                    "run did not complete within bounded polling time");
        }

        previous_wait = valid && !ready;
        previous_request = settled;
        previous_soft = soft;
        last_soft_wait = soft && valid && !ready;

        if (valid && ready) {
            if (settled.strb != 0) {
                for (unsigned lane = 0; lane < 4; ++lane) {
                    if (settled.strb & (1u << lane)) {
                        memory[(settled.addr - BASE + lane) & 0xffffu] =
                            static_cast<uint8_t>(settled.data >> (8 * lane));
                    }
                }
            }
            pending = false;
        }

        dut.clk = 1;
        dut.eval();
        if (sample_activity) sample_activity();
        ++totals.cycles;
        require(!Verilated::gotFinish(), "DUT called $finish");

        update_edge(pre_busy, write, addr, data);
    }

    void idle(unsigned n = 1) {
        dut.psel = 0;
        dut.penable = 0;
        for (unsigned i = 0; i < n; ++i)
            cycle();
    }

    void write(uint32_t addr, uint32_t value) {
        apb_setup(addr, true, value);
        cycle();
        dut.penable = 1;
        cycle();
        dut.psel = 0;
        dut.penable = 0;
    }

    uint32_t read(uint32_t addr) {
        apb_setup(addr, false, 0);
        cycle();
        dut.penable = 1;
        cycle();
        dut.psel = 0;
        dut.penable = 0;
        return sampled_read;
    }

    void read_all() {
        for (uint32_t a = 0; a <= CYCLES; a += 4)
            read(a);
    }

    void program(const nna_cfg_t &c) {
        context = c;
        require(!dut.busy, "configuration programming attempted while busy");
        write(0x08, c.src_addr);
        write(0x0c, c.wgt_addr);
        write(0x10, c.bias_addr);
        write(0x14, c.dst_addr);
        write(0x18, c.width | (c.height << 8));
        write(0x1c, c.cin | (c.cout << 16));
        write(0x20, c.kernel | (c.shift << 8) |
                    (c.relu << 16) | (c.pool << 17));
        for (uint32_t a = 0x08; a <= 0x20; a += 4)
            read(a);
    }

    Expected begin(const nna_cfg_t &c, unsigned wait) {
        program(c);
        max_wait = wait;
        Expected e;
        e.cfg = c;
        e.memory = memory;
        e.illegal = nna_run(&c, e.memory.data()) != 0;
        require(e.illegal == bool(nna_cfg_illegal(&c)),
                "reference legality APIs disagree");
        if (!e.illegal)
            e.output_bytes = sizes(c).output;
        write(CTRL, 1u | (irq_en ? 4u : 0u));
        return e;
    }

    uint32_t finish(const Expected &e) {
        uint32_t status = 0;
        uint64_t polls = 0;
        do {
            status = read(STATUS);
            require(++polls <= BUSY_LIMIT / 2 + 1024,
                    "STATUS.done polling timeout");
        } while (!(status & 2u));

        require(!(status & 1u), "done observed while busy");
        require(bool(status & 4u) == e.illegal,
                "STATUS.error differs from reference illegal flag");
        const uint32_t count = read(CYCLES);
        if (e.illegal) {
            require(stats.requests == 0, "illegal run issued a memory request");
            require(stats.busy == 0, "illegal run asserted busy");
            require(count == 0, "illegal run has nonzero CYCLES");
        } else {
            require(count == stats.busy,
                    "CYCLES=" + std::to_string(count) +
                    " counted busy cycles=" + std::to_string(stats.busy));
            require(stats.writes == e.output_bytes,
                    "write transfers=" + std::to_string(stats.writes) +
                    " expected output bytes=" + std::to_string(e.output_bytes));
        }

        for (size_t i = 0; i < memory.size(); ++i) {
            if (memory[i] != e.memory[i]) {
                fail("RAM mismatch offset=" + hex32(static_cast<uint32_t>(i)) +
                     " expected=" + hex32(e.memory[i]) +
                     " actual=" + hex32(memory[i]));
            }
        }
        ++checked;
        report_busy += stats.busy;
        report_reads += stats.reads;
        report_writes += stats.writes;
        report_waits += stats.waits;
        observing = false;
        return count;
    }

    uint32_t run_layer(const nna_cfg_t &c, unsigned wait) {
        Expected e = begin(c, wait);
        return finish(e);
    }

    void wait_slot() {
        for (unsigned i = 0; i < 10000; ++i) {
            require(dut.busy, "run ended before a reset wait slot was found");
            if (pending && remaining_wait >= 2)
                return;
            idle();
        }
        fail("could not find a memory wait slot");
    }

    void check_soft_release() {
        bool released = false;
        for (unsigned i = 0; i < 4; ++i) {
            idle();
            if (!dut.busy && !dut.mem_valid) {
                released = true;
                break;
            }
        }
        require(released, "soft reset did not release memory within 4 cycles");
        observing = false;
        require((read(STATUS) & 7u) == 0,
                "soft reset did not clear busy/done/error");
    }

    void fill_tensors(const nna_cfg_t &c, int mode = 0,
                      bool fill_input = true) {
        Sizes z = sizes(c);
        if (fill_input) {
            for (uint32_t i = 0; i < z.input; ++i) {
                int value = static_cast<int>(choose(17)) - 8;
                if (mode == 1)
                    value = 127;
                if (mode == 2)
                    value = -128;
                if (mode == 3)
                    value = -3;
                if (mode == 4)
                    value = -1;
                memory[c.src_addr - BASE + i] = static_cast<uint8_t>(value);
            }
        }
        for (uint32_t i = 0; i < z.weights; ++i) {
            int value = static_cast<int>(choose(17)) - 8;
            if (mode == 1 || mode == 2)
                value = 127;
            if (mode == 3 || mode == 4)
                value = 1;
            memory[c.wgt_addr - BASE + i] = static_cast<uint8_t>(value);
        }
        for (uint32_t co = 0; co < c.cout; ++co) {
            uint32_t bias =
                static_cast<uint32_t>(static_cast<int>(choose(65)) - 32);
            if (mode == 1)
                bias = 0x7fffffffu;
            if (mode == 2)
                bias = 0x80000000u;
            if (mode == 3)
                bias = static_cast<uint32_t>(-2);
            if (mode == 4) {
                const uint32_t values[] = {
                    0xfffffffeu, 0xffffffffu, 0u, 1u,
                    0x80000000u, 0x7fffffffu
                };
                bias = values[co % 6];
            }
            store32(c.bias_addr + 4 * co, bias);
        }
    }

    std::string metrics() const {
        return "checked=" + std::to_string(checked) +
               " busy_cycles=" + std::to_string(report_busy) +
               " reads=" + std::to_string(report_reads) +
               " writes=" + std::to_string(report_writes) +
               " waits=" + std::to_string(report_waits);
    }

private:
    std::mt19937 rng;
    Totals &totals;
    std::array<uint32_t, 10> shadow{};
    bool initialized = false;
    bool done = false;
    bool error = false;
    bool irq_en = false;
    uint32_t expected_cycles = 0;
    bool active = false;
    bool observing = false;
    uint64_t active_busy = 0;
    uint64_t active_age = 0;
    bool pending = false;
    Request pending_request;
    unsigned remaining_wait = 0;
    bool previous_wait = false;
    bool previous_soft = false;
    Request previous_request;
    uint32_t sampled_read = 0;
    uint64_t checked = 0;
    uint64_t report_busy = 0;
    uint64_t report_reads = 0;
    uint64_t report_writes = 0;
    uint64_t report_waits = 0;

    Request request() const {
        return {static_cast<uint32_t>(dut.mem_addr),
                static_cast<uint32_t>(dut.mem_wdata),
                static_cast<uint32_t>(dut.mem_wstrb)};
    }

    uint32_t load32(uint32_t addr) const {
        uint32_t value = 0;
        for (unsigned lane = 0; lane < 4; ++lane)
            value |= uint32_t(memory[(addr - BASE + lane) & 0xffffu])
                     << (8 * lane);
        return value;
    }

    void apb_setup(uint32_t addr, bool wr, uint32_t value) {
        dut.psel = 1;
        dut.penable = 0;
        dut.pwrite = wr;
        dut.paddr = addr;
        dut.pwdata = value;
        dut.pstrb = choose(16);
        dut.pprot = choose(8);
    }

    void update_edge(bool pre_busy, bool write_access,
                     uint32_t addr, uint32_t data) {
        if (!dut.resetn) {
            shadow.fill(0);
            done = error = irq_en = false;
            active = observing = false;
            expected_cycles = 0;
            active_busy = active_age = 0;
            initialized = true;
            return;
        }

        const bool ctrl_write = write_access && addr == CTRL;
        const bool soft = ctrl_write && (data & 2u);

        // Infer completion only from the public busy transition, not IRQ or
        // STATUS.done. CYCLES and sticky status are independent expectations.
        if (soft) {
            done = error = false;
            active = false;
        } else {
            if (active && pre_busy && !dut.busy) {
                done = true;
                error = false;
                expected_cycles = static_cast<uint32_t>(active_busy);
                active = false;
            }
            if (write_access && addr == STATUS) {
                if (data & 2u)
                    done = false;
                if (data & 4u)
                    error = false;
            }
            if (ctrl_write)
                irq_en = (data & 4u) != 0;

            if (ctrl_write && (data & 1u) && !pre_busy) {
                ++totals.layers;
                stats = RunStats{};
                observing = true;
                active_busy = active_age = 0;
                done = error = false;
                nna_cfg_t c = registers_cfg();
                if (nna_cfg_illegal(&c)) {
                    done = error = true;
                    expected_cycles = 0;
                    active = false;
                } else {
                    active = true;
                }
            }
        }

        if (write_access && !pre_busy &&
            addr >= 0x08 && addr <= 0x20 && !(addr & 3u)) {
            shadow[addr / 4] = data & MASKS[addr / 4];
        }
    }
};

std::string test_regs(Bench &b) {
    b.case_name = "reset-values";
    for (uint32_t addr = 0; addr <= CYCLES; addr += 4)
        require(b.read(addr) == 0, "nonzero register reset value");

    // CTRL patterns cannot launch a legal layer while DIM and CHAN are zero.
    b.case_name = "ctrl-patterns";
    b.write(CTRL, 0xffffffffu);
    b.read(CTRL);
    for (unsigned i = 0; i < 32; ++i) {
        b.write(CTRL, b.random32());
        b.read(CTRL);
        b.read(STATUS);
        b.read(CYCLES);
    }
    b.write(CTRL, 2u);
    b.read_all();

    for (uint32_t addr = STATUS; addr <= CYCLES; addr += 4) {
        b.case_name = "register-pattern-" + hex32(addr);
        b.write(addr, 0xffffffffu);
        b.read(addr);
        for (unsigned i = 0; i < 16; ++i) {
            b.write(addr, b.random32());
            b.read(addr);
        }
    }

    for (uint32_t addr : {0x28u, 0xffcu}) {
        b.case_name = "unmapped-" + hex32(addr);
        std::array<uint32_t, 10> before{};
        for (unsigned i = 0; i < before.size(); ++i)
            before[i] = b.read(4 * i);
        require(b.read(addr) == 0, "unmapped read was not zero");
        b.write(addr, 0xffffffffu);
        b.write(addr, b.random32());
        require(b.read(addr) == 0, "unmapped read changed after write");
        for (unsigned i = 0; i < before.size(); ++i)
            require(b.read(4 * i) == before[i],
                    "unmapped write changed a register");
    }
    return "reset, masks, pulses, RO, W1C, ignored APB attributes, unmapped";
}

std::string test_directed(Bench &b) {
    std::vector<nna_cfg_t> cases;
    std::vector<int> modes;
    auto add = [&](nna_cfg_t c, int mode = 0) {
        cases.push_back(c);
        modes.push_back(mode);
    };

    for (uint32_t kernel = 0; kernel < 3; ++kernel)
        for (uint32_t relu = 0; relu < 2; ++relu)
            for (uint32_t pool = 0; pool < 2; ++pool)
                add(config(5, 7, 2, 3, kernel, 3, relu, pool));

    add(config(1, 1, 400, 10, 0, 9));
    add(config(1, 1, 512, 2, 0, 8));
    add(config(32, 32, 1, 2, 0, 3));
    add(config(3, 3, 1, 32, 0, 1));
    add(config(1, 1, 1, 6, 0, 0), 3);
    add(config(1, 1, 1, 6, 0, 1), 4);
    add(config(1, 1, 1, 6, 0, 31), 4);
    add(config(1, 1, 512, 3, 0, 0), 1);
    add(config(1, 1, 512, 3, 0, 0), 2);
    add(config(1, 1, 512, 3, 0, 31), 1);
    add(config(1, 1, 512, 3, 0, 31), 2);
    add(config(3, 3, 512, 1, 1, 0), 1);
    add(config(3, 3, 512, 1, 1, 31), 2);
    // Row strides of 1024, 2048 and 4096 bytes: consecutive kernel rows
    // differ only in upper address bits (catches a truncated cache tag).
    add(config(3, 4, 256, 1, 1, 4));
    add(config(3, 8, 256, 1, 1, 4));
    add(config(3, 32, 128, 2, 1, 4));
    // Shapes where two consecutive input word reads are exactly a multiple
    // of 1024 bytes apart (found by search), so a short tag would hit falsely.
    add(config(3, 6, 73, 1, 1, 3));
    add(config(3, 7, 255, 1, 1, 4));

    for (size_t i = 0; i < cases.size(); ++i) {
        b.random_memory();
        b.fill_tensors(cases[i], modes[i]);
        const Memory initial = b.memory;
        for (unsigned wait : {0u, 3u}) {
            b.case_name = "directed-" + std::to_string(i) +
                          "-wait-" + std::to_string(wait);
            b.memory = initial;
            b.run_layer(cases[i], wait);
        }
    }
    return b.metrics();
}

std::string test_illegal(Bench &b) {
    const nna_cfg_t good = config(5, 5, 2, 3, 1, 3);
    std::vector<nna_cfg_t> cases;
    auto add = [&](const std::function<void(nna_cfg_t &)> &mutate) {
        nna_cfg_t c = good;
        mutate(c);
        require(nna_cfg_illegal(&c), "illegal test construction was legal");
        cases.push_back(c);
    };

    add([](nna_cfg_t &c) { c.height = 0; });
    add([](nna_cfg_t &c) { c.width = 0; });
    add([](nna_cfg_t &c) { c.height = 33; });
    add([](nna_cfg_t &c) { c.width = 33; });
    add([](nna_cfg_t &c) { c.height = 2; });
    add([](nna_cfg_t &c) { c.width = 2; });
    add([](nna_cfg_t &c) { c.cin = 0; });
    add([](nna_cfg_t &c) { c.cin = 1023; });
    add([](nna_cfg_t &c) { c.cin = 513; });  // first illegal value
    add([](nna_cfg_t &c) { c.cout = 0; });
    add([](nna_cfg_t &c) { c.cout = 33; });
    add([](nna_cfg_t &c) { c.kernel = 3; });
    add([](nna_cfg_t &c) { c.height = 3; c.pool = 1; });
    add([](nna_cfg_t &c) { c.width = 3; c.pool = 1; });

    for (unsigned field = 0; field < 4; ++field) {
        for (unsigned kind = 0; kind < 4; ++kind) {
            nna_cfg_t c = good;
            uint32_t *addresses[] = {
                &c.src_addr, &c.wgt_addr, &c.bias_addr, &c.dst_addr
            };
            uint32_t &addr = *addresses[field];
            if (kind == 0)
                addr |= 1u;
            if (kind == 1)
                addr = BASE - 4;
            if (kind == 2)
                addr = BASE + RAM_BYTES;
            if (kind == 3)
                addr = BASE + RAM_BYTES + 4;
            cases.push_back(c);
        }
    }

    for (size_t i = 0; i < cases.size(); ++i) {
        b.case_name = "illegal-" + std::to_string(i);
        b.random_memory();
        b.run_layer(cases[i], i & 1u ? 3u : 0u);
    }
    b.case_name = "legal-after-illegal";
    b.random_memory();
    b.fill_tensors(good);
    b.run_layer(good, 3);
    require((b.read(STATUS) & 4u) == 0, "legal run did not clear error");
    return b.metrics();
}

std::string test_busy_rules(Bench &b) {
    nna_cfg_t bad = config();
    bad.cin = 0;
    b.case_name = "w1c-error-done";
    b.run_layer(bad, 0);
    b.write(STATUS, 4u);
    require(b.read(STATUS) == 2u, "clearing error also changed done");
    b.write(STATUS, 2u);
    require(b.read(STATUS) == 0u, "done W1C failed");
    b.run_layer(bad, 0);
    b.write(STATUS, 2u);
    require(b.read(STATUS) == 4u, "clearing done also changed error");
    b.write(STATUS, 4u);
    require(b.read(STATUS) == 0u, "error W1C failed");

    nna_cfg_t small = config(2, 2, 1, 1);
    b.random_memory();
    b.fill_tensors(small);
    const uint32_t previous = b.run_layer(small, 0);
    require(previous != 0, "legal baseline had zero CYCLES");

    nna_cfg_t c = config(12, 12, 24, 8, 1, 7);
    b.case_name = "busy-writes";
    b.random_memory();
    b.fill_tensors(c);
    Expected e = b.begin(c, 3);
    require(b.read(STATUS) == 1u, "start did not clear done/error");
    require(b.read(CYCLES) == previous,
            "CYCLES changed before the new run completed");

    for (uint32_t addr = 0x08; addr <= 0x20; addr += 4) {
        require(b.dut.busy, "busy_rules layer finished too soon");
        uint32_t old = b.read(addr);
        b.write(addr, ~old);
        require(b.read(addr) == old,
                "configuration write while busy was not ignored");
    }
    b.write(CTRL, 5u);
    require(b.read(CTRL) == 4u, "irq_en could not be enabled while busy");
    b.write(CTRL, 1u);
    require(b.read(CTRL) == 0u, "irq_en could not be disabled while busy");
    b.write(CTRL, 4u);
    require(b.read(CTRL) == 4u, "irq_en update while busy failed");
    b.write(STATUS, 6u);
    require(b.read(STATUS) == 1u, "W1C while busy changed engine state");
    require(b.read(CYCLES) == previous, "CYCLES changed while busy");
    b.finish(e);
    b.write(STATUS, 2u);
    require(b.read(STATUS) == 0u, "done W1C after legal run failed");
    return b.metrics();
}

std::string test_soft_reset(Bench &b) {
    nna_cfg_t baseline = config(2, 2, 1, 1);
    b.random_memory();
    b.fill_tensors(baseline);
    b.run_layer(baseline, 0);
    b.write(CTRL, 4u);

    nna_cfg_t c = config(12, 12, 24, 8, 1, 7);
    for (unsigned trial = 0; trial < 5; ++trial) {
        b.case_name = "soft-reset-trial-" + std::to_string(trial);
        b.random_memory();
        b.fill_tensors(c);
        const Memory initial = b.memory;
        const uint32_t previous = b.read(CYCLES);
        const uint32_t irq_before = b.read(CTRL);

        b.begin(c, 3);
        if (trial == 0) {
            b.wait_slot();
        } else {
            b.idle(1 + b.choose(300));
        }
        require(b.dut.busy, "soft-reset layer finished too soon");
        // Bit 2 is deliberately opposite to the saved irq_en.
        b.write(CTRL, 2u | (irq_before ? 0u : 4u));
        if (trial == 0)
            require(b.last_soft_wait,
                    "targeted soft reset did not interrupt a waiting request");
        b.check_soft_release();
        require(b.read(CYCLES) == previous, "soft reset changed CYCLES");
        require(b.read(CTRL) == irq_before, "soft reset changed irq_en");
        b.read_all();

        b.memory = initial;
        b.run_layer(c, 3);
    }

    b.case_name = "idle-soft-reset";
    uint32_t previous = b.read(CYCLES);
    b.write(CTRL, 2u);
    b.check_soft_release();
    b.read_all();
    require(b.read(CYCLES) == previous, "idle soft reset changed CYCLES");
    require(b.read(CTRL) == 4u, "idle soft reset changed irq_en");

    b.case_name = "start-plus-soft-reset";
    b.write(CTRL, 3u);
    b.check_soft_release();
    b.idle(8);
    require(b.read(STATUS) == 0u, "start won over soft reset");
    require(b.read(CYCLES) == previous,
            "start-plus-soft-reset changed CYCLES");
    require(b.read(CTRL) == 4u, "start-plus-soft-reset changed irq_en");
    b.read_all();

    b.case_name = "idle-soft-reset-error";
    nna_cfg_t bad = c;
    bad.width = 0;
    b.run_layer(bad, 0);
    b.write(CTRL, 2u);
    b.check_soft_release();
    b.read_all();
    require(b.read(CYCLES) == 0u, "idle reset changed illegal-run CYCLES");
    require(b.read(CTRL) == 4u, "idle error reset changed irq_en");
    return b.metrics();
}

std::string test_irq(Bench &b) {
    nna_cfg_t c = config(4, 4, 2, 3, 0, 3);
    b.case_name = "irq-disabled";
    b.random_memory();
    b.fill_tensors(c);
    b.write(CTRL, 0u);
    b.run_layer(c, 0);
    b.idle();
    require(!b.dut.irq, "IRQ high with irq_en=0");

    b.case_name = "irq-enable-sticky-done";
    b.write(CTRL, 4u);
    b.idle();
    require(b.dut.irq, "enabling IRQ with done set did not assert IRQ");
    b.write(STATUS, 2u);
    b.idle();
    require(!b.dut.irq, "clearing done did not lower IRQ");

    b.case_name = "irq-enabled-run";
    b.run_layer(c, 3);
    b.idle();
    require(b.dut.irq, "enabled completion did not assert IRQ");
    b.write(CTRL, 0u);
    b.idle();
    require(!b.dut.irq, "disabling irq_en did not lower IRQ");
    b.write(CTRL, 4u);
    b.write(STATUS, 2u);
    b.idle();
    require(!b.dut.irq, "IRQ remained high after done W1C");
    return b.metrics();
}

std::string test_back_to_back(Bench &b) {
    nna_cfg_t a = config(8, 8, 1, 2, 0, 3, 1, 1);
    nna_cfg_t c = config(4, 4, 2, 3, 2, 3, 1, 0);
    nna_cfg_t d = config(4, 2, 3, 2, 0, 3, 0, 0);
    c.src_addr = a.dst_addr;
    c.wgt_addr = BASE + 0x5000;
    c.bias_addr = BASE + 0x8100;
    c.dst_addr = BASE + 0xa000;
    d.src_addr = c.dst_addr;
    d.wgt_addr = BASE + 0x6000;
    d.bias_addr = BASE + 0x8200;
    d.dst_addr = BASE + 0xb000;

    b.random_memory();
    b.fill_tensors(a);
    b.fill_tensors(c, 0, false);
    b.fill_tensors(d, 0, false);
    unsigned i = 0;
    for (const nna_cfg_t &layer : {a, c, d}) {
        b.case_name = "chain-layer-" + std::to_string(++i);
        b.run_layer(layer, i == 2 ? 3u : 0u);
    }
    return b.metrics();
}

void random_placement(Bench &b, nna_cfg_t &c) {
    Sizes z = sizes(c);
    const uint32_t lengths[] = {z.input, z.weights, z.biases, z.output};
    uint32_t *addresses[] = {
        &c.src_addr, &c.wgt_addr, &c.bias_addr, &c.dst_addr
    };
    std::vector<std::pair<uint32_t, uint32_t>> occupied;
    for (unsigned region = 0; region < 4; ++region) {
        bool placed = false;
        for (unsigned attempt = 0; attempt < 10000; ++attempt) {
            const uint32_t length = lengths[region];
            require(length <= RAM_BYTES, "random region larger than RAM");
            uint32_t start =
                4u * b.choose((static_cast<uint32_t>(RAM_BYTES) - length) / 4 + 1);
            bool overlap = false;
            for (const auto &r : occupied)
                overlap |= start < r.second && r.first < start + length;
            if (!overlap) {
                *addresses[region] = BASE + start;
                occupied.emplace_back(start, start + length);
                placed = true;
                break;
            }
        }
        require(placed, "random non-overlapping placement failed");
    }
}

std::string test_random(Bench &b, uint32_t count) {
    uint64_t legal = 0, illegal = 0, saturated_pos = 0, saturated_neg = 0;
    for (uint32_t i = 0; i < count; ++i) {
        b.case_name = "random-" + std::to_string(i);
        const uint32_t kernel = b.choose(3);
        const uint32_t kh = kernel == 1 ? 3u : 1u;
        const uint32_t kw = kernel == 0 ? 1u : 3u;
        nna_cfg_t c = config(kh + b.choose(13 - kh),
                             kw + b.choose(13 - kw),
                             1 + b.choose(24), 1 + b.choose(8),
                             kernel, 0, b.choose(2), 0);
        c.shift = b.choose(4) == 0 ? b.choose(32) : b.choose(13);
        if (c.height - kh + 1 >= 2 && c.width - kw + 1 >= 2)
            c.pool = b.choose(2);
        random_placement(b, c);
        b.random_memory();

        Sizes z = sizes(c);
        for (uint32_t j = 0; j < z.input; ++j)
            b.memory[c.src_addr - BASE + j] =
                static_cast<uint8_t>(static_cast<int>(b.choose(33)) - 16);
        for (uint32_t j = 0; j < z.weights; ++j)
            b.memory[c.wgt_addr - BASE + j] =
                static_cast<uint8_t>(static_cast<int>(b.choose(33)) - 16);
        for (uint32_t co = 0; co < c.cout; ++co) {
            uint32_t bias = b.choose(4) == 0
                                ? b.random32()
                                : static_cast<uint32_t>(
                                      static_cast<int>(b.choose(2049)) - 1024);
            b.store32(c.bias_addr + 4 * co, bias);
        }

        if (i % 10 == 9) {
            switch (b.choose(14)) {
            case 0: c.height = 0; break;
            case 1: c.width = 33; break;
            case 2: c.cin = 0; break;
            case 3: c.cin = 1023; break;
            case 4: c.cout = 0; break;
            case 5: c.cout = 33; break;
            case 6: c.kernel = 3; break;
            case 7:
                c.kernel = 0;
                c.height = 1;
                c.pool = 1;
                break;
            case 8: c.src_addr |= 1u; break;
            case 9: c.wgt_addr = BASE - 4; break;
            case 10: c.bias_addr = BASE + RAM_BYTES; break;
            case 11: c.dst_addr |= 2u; break;
            case 12: c.height = 1; c.kernel = 1; break;
            default: c.width = 1; c.kernel = 2; break;
            }
        }

        const unsigned waits[] = {0, 1, 3};
        Expected e = b.begin(c, waits[b.choose(3)]);
        if (e.illegal) {
            ++illegal;
        } else {
            ++legal;
            for (uint64_t j = 0; j < e.output_bytes; ++j) {
                uint8_t value = e.memory[c.dst_addr - BASE + j];
                saturated_pos += value == 127;
                saturated_neg += value == 128;
            }
        }
        b.finish(e);
    }
    return "legal=" + std::to_string(legal) +
           " illegal=" + std::to_string(illegal) +
           " sat127=" + std::to_string(saturated_pos) +
           " sat-128=" + std::to_string(saturated_neg) + " " + b.metrics();
}

std::vector<uint8_t> load_file(const std::string &path, size_t expected) {
    std::ifstream f(path, std::ios::binary | std::ios::ate);
    require(bool(f), "cannot open " + path);
    std::streamoff length = f.tellg();
    require(length >= 0 && static_cast<uint64_t>(length) == expected,
            "wrong file size: " + path + " expected=" +
            std::to_string(expected) + " actual=" + std::to_string(length));
    f.seekg(0);
    std::vector<uint8_t> data(expected);
    f.read(reinterpret_cast<char *>(data.data()),
           static_cast<std::streamsize>(data.size()));
    require(bool(f), "cannot read " + path);
    return data;
}

int signed_byte(uint8_t x) {
    return x < 128 ? int(x) : int(x) - 256;
}

std::string test_mnist(Bench &b, const Options &o,
                       uint32_t dataset_images = 10000,
                       const std::string &suffix = "") {
    const std::string separator =
        !o.mnist.empty() && o.mnist.back() == '/' ? "" : "/";
    const std::string root = o.mnist + separator;
    auto params = load_file(root + "mnist_params.bin", 5384);
    require(o.images <= dataset_images, "not enough MNIST images");
    auto images = load_file(root + "test_images" + suffix + ".bin", size_t(dataset_images) * 784u);
    auto labels = load_file(root + "test_labels" + suffix + ".bin", dataset_images);
    for (uint32_t i = 0; i < o.images; ++i)
        require(labels[i] < 10, "MNIST label outside 0..9");

    nna_cfg_t a = config(28, 28, 1, 8, 1, 9, 1, 1);
    a.src_addr = BASE + 0x1800;
    a.wgt_addr = BASE;
    a.bias_addr = BASE + 0x0048;
    a.dst_addr = BASE + 0x1c00;
    nna_cfg_t c = config(13, 13, 8, 16, 1, 9, 1, 1);
    c.src_addr = BASE + 0x1c00;
    c.wgt_addr = BASE + 0x0080;
    c.bias_addr = BASE + 0x0500;
    c.dst_addr = BASE + 0x2200;
    nna_cfg_t d = config(1, 1, 400, 10, 0, 8, 0, 0);
    d.src_addr = BASE + 0x2200;
    d.wgt_addr = BASE + 0x0540;
    d.bias_addr = BASE + 0x14e0;
    d.dst_addr = BASE + 0x2400;

    b.random_memory();
    std::copy(params.begin(), params.end(), b.memory.begin());
    uint64_t first_cycles = 0;
    uint32_t correct = 0;
    for (uint32_t image = 0; image < o.images; ++image) {
        std::copy_n(images.begin() + size_t(image) * 784, 784,
                    b.memory.begin() + 0x1800);
        unsigned layer = 0;
        for (const nna_cfg_t &cfg : {a, c, d}) {
            b.case_name = "mnist-image-" + std::to_string(image) +
                          "-layer-" + std::to_string(++layer);
            uint32_t cycles = b.run_layer(cfg, 0);
            if (image == 0)
                first_cycles += cycles;
        }
        unsigned prediction = 0;
        for (unsigned co = 1; co < 10; ++co)
            if (signed_byte(b.memory[0x2400 + co]) >
                signed_byte(b.memory[0x2400 + prediction]))
                prediction = co;
        correct += prediction == labels[image];
    }

    std::ostringstream s;
    s << "accuracy=" << correct << "/" << o.images << " ("
      << std::fixed << std::setprecision(2)
      << (100.0 * correct / o.images) << "%)"
      << " first_image_cycles=" << first_cycles << " " << b.metrics();
    return s.str();
}

} // namespace

#ifndef NNA_BENCH_LIBRARY
int main(int argc, char **argv) {
    Verilated::commandArgs(argc, argv);
    Options options;
    Totals totals;
    try {
        options = arguments(argc, argv);
    } catch (const std::exception &e) {
        std::cout << "FAIL  args  " << e.what() << "\n"
                  << "RESULT: FAIL  groups=0  layers_run=0  cycles=0\n";
        return 1;
    }

    uint32_t groups = 0;
    bool passed = true;
    auto group = [&](const std::string &name,
                     const std::function<std::string(Bench &)> &test) {
        ++groups;
        std::unique_ptr<Bench> bench;
        try {
            bench = std::make_unique<Bench>(options.seed, totals);
            std::string details = test(*bench);
            std::cout << "PASS  " << name << "  " << details << "\n";
        } catch (const std::exception &e) {
            passed = false;
            std::cout << "FAIL  " << name << "  " << e.what() << "\n";
            nna_cfg_t c{};
            std::string case_name = "construction";
            if (bench) {
                c = bench->context;
                if (name == "regs")
                    c = bench->registers_cfg();
                case_name = bench->case_name;
            }
            std::cout << "CONFIG seed=" << options.seed
                      << " case=" << case_name << " " << describe(c) << "\n";
        }
    };

    group("regs", test_regs);
    group("directed", test_directed);
    group("illegal", test_illegal);
    group("busy_rules", test_busy_rules);
    group("soft_reset", test_soft_reset);
    group("irq", test_irq);
    group("back_to_back", test_back_to_back);
    group("random", [&](Bench &b) { return test_random(b, options.random); });
    if (!options.mnist.empty())
        group("mnist", [&](Bench &b) { return test_mnist(b, options); });

    std::cout << "RESULT: " << (passed ? "PASS" : "FAIL")
              << "  groups=" << groups
              << "  layers_run=" << totals.layers
              << "  cycles=" << totals.cycles << "\n";
    return passed ? 0 : 1;
}
#endif
