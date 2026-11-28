// Reuse the independently checked APB/memory driver and golden comparisons.
// Build against run-14's mapped netlist, not the behavioral RTL.
#define NNA_BENCH_LIBRARY
#include "../nna/tb_nna.cpp"
#include <verilated_saif_c.h>

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    if (argc != 3) {
        std::cerr << "usage: Vnna MNIST_DIR OUTPUT.saif\n";
        return 2;
    }
    try {
        Verilated::traceEverOn(true);
        Totals totals;
        Bench bench(1, totals);
        bench.power_inputs = true;
        VerilatedSaifC trace;
        bench.dut.trace(&trace, 99);
        trace.open(argv[2]);
        // First sample starts after reset; no unrelated directed/random tests.
        // Exactly one three-layer inference, including its APB configuration.
        uint64_t ticks = 0;
        bench.sample_activity = [&]() { trace.dump(ticks); ticks += 10000; };
        Options opts;
        opts.mnist = argv[1]; opts.images = 1;
        const auto start = totals.cycles;
        const auto result = test_mnist(bench, opts, 1000, "_1000");
        const auto expected = load_file(std::string(argv[1]) + "/ref_logits_1000.bin", 10000);
        require(std::equal(expected.begin(), expected.begin()+10,
                           bench.memory.begin()+0x2400), "logits differ from exported reference");
        bench.sample_activity = {};
        // Close on the next falling edge so DURATION covers full 20 ns cycles.
        bench.dut.clk = 0;
        bench.dut.eval();
        trace.dump(ticks);
        trace.close();
        std::cout << "PASS mapped-netlist MNIST: " << result << "\n"
                  << "window_cycles=" << totals.cycles-start
                  << " clock_period_ns=20 sample_interval_ps=10000\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "FAIL mapped-netlist MNIST: " << e.what() << "\n";
        return 1;
    }
}
