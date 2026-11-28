#ifndef SOC_H
#define SOC_H

#include <stdint.h>

/* Address map, SPEC section 4. */
#define TENSOR_BASE 0x10000000u
#define NNA_BASE    0x40000000u
#define UART_BASE   0x40001000u

#define REG32(a) (*(volatile uint32_t *)(a))

#define NNA_CTRL    REG32(NNA_BASE + 0x00u)
#define NNA_STATUS  REG32(NNA_BASE + 0x04u)
#define NNA_SRC     REG32(NNA_BASE + 0x08u)
#define NNA_WGT     REG32(NNA_BASE + 0x0Cu)
#define NNA_BIAS    REG32(NNA_BASE + 0x10u)
#define NNA_DST     REG32(NNA_BASE + 0x14u)
#define NNA_DIM     REG32(NNA_BASE + 0x18u)
#define NNA_CHAN    REG32(NNA_BASE + 0x1Cu)
#define NNA_CFG     REG32(NNA_BASE + 0x20u)
#define NNA_CYCLES  REG32(NNA_BASE + 0x24u)

#define NNA_CTRL_START  1u
#define NNA_CTRL_SRST   2u
#define NNA_CTRL_IRQEN  4u
#define NNA_ST_BUSY     1u
#define NNA_ST_DONE     2u
#define NNA_ST_ERROR    4u

#define UART_TXDATA REG32(UART_BASE + 0x00u)
#define UART_STATUS REG32(UART_BASE + 0x04u)
#define UART_CLKDIV REG32(UART_BASE + 0x08u)

/* Test-bench control block in the tensor RAM (simulation facility, SPEC
 * section 4: the test bench may load the tensor RAM directly). */
#ifndef TENSOR_RAM_WORD_BITS
#define TENSOR_RAM_WORD_BITS 14u
#endif
#define TENSOR_RAM_BYTES (1u << (TENSOR_RAM_WORD_BITS + 2u))
#define TBC_BASE    (TENSOR_BASE + TENSOR_RAM_BYTES - 0x100u)
#define TBC_MAGIC   REG32(TBC_BASE + 0x0u)   /* 0x4E4E4131 when a bench is present */
#define TBC_IMAGES  REG32(TBC_BASE + 0x4u)   /* images to run through the NNA */
#define TBC_CIMAGES REG32(TBC_BASE + 0x8u)   /* first images also run in plain C */
#define TBC_SEQ     REG32(TBC_BASE + 0xCu)   /* index + 1 of the image now loaded */
#define TBC_MAGIC_VALUE 0x4E4E4131u

/* Extra tensor RAM regions used by the firmware (offsets from TENSOR_BASE).
 * 0x0000..0x2409 is the MNIST layout of model/mnist_layout.h. */
#define OFF_C_FM1   0x3000u   /* plain-C run, layer 1 output (1352 bytes) */
#define OFF_C_FM2   0x3800u   /* plain-C run, layer 2 output (400 bytes)  */
#define OFF_C_OUT   0x3A00u   /* plain-C run, logits (10 bytes)           */
#define OFF_F_FM1   0x6000u   /* hand-optimised C run, layer 1 output    */
#define OFF_F_FM2   0x6800u   /* hand-optimised C run, layer 2 output    */
#define OFF_F_OUT   0x6A00u   /* hand-optimised C run, logits            */
#define OFF_SCRATCH 0x8000u   /* self-test scratch words                  */

uint32_t rdcycle32(void);
uint32_t irq_setmask(uint32_t mask);

extern volatile uint32_t irq_count;
extern volatile uint32_t irq_pending;
extern const uint8_t mnist_params[];
extern const uint8_t mnist_params_end[];

#endif /* SOC_H */
