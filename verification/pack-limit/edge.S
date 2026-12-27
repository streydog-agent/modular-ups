/* U98300 feasibility build only. Every PC2 rising edge. No call to arm,
 * heartbeat or test lines, including the invalid pulse path.
 * GPIOR0 count, GPIOR1 number of completed samples, GPIOR2 latched fault.
 * TCB0.CCMPL read clears CAPT. TCB1 is free-running. A separate frame
 * timeout is necessary when the next edge never arrives. */
#include <avr/io.h>
.section .text
.global TCB0_INT_vect
.type TCB0_INT_vect, @function
TCB0_INT_vect:
    push r24
    in   r24, _SFR_IO_ADDR(SREG)
    push r24
    lds  r24, TCB0_CCMPL
    cpi  r24, 93
    brlo .Lbad
    cpi  r24, 108
    brsh .Lbad
    lds  r24, TCB0_CCMPH
    tst  r24
    brne .Lbad
    in   r24, _SFR_IO_ADDR(GPIOR0)
    inc  r24
    cpi  r24, 45
    brne .Lcount
    lds  r24, TCA0_SINGLE_CNTL
    sts  highs,r24
    lds  r24, TCA0_SINGLE_CNTH
    sts  highs+1,r24
    lds  r24, TCB1_CNTL
    sts  elapsed,r24
    lds  r24, TCB1_CNTH
    sts  elapsed+1,r24
    in   r24, _SFR_IO_ADDR(GPIOR1)
    inc  r24
    out  _SFR_IO_ADDR(GPIOR1),r24
    clr  r24
.Lcount:
    out  _SFR_IO_ADDR(GPIOR0),r24
.Ldone:
    pop  r24
    out  _SFR_IO_ADDR(SREG),r24
    pop  r24
    reti
.Lbad:
    cbi  _SFR_IO_ADDR(VPORTB_OUT),0
    sbi  _SFR_IO_ADDR(GPIOR2),0
    rjmp .Ldone
.size TCB0_INT_vect,.-TCB0_INT_vect
