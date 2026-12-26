/* STM32G474RET6, category 3. Use only the first 32 KiB of SRAM1.
   No .data startup dependency or C library initialization. */
ENTRY(reset)
MEMORY
{
  FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 512K
  SRAM1 (rw) : ORIGIN = 0x20000000, LENGTH = 32K
}
_stack = ORIGIN(SRAM1) + LENGTH(SRAM1);
SECTIONS
{
  .vectors : { KEEP(*(.vectors)) } > FLASH
  ASSERT(SIZEOF(.vectors) == 512, "128 vector words required")
  .descriptor : { KEEP(*(.descriptor)) } > FLASH
  .text : { *(.text*) *(.rodata*) } > FLASH
  .ARM.exidx : { *(.ARM.exidx*) } > FLASH
  .trailer : {
    . = ALIGN(8);
    LONG(0x31444e45)
    _crc = .;
    LONG(0)
  } > FLASH
  .mail (NOLOAD) : { KEEP(*(.mail)) } > SRAM1
  .forbidden : { *(.data*) *(.bss*) *(COMMON) } > SRAM1
  ASSERT(SIZEOF(.forbidden) == 0, "unexpected runtime storage")
  /DISCARD/ : { *(.comment) *(.note*) }
}
