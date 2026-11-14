// Compares soc_sram_bank (sky130 macros) with soc_ram cycle by cycle.
// rdata must match in every cycle after a read until the next access; after
// a write the two are allowed to differ (see soc_sram_bank.sv).
#include "Vsram_bank_equiv.h"
#include "verilated.h"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <string>

int main(int argc, char **argv) {
    Verilated::commandArgs(argc, argv);
    uint32_t seed = 1, cycles = 200000;
    for (int i = 1; i + 1 < argc; ++i) {
        if (std::string(argv[i]) == "--seed") seed = std::strtoul(argv[i + 1], nullptr, 0);
        if (std::string(argv[i]) == "--cycles") cycles = std::strtoul(argv[i + 1], nullptr, 0);
    }
    std::mt19937 rng(seed);
    Vsram_bank_equiv top;
    const uint32_t words = 1u << 12;

    auto step = [&](bool en, uint32_t wstrb, uint32_t addr, uint32_t wdata) {
        top.en = en; top.wstrb = wstrb; top.addr = addr; top.wdata = wdata;
        top.clk = 0; top.eval();
        top.clk = 1; top.eval();   // rising edge: access registered
        top.clk = 0; top.eval();   // falling edge: macro reads/writes
    };

    // Fill every word so both memories start from the same contents.
    for (uint32_t a = 0; a < words; ++a) step(true, 0xf, a, rng());
    step(false, 0, 0, 0);

    uint64_t compared = 0, reads = 0, writes = 0, errors = 0;
    bool last_was_read = false;
    for (uint32_t c = 0; c < cycles; ++c) {
        uint32_t kind = rng() % 100;
        bool en = kind < 70;
        bool wr = en && kind < 30;
        uint32_t wstrb = wr ? (1 + rng() % 15) : 0;
        // Bias addresses towards bank edges and the same word twice in a row.
        uint32_t addr = (rng() % 4 == 0) ? ((rng() % 8) * 512 + (rng() % 2 ? 511 : 0)) : rng() % words;
        step(en, wstrb, addr, rng());
        if (en) { last_was_read = !wr; reads += !wr; writes += wr; }
        // After the edge, rdata reflects the previous access.
        if (last_was_read) {
            ++compared;
            if (top.rdata_ref != top.rdata_bank && errors++ < 10)
                std::printf("MISMATCH cycle %u: ref=%08x bank=%08x\n", c, top.rdata_ref, top.rdata_bank);
        }
    }
    std::printf("SUMMARY seed=%u cycles=%u reads=%llu writes=%llu compared=%llu errors=%llu\n",
                seed, cycles, (unsigned long long)reads, (unsigned long long)writes,
                (unsigned long long)compared, (unsigned long long)errors);
    std::printf("RESULT: %s\n", errors ? "FAIL" : "PASS");
    return errors ? 1 : 0;
}
