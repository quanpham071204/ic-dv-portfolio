/* One memory: the 32 KB CPU RAM at address 0 holds code, constants, data and
 * the stack (SPEC section 4). The test bench loads the whole image, so .data
 * needs no copy at start; only .bss is cleared by start.S. */
OUTPUT_ARCH(riscv)
ENTRY(_start)

MEMORY
{
    ram (rwx) : ORIGIN = 0x00000000, LENGTH = 0x8000
}

_stack_top   = ORIGIN(ram) + LENGTH(ram);
_stack_bytes = 0x800;                      /* 2 KB reserved, checked below */
_probe_hi    = _stack_top - _stack_bytes - 4;   /* free word used by the CPU RAM self-test */
_probe_lo    = _probe_hi - 0x4000;              /* same address with bit 14 cleared (read only) */

SECTIONS
{
    .text : {
        KEEP(*(.init))
        *(.text .text.*)
    } > ram

    .rodata : ALIGN(4) {
        *(.rodata .rodata.* .srodata .srodata.*)
    } > ram

    .data : ALIGN(4) {
        *(.data .data.* .sdata .sdata.*)
    } > ram

    .bss (NOLOAD) : ALIGN(4) {
        _bss_start = .;
        *(.bss .bss.* .sbss .sbss.* COMMON)
        . = ALIGN(4);
        _bss_end = .;
    } > ram

    ASSERT(_bss_end <= _probe_hi, "firmware image reaches the CPU RAM self-test word")
    ASSERT(_bss_end + _stack_bytes <= _stack_top, "firmware image leaves less than 2 KB of stack")

    /DISCARD/ : { *(.comment) *(.riscv.attributes) *(.note.*) *(.eh_frame) }
}
