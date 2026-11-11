#include <cstdint>
#include <cstdio>
#include <cstdlib>

#include "Vhello_counter.h"
#include "verilated.h"

static void tick(Vhello_counter &top) {
    top.clk = 0;
    top.eval();
    top.clk = 1;
    top.eval();
}

static void check_count(const char *phase, int cycle, uint8_t got, uint8_t expected) {
    if (got != expected) {
        std::fprintf(stderr,
                     "FAIL [%s] cycle=%d: expected=%u (0x%02x), observed=%u (0x%02x)\n",
                     phase, cycle,
                     static_cast<unsigned>(expected), static_cast<unsigned>(expected),
                     static_cast<unsigned>(got), static_cast<unsigned>(got));
        std::exit(1);
    }
}

int main(int argc, char **argv) {
    Verilated::commandArgs(argc, argv);
    Vhello_counter top;

    // 1. Synchronous active-high reset check
    top.rst = 1;
    top.clk = 0;
    top.eval();
    tick(top);
    check_count("reset_1_a", 0, top.count, 0);
    tick(top);
    check_count("reset_1_b", 1, top.count, 0);

    // 2. Count a few cycles after releasing reset
    top.rst = 0;
    for (int i = 1; i <= 5; ++i) {
        tick(top);
        check_count("count_initial", i, top.count, static_cast<uint8_t>(i));
    }

    // 3. Continue counting up to 255 and verify 255 -> 0 wrap-around
    for (int i = 6; i <= 255; ++i) {
        tick(top);
        check_count("count_to_255", i, top.count, static_cast<uint8_t>(i));
    }
    tick(top);
    check_count("overflow_255_to_0", 256, top.count, 0);
    tick(top);
    check_count("post_overflow", 257, top.count, 1);

    // 4. Second synchronous reset check while counter is non-zero
    for (int i = 2; i <= 10; ++i) {
        tick(top);
        check_count("count_before_reset_2", i, top.count, static_cast<uint8_t>(i));
    }
    top.rst = 1;
    tick(top);
    check_count("reset_2", 0, top.count, 0);

    top.rst = 0;
    tick(top);
    check_count("post_reset_2", 1, top.count, 1);

    top.final();
    std::printf("PASS\n");
    return 0;
}
