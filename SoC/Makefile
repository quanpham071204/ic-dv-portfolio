CC ?= gcc
PYTHON ?= python3
RISCV_CC ?= riscv64-unknown-elf-gcc
VERILATOR ?= verilator

CFLAGS := -std=c99 -Wall -Wextra -Werror -O2
BUILD_DIR ?= build
HELLO_BUILD_DIR := $(BUILD_DIR)/hello
NNA_BUILD_DIR := $(BUILD_DIR)/nna
NNA_RTL := rtl/nna.sv rtl/nna_regs.sv rtl/nna_engine.sv
NNA_SEED ?= 1
NNA_RANDOM ?= 200
NNA_IMAGES ?= 20

# SoC (milestone M4): PicoRV32 + RAMs + APB bridge + UART + NNA
SOC_BUILD_DIR := $(BUILD_DIR)/soc
SOC_SRAM_BUILD_DIR := $(BUILD_DIR)/soc-sram
SOC_L2_BUILD_DIR := $(BUILD_DIR)/soc-l2
FW_L2_BUILD_DIR := $(BUILD_DIR)/fw-l2
SOC_L2_PARAMS := -GCPU_RAM_WORD_BITS=12 -GTENSOR_RAM_WORD_BITS=12 -GUSE_SRAM_MACROS=1
SOC_SRAM_RTL := rtl/soc/soc_sram_bank.sv sim/sram/sky130_sram_2kbyte_1rw1r_32x512_8.sv
FW_BUILD_DIR := $(BUILD_DIR)/fw
SOC_RTL := rtl/soc/soc_top.sv rtl/soc/soc_ram.sv rtl/soc/soc_tensor_mux.sv rtl/soc/soc_apb_bridge.sv rtl/soc/soc_uart_tx.sv
SOC_VLT := rtl/soc/soc_lint.vlt
PICORV32 := rtl/third_party/picorv32.v
MNIST_DATA ?= data/mnist
SOC_IMAGES ?= 1000
SOC_CIMAGES ?= 20
SOC_FIRST ?= 0
RISCV_PREFIX ?= riscv64-unknown-elf-
# Measurement conditions of SPEC section 10: -O2 -march=rv32im -mabi=ilp32.
FW_CFLAGS := -O2 -march=rv32im -mabi=ilp32 -ffreestanding -nostdlib -std=c99 -Wall -Wextra -Werror -Imodel -Ifw -I$(MNIST_DATA)
FW_L2_OBJS := $(FW_L2_BUILD_DIR)/start.o $(FW_L2_BUILD_DIR)/main.o
FW_OBJS := $(FW_BUILD_DIR)/start.o $(FW_BUILD_DIR)/main.o $(FW_BUILD_DIR)/nna_ref.o $(FW_BUILD_DIR)/mnist_fast.o

.PHONY: fw-l2 soc-build-l2 soc-test-l2 soc-mnist-l2 soc-synth-l2

.PHONY: all check model-test model-diff model-rv32 spec-check train mnist-check hello lint clean rtl-test rtl-mnist sram-test fw soc-build soc-test soc-mnist soc-build-sram soc-test-sram soc-mnist-sram soc-synth

all: check

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(BUILD_DIR)/test_nna_ref: model/test_nna_ref.c model/nna_ref.c model/nna_ref.h | $(BUILD_DIR)
	$(CC) $(CFLAGS) model/test_nna_ref.c model/nna_ref.c -o $(BUILD_DIR)/test_nna_ref

$(BUILD_DIR)/nna_cli: model/nna_cli.c model/nna_ref.c model/nna_ref.h | $(BUILD_DIR)
	$(CC) $(CFLAGS) model/nna_cli.c model/nna_ref.c -o $(BUILD_DIR)/nna_cli

$(BUILD_DIR)/nna_ref_rv32.o: model/nna_ref.c model/nna_ref.h | $(BUILD_DIR)
	$(RISCV_CC) -std=c99 -Wall -Wextra -Werror -march=rv32im -mabi=ilp32 -O2 -ffreestanding -nostdlib -c model/nna_ref.c -o $(BUILD_DIR)/nna_ref_rv32.o

