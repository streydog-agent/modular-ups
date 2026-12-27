/* ATtiny1627-MUR pin and timing feasibility target for the #78 review only.
 * This program is not authorized for programming. No fuse image, bootloader,
 * UPDI connection, re-arm command, interrupt-driven keepalive or test override.
 * Preconditions for further review are in README.md. */
#include <avr/io.h>
#include <avr/cpufunc.h>
#include <avr/wdt.h>
#include "sequence.h"
#include "mux.h"
#include "acquisition.h"

static void stop(void);

#define TICK PIN3_bm
#define ARM PIN4_bm
#define FIRE PIN5_bm

/* Keep the 470 kΩ samplers at about 51 us even with CLK_ADC at 5 MHz.
 * Each result must follow one new conversion, not a retained ready bit.
 * The last SAMPLE and RESULT are both consumed. A burst overwrites the
 * constituent SAMPLE register by design, never the accumulated RESULT. */
static inline __attribute__((always_inline)) int16_t read_adc(uint8_t mux, bool diff, bool reverse, uint8_t n, uint8_t span)
{
    uint8_t number = n == 8 ? ADC_SAMPNUM_ACC8_gc :
                     n == 4 ? ADC_SAMPNUM_ACC4_gc : 0;
    uint8_t mode = n == 1 ? ADC_MODE_SINGLE_12BIT_gc : ADC_MODE_BURST_gc;
    if (diff) mode |= ADC_DIFF_bm;
    if (ADC0.INTFLAGS || (ADC0.COMMAND & ADC_START_gm)) stop();
    ADC0.CTRLE = span;
    ADC0.CTRLF = number;
    if (!select_direction(mux, diff, reverse) || ADC0.CTRLE != span ||
        ADC0.CTRLF != number) stop();
    uint16_t begin = TCB1.CNT;
    ADC0.COMMAND = mode | ADC_START_IMMEDIATE_gc;
    while (!(ADC0.INTFLAGS & ADC_RESRDY_bm)) {
        if (TCB0.INTFLAGS & TCB_CAPT_bm) stop();
    }
    uint16_t clocks = TCB1.CNT - begin;
    uint8_t flags = ADC0.INTFLAGS;
    int16_t last = (int16_t)ADC0.SAMPLE;
    int32_t result = (int32_t)ADC0.RESULT;
    if (n != 1) ADC0.INTFLAGS = ADC_SAMPOVR_bm;
    if (ADC0.INTFLAGS || !fresh_result(n,diff,flags,ADC0.COMMAND,last,result) ||
        !elapsed_ok(clocks,span,diff,n)) stop();
    return (int16_t)result;
}

static int16_t adc(uint8_t mux, bool diff)
{
    return read_adc(mux,diff,false,1,mux >= 6 && mux <= 9 ? 255 : 40);
}

static int16_t current(uint8_t mux, uint16_t inv, uint8_t phase)
{
    uint8_t n = mux == 1 ? 4 : 8;
    uint8_t span = 12 + (phase & 3u);
    int16_t forward = read_adc(mux,true,false,n,span);
    int16_t reverse = read_adc(mux,true,true,n,span);
    int16_t ma;
    if (!chopped(forward,reverse,n,inv,&ma)) stop();
    return ma;
}

static bool window(int16_t v, int16_t target, int16_t margin)
{
    return v >= target - margin && v <= target + margin;
}

static bool code_ok(uint8_t mux, uint16_t ref, int16_t target)
{
    int32_t delta = adc(mux, false) * 3000L - (int32_t)target * ref;
    return delta < (int32_t)ref * 75 && delta > -(int32_t)ref * 75;
}

static sample acquire(mode state, uint8_t phase)
{
    sample s = {0};
    uint8_t pb = PORTB.IN, pc = PORTC.IN;
    s.arm = pb & PIN7_bm;
    s.hp = pb & PIN6_bm;
    s.hn = pb & PIN3_bm;
    s.press = pb & PIN0_bm;
    s.post = pc & PIN0_bm;
    s.live = pc & PIN1_bm;
    s.zero = pc & PIN2_bm;
    uint16_t ref = adc(6,false);
    uint16_t inv = reciprocal(ref);
    if (!inv) return s;
    /* Two independent 137.2:1 dividers. Compare with internal ground via
     * PGA x16. 137.2 * (4096/2048) * 3000 / 16 = 51450. */
    int16_t cell = adc(4,true), forward = adc(5,true), post;
    int16_t reverse = read_adc(5,true,true,1,40);
    if (cell <= 0 || cell >= 2047 || !restored(forward,reverse,&post)) return s;
    s.cell_mv = cell_voltage(cell,inv);
    s.post_dead = post < 10;
    s.post_live = window(post,cell,cell/16);
    int16_t id = adc(10,false);
    bool high = window(id,2731,145) || window(id,1365,130);
    if (!high && !window(id,595,72)) return s;
    /* Read back one independent hardware threshold per tick. The reference,
     * key, post and both currents stay at 1 kHz. No last-good substitution. */
    switch (phase & 3u) {
    case 0: if (!code_ok(7,ref,high ? 2833 : 2408)) return s; break;
    case 1: if (!code_ok(8,ref,high ? 2080 : 1079)) return s; break;
    case 2: if (!code_ok(9,ref,high ? 2727 : 1357)) return s; break;
    case 3: if (!code_ok(3,ref,1500)) return s; break;
    }
    if (s.cell_mv < (high ? 22000U : 11000U) ||
        s.cell_mv > (high ? 31000U : 15800U)) return s;
    s.key = high ? (id > 2000 ? H_HEAD : H_REMOTE) : L_REMOTE;
    /* ADC single ended is 4096 / VDD, differential is 2048 / VDD.
     * Normalize the two narrow zero channels to the sampled 3 V reference.
     * Wide COLD reading is only a challenge, never an overcurrent decision. */
    if (state <= ISSUE)
        s.total_ma = current(1,inv,phase);
    else {
        int32_t total = wide(adc(1,false),ref,inv,30000);
        if (total > INT16_MAX) stop();
        s.total_ma = (int16_t)total;
    }
    if (state == COLD)
        s.cold_ma = wide(adc(2,false),ref,inv,12000);
    else
        s.cold_ma = current(2,inv,phase);
    return s;
}

