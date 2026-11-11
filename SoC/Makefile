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

.PHONY: all check model-test model-diff model-rv32 spec-check train mnist-check hello lint clean rtl-test rtl-mnist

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
	@undef="$$(riscv64-unknown-elf-nm -u $(BUILD_DIR)/nna_ref_rv32.o)"; \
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

hello: | $(BUILD_DIR)
	$(VERILATOR) -Wall --cc --exe --build --Mdir $(HELLO_BUILD_DIR) sim/hello/hello_counter.sv $(CURDIR)/sim/hello/main.cpp
	./$(HELLO_BUILD_DIR)/Vhello_counter

$(NNA_BUILD_DIR)/Vnna: $(NNA_RTL) sim/nna/tb_nna.cpp model/nna_ref.c model/nna_ref.h | $(BUILD_DIR)
	$(VERILATOR) -Wall --cc --exe --build -O2 --top-module nna --Mdir $(NNA_BUILD_DIR) 		-CFLAGS "-I$(CURDIR)/model -O2" 		$(NNA_RTL) $(CURDIR)/sim/nna/tb_nna.cpp $(CURDIR)/model/nna_ref.c

rtl-test: $(NNA_BUILD_DIR)/Vnna
	./$(NNA_BUILD_DIR)/Vnna --seed $(NNA_SEED) --random $(NNA_RANDOM)

rtl-mnist: $(NNA_BUILD_DIR)/Vnna
	./$(NNA_BUILD_DIR)/Vnna --seed $(NNA_SEED) --random 0 --mnist model/out --images $(NNA_IMAGES)

check: model-test model-diff model-rv32 spec-check

clean:
	rm -rf $(BUILD_DIR)