$(BUILD_DIR)/mnist_host: model/mnist_host.c model/nna_ref.c model/nna_ref.h model/mnist_layout.h model/out/mnist_cfg.h | $(BUILD_DIR)
	$(CC) $(CFLAGS) model/mnist_host.c model/nna_ref.c -o $(BUILD_DIR)/mnist_host

model-test: $(BUILD_DIR)/test_nna_ref
	./$(BUILD_DIR)/test_nna_ref

model-diff: $(BUILD_DIR)/nna_cli
	$(PYTHON) model/random_diff.py --cli ./$(BUILD_DIR)/nna_cli --cases 300 --seed 1

model-rv32: $(BUILD_DIR)/nna_ref_rv32.o
	@undef="$$($(RISCV_PREFIX)nm -u $(BUILD_DIR)/nna_ref_rv32.o)" || { \
		echo "ERROR: $(RISCV_PREFIX)nm did not run; model-rv32 was not checked"; \
		exit 1; \
	}; \
	if [ -n "$$undef" ]; then \
		echo "ERROR: undefined symbols in $(BUILD_DIR)/nna_ref_rv32.o:"; \
		echo "$$undef"; \
		exit 1; \
	fi; \
	echo "PASS  model-rv32: 0 undefined symbols"

spec-check:
	$(PYTHON) tools/spec_check.py
	$(PYTHON) tools/exercise_check.py

train:
	$(PYTHON) model/train_mnist.py

mnist-check: $(BUILD_DIR)/mnist_host
	./$(BUILD_DIR)/mnist_host model/out/mnist_params.bin model/out/test_images.bin model/out/test_labels.bin model/out/ref_logits.bin

lint:
	$(VERILATOR) --lint-only -Wall sim/hello/hello_counter.sv
	$(VERILATOR) --lint-only -Wall --top-module nna $(NNA_RTL)
	$(VERILATOR) --lint-only -Wall --timescale 1ns/1ps --top-module soc_top $(SOC_VLT) $(SOC_RTL) $(SOC_SRAM_RTL) $(NNA_RTL) $(PICORV32)
	$(VERILATOR) --lint-only -Wall --timescale 1ns/1ps --top-module soc_top -GUSE_SRAM_MACROS=1 $(SOC_VLT) $(SOC_RTL) $(SOC_SRAM_RTL) $(NNA_RTL) $(PICORV32)
	$(VERILATOR) --lint-only -Wall --timescale 1ns/1ps --top-module soc_top $(SOC_L2_PARAMS) $(SOC_VLT) $(SOC_RTL) $(SOC_SRAM_RTL) $(NNA_RTL) $(PICORV32)

hello: | $(BUILD_DIR)
	$(VERILATOR) -Wall --cc --exe --build --Mdir $(HELLO_BUILD_DIR) sim/hello/hello_counter.sv $(CURDIR)/sim/hello/main.cpp
	./$(HELLO_BUILD_DIR)/Vhello_counter

$(NNA_BUILD_DIR)/Vnna: $(NNA_RTL) sim/nna/tb_nna.cpp model/nna_ref.c model/nna_ref.h | $(BUILD_DIR)
	$(VERILATOR) -Wall --cc --exe --build -O2 --top-module nna --Mdir $(NNA_BUILD_DIR) 		-CFLAGS "-I$(CURDIR)/model -O2" 		$(NNA_RTL) $(CURDIR)/sim/nna/tb_nna.cpp $(CURDIR)/model/nna_ref.c

rtl-test: $(NNA_BUILD_DIR)/Vnna
	./$(NNA_BUILD_DIR)/Vnna --seed $(NNA_SEED) --random $(NNA_RANDOM)

rtl-mnist: $(NNA_BUILD_DIR)/Vnna
	./$(NNA_BUILD_DIR)/Vnna --seed $(NNA_SEED) --random 0 --mnist model/out --images $(NNA_IMAGES)

