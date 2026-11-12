/* Reset and interrupt entry for PicoRV32 (PROGADDR_RESET = 0x0,
 * PROGADDR_IRQ = 0x10).
 *
 * PicoRV32 does not implement the standard RISC-V interrupt CSRs. It has four
 * extra registers q0..q3 and a few custom instructions on opcode 0001011:
 *   q0 = return address, q1 = bit mask of the interrupts being handled,
 *   q2, q3 = scratch. They are emitted with .word because the assembler does
 *   not know them.
 */
#define CUSTOM0 0x0b
#define R_INSN(f7, rs2, rs1, f3, rd) \
    .word (((f7) << 25) | ((rs2) << 20) | ((rs1) << 15) | ((f3) << 12) | ((rd) << 7) | CUSTOM0)
/* register numbers: t0 = x5, t1 = x6, a0 = x10; q0..q3 = 0..3 */
#define GETQ(rd, qs)     R_INSN(0x00, 0, qs, 4, rd)
#define SETQ(qd, rs)     R_INSN(0x01, 0, rs, 2, qd)
#define RETIRQ           R_INSN(0x02, 0, 0, 0, 0)
#define MASKIRQ(rd, rs)  R_INSN(0x03, 0, rs, 6, rd)

    .section .init, "ax"
    .globl _start
_start:
    j   reset

    .balign 16
/* 0x10: interrupt entry. Only the NNA interrupt (irq[3]) is ever unmasked.
 * The handler records which interrupt came, clears STATUS.done in the NNA
 * (write 1 to clear), which lowers the level-sensitive request, and counts. */
irq_entry:
    SETQ(2, 5)                  /* q2 = t0 */
    SETQ(3, 6)                  /* q3 = t1 */
    GETQ(5, 1)                  /* t0 = q1 (pending mask) */
    lui  t1, %hi(irq_pending)
    sw   t0, %lo(irq_pending)(t1)
    lui  t0, 0x40000            /* NNA base */
    li   t1, 2
    sw   t1, 4(t0)              /* STATUS = done (W1C) */
    lui  t1, %hi(irq_count)
    lw   t0, %lo(irq_count)(t1)
    addi t0, t0, 1
    sw   t0, %lo(irq_count)(t1)
    GETQ(5, 2)                  /* restore t0 */
    GETQ(6, 3)                  /* restore t1 */
    RETIRQ

reset:
    la   sp, _stack_top
    la   t0, _bss_start
    la   t1, _bss_end
1:  bgeu t0, t1, 2f
    sw   zero, 0(t0)
    addi t0, t0, 4
    j    1b
2:  call main
3:  j    3b

/* uint32_t rdcycle32(void): low 32 bits of the cycle counter.
 * 0xC0002573 is "rdcycle a0" (csrrs a0, cycle, x0); written as a word so the
 * file builds with plain -march=rv32im (no zicsr). */
    .section .text
    .globl rdcycle32
rdcycle32:
    .word 0xC0002573
    ret

/* uint32_t irq_setmask(uint32_t mask): 1 bits are masked (disabled).
 * Returns the previous mask. After reset every interrupt is masked. */
    .globl irq_setmask
irq_setmask:
    MASKIRQ(10, 10)
    ret

/* MNIST weights and biases, laid out exactly like the tensor RAM image
 * (model/mnist_layout.h, offsets 0x0000..0x1507). */
    .section .rodata
    .balign 4
    .globl mnist_params
mnist_params:
    .incbin MNIST_PARAMS_BIN
    .globl mnist_params_end
mnist_params_end:
