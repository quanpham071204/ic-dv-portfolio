# NNA self-checking Verilator bench

Build from the repository root, replacing <abs> with its absolute path:

verilator -Wall --cc --exe --build -O2 --top-module nna --Mdir build/nna -CFLAGS "-I<abs>/model -O2" rtl/nna.sv rtl/nna_regs.sv rtl/nna_engine.sv <abs>/sim/nna/tb_nna.cpp <abs>/model/nna_ref.c

Run:
./build/nna/Vnna
./build/nna/Vnna --seed 123 --random 500
./build/nna/Vnna --seed 1 --mnist DIR --images 20

Defaults: seed 1, 200 random cases, 20 MNIST images.
MNIST runs only when --mnist is supplied; images must be in 1..10000.
DIR must contain the three binary files with the exact specified sizes.

Test groups:
- regs: ten reset values, register masks, pulse/read-only fields,
  ignored PSTRB/PPROT, and unmapped reads/writes.
- directed: all kernels and ReLU/pool combinations, odd pooling sizes,
  FC, channel/spatial limits, rounding, signed outputs, saturation,
  wide accumulation, shifts 0/1/31, and waits 0/3.
- illegal: every listed legality condition and each address field's
  alignment/range failures, then successful legal recovery.
- busy_rules: ignored configuration/start writes, mutable irq_en,
  retained previous CYCLES, sticky flags, W1C, and start clearing flags.
- soft_reset: five busy abort points, including a guaranteed stalled
  request; preserved state, replay, idle reset, and reset-over-start.
- irq: disabled/enabled completion, enable changes, and done clearing.
- back_to_back: three layers consuming their predecessors' outputs.
- random: disjoint random placements, mixed biases, variable waits,
  every tenth case illegal, and expected saturation counts.
- mnist: three model-checked layers per image, signed-logit accuracy,
  and summed CYCLES for the first image.

Every completed layer compares all 65536 bytes against the C model.
Every cycle checks the external APB/memory/IRQ protocol.
Group reports aggregate reads, byte writes, waits, and busy cycles.
A failed group stops at its first mismatch; later groups still run.
CONFIG reports the seed, case identifier, and complete layer configuration.
RESULT cycles counts all simulated cycles; layers_run counts accepted starts,
including intentional illegal starts and aborted runs. Exit status is 0/1.