# ---- M6 Level 2: RAM built from sky130 SRAM macros against soc_ram ----
SRAM_BUILD_DIR := $(BUILD_DIR)/sram
SRAM_SEED ?= 1
SRAM_CYCLES ?= 200000

$(SRAM_BUILD_DIR)/Vsram_bank_equiv: rtl/soc/soc_ram.sv rtl/soc/soc_sram_bank.sv sim/sram/sky130_sram_2kbyte_1rw1r_32x512_8.sv sim/sram/sram_bank_equiv.sv sim/sram/tb_sram_bank.cpp | $(BUILD_DIR)
	$(VERILATOR) -Wall --cc --exe --build -O2 --top-module sram_bank_equiv --Mdir $(SRAM_BUILD_DIR) \
		rtl/soc/soc_ram.sv rtl/soc/soc_sram_bank.sv sim/sram/sky130_sram_2kbyte_1rw1r_32x512_8.sv \
		sim/sram/sram_bank_equiv.sv $(CURDIR)/sim/sram/tb_sram_bank.cpp

sram-test: $(SRAM_BUILD_DIR)/Vsram_bank_equiv
	./$(SRAM_BUILD_DIR)/Vsram_bank_equiv --seed $(SRAM_SEED) --cycles $(SRAM_CYCLES)

# ---- firmware (RV32IM, no C library) ----
$(FW_BUILD_DIR):
	mkdir -p $(FW_BUILD_DIR)

$(FW_BUILD_DIR)/start.o: fw/start.S $(MNIST_DATA)/mnist_params.bin | $(FW_BUILD_DIR)
	$(RISCV_PREFIX)gcc -march=rv32im -mabi=ilp32 -DMNIST_PARAMS_BIN='"$(MNIST_DATA)/mnist_params.bin"' -c fw/start.S -o $@

$(FW_BUILD_DIR)/mnist_fast.o: fw/mnist_fast.c fw/mnist_fast.h model/mnist_layout.h $(MNIST_DATA)/mnist_cfg.h | $(FW_BUILD_DIR)
	$(RISCV_PREFIX)gcc $(FW_CFLAGS) -c fw/mnist_fast.c -o $@

$(FW_BUILD_DIR)/main.o: fw/main.c fw/soc.h fw/filters.h fw/mnist_fast.h model/nna_ref.h model/mnist_layout.h $(MNIST_DATA)/mnist_cfg.h | $(FW_BUILD_DIR)
	$(RISCV_PREFIX)gcc $(FW_CFLAGS) -c fw/main.c -o $@

$(FW_BUILD_DIR)/nna_ref.o: model/nna_ref.c model/nna_ref.h | $(FW_BUILD_DIR)
	$(RISCV_PREFIX)gcc $(FW_CFLAGS) -c model/nna_ref.c -o $@

$(FW_BUILD_DIR)/firmware.elf: $(FW_OBJS) fw/link.ld
	$(RISCV_PREFIX)ld -m elf32lriscv --no-warn-rwx-segments -T fw/link.ld -Map $(FW_BUILD_DIR)/firmware.map $(FW_OBJS) -o $@

$(FW_BUILD_DIR)/firmware.bin: $(FW_BUILD_DIR)/firmware.elf
	$(RISCV_PREFIX)objcopy -O binary $< $@
	$(RISCV_PREFIX)size $<

fw: $(FW_BUILD_DIR)/firmware.bin

# Level 2 firmware: NNA-only, with a separate image and a 2 KB stack reserve.
$(FW_L2_BUILD_DIR):
	mkdir -p $(FW_L2_BUILD_DIR)

$(FW_L2_BUILD_DIR)/start.o: fw/start.S $(MNIST_DATA)/mnist_params.bin | $(FW_L2_BUILD_DIR)
	$(RISCV_PREFIX)gcc -march=rv32im -mabi=ilp32 -DMNIST_PARAMS_BIN='"$(MNIST_DATA)/mnist_params.bin"' -c fw/start.S -o $@

