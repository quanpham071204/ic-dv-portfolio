// Simulation-only word access to either soc_ram or a bank of sky130 macros.
// Resolve public memories by scope so generated C++ module class names and
// the number of elaborated macro instances do not leak into the test bench.
#ifndef SOC_RAM_ACCESS_H
#define SOC_RAM_ACCESS_H

#include "verilated.h"
#include "verilated_syms.h"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

class RamAccess {
public:
    void bind(const std::string &path, unsigned word_bits, bool macros)
    {
        word_count = 1u << word_bits;
        bank_bits = macros ? 9u : word_bits;
        const uint32_t bank_count = word_count >> bank_bits;
        for (uint32_t b = 0; b < bank_count; ++b) {
            const std::string scope_name = macros
                ? path + ".g_bank[" + std::to_string(b) + "].u_macro" : path;
            const VerilatedScope *scope = Verilated::scopeFind(scope_name.c_str());
            const VerilatedVar *mem = scope ? scope->varFind("mem") : nullptr;
            if (!mem) {
                std::fprintf(stderr, "ERROR: public RAM not found: %s.mem\n", scope_name.c_str());
                std::exit(2);
            }
            banks.push_back(static_cast<uint32_t *>(mem->datap()));
        }
    }

    uint32_t words() const { return word_count; }
    uint32_t bytes() const { return words() * 4u; }

    uint32_t read(uint32_t addr) const { return word(addr); }
    void write(uint32_t addr, uint32_t value) { word(addr) = value; }

    void clear()
    {
        for (uint32_t addr = 0; addr < words(); ++addr) write(addr, 0);
    }

private:
    uint32_t word_count = 0;
    unsigned bank_bits = 0;
    std::vector<uint32_t *> banks;

    uint32_t &word(uint32_t addr) const
    {
        if (addr >= words()) {
            std::fprintf(stderr, "ERROR: RAM word address %u outside %u words\n", addr, words());
            std::exit(2);
        }
        // SRAM: bank = addr >> 9, row = addr & 511. soc_ram: one array.
        return banks[addr >> bank_bits][addr & ((1u << bank_bits) - 1u)];
    }
};

#endif