static void stop(void)
{
    PORTC.OUTCLR = ARM | FIRE | TICK;
    USART0.CTRLB = 0;
    PORTB.OUTCLR = PIN2_bm;
    for (;;) wdt_reset();
}

int main(void)
{
    PORTC.OUTCLR = TICK | ARM | FIRE;
    PORTC.DIRSET = TICK | ARM | FIRE;
    PORTB.DIRSET = PIN2_bm;
    uint8_t reset = RSTCTRL.RSTFR;
    RSTCTRL.RSTFR = reset;
    if (reset != RSTCTRL_PORF_bm || (FUSE.OSCCFG & FUSE_FREQSEL_gm) != FREQSEL_20MHZ_gc)
        stop();

    /* Table 33-12 allows ±3.5% at 5 V. Eleven clocks cover the ADC's
     * minimum 1 us through 10.35 MHz. No role in bridge timekeeping. */
    _PROTECTED_WRITE(CLKCTRL.MCLKCTRLB, CLKCTRL_PEN_bm | CLKCTRL_PDIV_2X_gc);
    ADC0.CTRLA = ADC_ENABLE_bm | ADC_LOWLAT_bm;
    ADC0.CTRLB = ADC_PRESC_DIV2_gc;
    ADC0.CTRLC = (11 << ADC_TIMEBASE_gp) | ADC_REFSEL_VDD_gc;
    ADC0.PGACTRL = ADC_PGAEN_bm | ADC_GAIN_16X_gc | ADC_ADCPGASAMPDUR_20CLK_gc;
    /* Analog pads with digital receivers disabled, PA0 remains UPDI. */
    PORTA.PIN1CTRL = PORTA.PIN2CTRL = PORTA.PIN3CTRL = PORTA.PIN4CTRL =
        PORTA.PIN5CTRL = PORTA.PIN6CTRL = PORTA.PIN7CTRL = PORT_ISC_INPUT_DISABLE_gc;
    PORTB.PIN1CTRL = PORTB.PIN4CTRL = PORTB.PIN5CTRL = PORT_ISC_INPUT_DISABLE_gc;
    USART0.BAUD = 1042; /* 4*10 MHz / 38400, 8N1 on PB2 */
    USART0.CTRLC = USART_CHSIZE_8BIT_gc;
    USART0.CTRLB = USART_TXEN_bm;
    TCB1.CCMP = UINT16_MAX;
    TCB1.CTRLB = TCB_CNTMODE_INT_gc;
    TCB1.CTRLA = TCB_ENABLE_bm;
    TCB0.CCMP = S4_PERIOD - 1;
    TCB0.CTRLB = TCB_CNTMODE_INT_gc;
    guard g = {0};
    uint8_t index = 0, pos = 0, packet[7] = {0};
    uint16_t previous = TCB1.CNT;
    uint8_t phase = 0;
    TCB0.CTRLA = TCB_ENABLE_bm;
    for (;;) {
        while (!(TCB0.INTFLAGS & TCB_CAPT_bm)) {}
        TCB0.INTFLAGS = TCB_CAPT_bm;
        uint16_t tick = TCB1.CNT;
        if (!poll_ok(previous,tick) || TCB0.CCMP != S4_PERIOD-1 ||
            ADC0.CTRLA != (ADC_ENABLE_bm | ADC_LOWLAT_bm) ||
            ADC0.CTRLB != ADC_PRESC_DIV2_gc ||
            ADC0.CTRLC != ((11 << ADC_TIMEBASE_gp) | ADC_REFSEL_VDD_gc) ||
            ADC0.PGACTRL != (ADC_PGAEN_bm | ADC_GAIN_16X_gc | ADC_ADCPGASAMPDUR_20CLK_gc))
            stop();
        previous = tick;
        sample s = acquire(g.state,phase++);
        /* Require 8 whole sweeps before leaving INIT. This covers each
         * rotating code after the analogue warm-up, with a stable key. */
        if (g.state == INIT && g.age >= 468) {
            if (!s.key || (g.key && g.key != s.key)) stop();
            g.key = s.key;
        }
        step(&g,s);
        if (g.state == LOCK) stop();
        if (pos == 0) frame(packet,&g,index++);
        if (!(USART0.STATUS & USART_DREIF_bm)) stop();
        uint8_t drive = (g.arm_edge ? ARM : 0) | (g.fire_edge ? FIRE : 0) |
                        (g.pilot ? TICK : 0);
        /* Commit at a fixed phase only after all checks including the CRC.
         * TCB0 and the external edge timers still supervise a stopped TCB1. */
        if ((uint16_t)(TCB1.CNT-tick) >= S4_LATE) stop();
        while ((uint16_t)(TCB1.CNT-tick) < S4_LATE) {
            if (TCB0.INTFLAGS & TCB_CAPT_bm) stop();
        }
        if (TCB0.INTFLAGS & TCB_CAPT_bm) stop();
        PORTC.OUT = drive;
        USART0.TXDATAL = packet[pos];
        if (++pos == 7) pos = 0;
        if (TCB0.INTFLAGS & TCB_CAPT_bm) stop();
        wdt_reset();
    }
}