$(FW_L2_BUILD_DIR)/main.o: fw/main.c fw/soc.h model/nna_ref.h model/mnist_layout.h $(MNIST_DATA)/mnist_cfg.h | $(FW_L2_BUILD_DIR)
	$(RISCV_PREFIX)gcc $(FW_CFLAGS) -DFW_L2 -DTENSOR_RAM_WORD_BITS=12 -c fw/main.c -o $@

$(FW_L2_BUILD_DIR)/firmware.elf: $(FW_L2_OBJS) fw/link-l2.ld
	$(RISCV_PREFIX)ld -m elf32lriscv --no-warn-rwx-segments -T fw/link-l2.ld -Map $(FW_L2_BUILD_DIR)/firmware.map $(FW_L2_OBJS) -o $@

$(FW_L2_BUILD_DIR)/firmware.bin: $(FW_L2_BUILD_DIR)/firmware.elf
	$(RISCV_PREFIX)objcopy -O binary $< $@
	$(RISCV_PREFIX)size $<

fw-l2: $(FW_L2_BUILD_DIR)/firmware.bin

# ---- whole-SoC simulation ----
$(SOC_BUILD_DIR)/Vsoc_top: Makefile $(SOC_SRAM_RTL) $(SOC_RTL) $(SOC_VLT) $(NNA_RTL) $(PICORV32) sim/soc/tb_soc.cpp sim/soc/ram_access.h fw/filters.h model/nna_ref.c model/nna_ref.h model/mnist_layout.h $(MNIST_DATA)/mnist_cfg.h | $(BUILD_DIR)
	$(VERILATOR) -Wall --timescale 1ns/1ps --cc --exe --build -O3 --top-module soc_top --Mdir $(SOC_BUILD_DIR) \
		-CFLAGS "-I$(CURDIR)/model -I$(CURDIR)/fw -I$(CURDIR)/$(MNIST_DATA) -O2" \
		$(SOC_VLT) $(SOC_RTL) $(SOC_SRAM_RTL) $(NNA_RTL) $(PICORV32) $(CURDIR)/sim/soc/tb_soc.cpp $(CURDIR)/model/nna_ref.c

# Elaborate the same top and bench with both RAMs implemented by SRAM macros.
$(SOC_SRAM_BUILD_DIR)/Vsoc_top: Makefile $(SOC_RTL) $(SOC_SRAM_RTL) $(SOC_VLT) $(NNA_RTL) $(PICORV32) sim/soc/tb_soc.cpp sim/soc/ram_access.h fw/filters.h model/nna_ref.c model/nna_ref.h model/mnist_layout.h $(MNIST_DATA)/mnist_cfg.h | $(BUILD_DIR)
	$(VERILATOR) -Wall --timescale 1ns/1ps --cc --exe --build -O3 --top-module soc_top -GUSE_SRAM_MACROS=1 --Mdir $(SOC_SRAM_BUILD_DIR) \
		-CFLAGS "-I$(CURDIR)/model -I$(CURDIR)/fw -I$(CURDIR)/$(MNIST_DATA) -O2" \
		$(SOC_VLT) $(SOC_RTL) $(SOC_SRAM_RTL) $(NNA_RTL) $(PICORV32) $(CURDIR)/sim/soc/tb_soc.cpp $(CURDIR)/model/nna_ref.c

# Plan B: eight 2 KB macros per RAM; never reuse the full-size build.
$(SOC_L2_BUILD_DIR)/Vsoc_top: Makefile $(SOC_RTL) $(SOC_SRAM_RTL) $(SOC_VLT) $(NNA_RTL) $(PICORV32) sim/soc/tb_soc.cpp sim/soc/ram_access.h fw/filters.h model/nna_ref.c model/nna_ref.h model/mnist_layout.h $(MNIST_DATA)/mnist_cfg.h | $(BUILD_DIR)
	$(VERILATOR) -Wall --timescale 1ns/1ps --cc --exe --build -O3 --top-module soc_top $(SOC_L2_PARAMS) --Mdir $(SOC_L2_BUILD_DIR) \
		-CFLAGS "-I$(CURDIR)/model -I$(CURDIR)/fw -I$(CURDIR)/$(MNIST_DATA) -O2" \
		$(SOC_VLT) $(SOC_RTL) $(SOC_SRAM_RTL) $(NNA_RTL) $(PICORV32) $(CURDIR)/sim/soc/tb_soc.cpp $(CURDIR)/model/nna_ref.c

soc-build-l2: $(SOC_L2_BUILD_DIR)/Vsoc_top $(FW_L2_BUILD_DIR)/firmware.bin

soc-test-l2: soc-build-l2
	./$(SOC_L2_BUILD_DIR)/Vsoc_top --l2 --fw $(FW_L2_BUILD_DIR)/firmware.bin --data $(MNIST_DATA) --images 2 --cimages 0

soc-mnist-l2: soc-build-l2
	./$(SOC_L2_BUILD_DIR)/Vsoc_top --l2 --fw $(FW_L2_BUILD_DIR)/firmware.bin --data $(MNIST_DATA) --first $(SOC_FIRST) --images $(SOC_IMAGES) --cimages 0 --quiet

soc-build-sram: $(SOC_SRAM_BUILD_DIR)/Vsoc_top $(FW_BUILD_DIR)/firmware.bin

soc-test-sram: soc-build-sram
	./$(SOC_SRAM_BUILD_DIR)/Vsoc_top --fw $(FW_BUILD_DIR)/firmware.bin --data $(MNIST_DATA) --images 2 --cimages 1

soc-mnist-sram: soc-build-sram
	./$(SOC_SRAM_BUILD_DIR)/Vsoc_top --fw $(FW_BUILD_DIR)/firmware.bin --data $(MNIST_DATA) --first $(SOC_FIRST) --images $(SOC_IMAGES) --cimages $(SOC_CIMAGES) --quiet

soc-build: $(SOC_BUILD_DIR)/Vsoc_top $(FW_BUILD_DIR)/firmware.bin

# Smoke test: boot, UART, bus self-tests, 2 images (1 of them also in plain C).
soc-test: soc-build
	./$(SOC_BUILD_DIR)/Vsoc_top --fw $(FW_BUILD_DIR)/firmware.bin --data $(MNIST_DATA) --images 2 --cimages 1

# Criterion 6: SOC_IMAGES images through the NNA, the first SOC_CIMAGES also in plain C.
soc-mnist: soc-build
	./$(SOC_BUILD_DIR)/Vsoc_top --fw $(FW_BUILD_DIR)/firmware.bin --data $(MNIST_DATA) --first $(SOC_FIRST) --images $(SOC_IMAGES) --cimages $(SOC_CIMAGES) --quiet

# Synthesis smoke test of the whole SoC (generic gates, RAMs kept as memories).
soc-synth: | $(BUILD_DIR)
	yosys -q -l $(BUILD_DIR)/soc_synth.log tools/soc_synth.ys
	@sed -n '/=== soc_top ===/,/End of script/p' $(BUILD_DIR)/soc_synth.log
	@echo "PASS  soc-synth: check -assert passed, log in $(BUILD_DIR)/soc_synth.log"

# Synthesis smoke test of the whole SoC in Level 2 configuration (16 KB + 16 KB SRAM macros as blackboxes).
soc-synth-l2: | $(BUILD_DIR)
	yosys -q -l $(BUILD_DIR)/soc_synth_l2.log tools/soc_synth_l2.ys
	@sed -n '/=== soc_top ===/,/End of script/p' $(BUILD_DIR)/soc_synth_l2.log
	@echo "PASS  soc-synth-l2: check -assert passed, log in $(BUILD_DIR)/soc_synth_l2.log"

check: model-test model-diff model-rv32 spec-check

clean:
	rm -rf $(BUILD_DIR)
