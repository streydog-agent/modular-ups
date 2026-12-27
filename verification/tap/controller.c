/* ATtiny1627-MUR pin and timing feasibility target for the #78 review only.
 * This program is not authorized for programming. No fuse image, bootloader,
 * UPDI connection, re-arm command, interrupt-driven keepalive or test override.
 * Preconditions for further review are in README.md. */
#include <avr/io.h>
#include <avr/cpufunc.h>
#include <avr/wdt.h>
#include "sequence.h"
#include "mux.h"

static void stop(void);

#define TICK PIN3_bm
#define ARM PIN4_bm
#define FIRE PIN5_bm

/* Waits cannot refresh the hardware timer. A conversion stall drops permission. */
static int16_t adc(uint8_t mux, bool diff)
{
    if (!select_path(mux,diff)) stop();
    ADC0.CTRLE = (mux >= 4 && mux <= 9) ? 128 : 32;
    ADC0.INTFLAGS = ADC_RESRDY_bm;
    ADC0.COMMAND = ADC_MODE_SINGLE_12BIT_gc | ADC_START_IMMEDIATE_gc |
                   (diff ? ADC_DIFF_bm : 0);
    while (!(ADC0.INTFLAGS & ADC_RESRDY_bm)) {}
    return (int16_t)ADC0.RESULT;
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

static sample acquire(mode state)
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
    if (!window(ref,2458,105)) return s;
    /* Two independent 137.2:1 dividers. Compare with internal ground via
     * PGA x16. 137.2 * (4096/2048) * 3000 / 16 = 51450. */
    int16_t cell = adc(4,true), post = adc(5,true);
    if (cell <= 0 || cell >= 2047 || post < -5 || post >= 2047) return s;
    s.cell_mv = cell * 51450UL / ref;
    s.post_dead = post < 16;
    s.post_live = window(post,cell,cell/16);
    int16_t id = adc(10,false);
    bool high = window(id,2731,145) || window(id,1365,130);
    if ((!high && !window(id,595,72)) ||
        !code_ok(7,ref,high ? 2833 : 2408) ||
        !code_ok(8,ref,high ? 2080 : 1079) ||
        !code_ok(9,ref,high ? 2727 : 1357) ||
        !code_ok(3,ref,1500)) return s;
    if (s.cell_mv < (high ? 22000U : 11000U) ||
        s.cell_mv > (high ? 31000U : 15800U)) return s;
    s.key = high ? (id > 2000 ? H_HEAD : H_REMOTE) : L_REMOTE;
    /* ADC single ended is 4096 / VDD, differential is 2048 / VDD.
     * Normalize the two narrow zero channels to the sampled 3 V reference.
     * Wide COLD reading is only a challenge, never an overcurrent decision. */
    if (state <= ISSUE)
        s.total_ma = ((int32_t)adc(1,true) * 3750) / ref;
    else {
        int32_t wide = ((int32_t)adc(1,false) - ref/2) * 30000L / ref;
        s.total_ma = (wide > INT16_MAX) ? INT16_MAX : (int16_t)wide;
    }
    if (state == COLD)
        s.cold_ma = (int32_t)(adc(2,false) - (int16_t)(ref/2)) * 12000 / ref;
    else
        s.cold_ma = (int32_t)adc(2,true) * 1500 / ref;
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
    ADC0.CTRLB = ADC_PRESC_DIV4_gc;
    ADC0.CTRLC = (11 << ADC_TIMEBASE_gp) | ADC_REFSEL_VDD_gc;
    ADC0.PGACTRL = ADC_PGAEN_bm | ADC_GAIN_16X_gc | ADC_ADCPGASAMPDUR_20CLK_gc;
    /* Analog pads with digital receivers disabled, PA0 remains UPDI. */
    PORTA.PIN1CTRL = PORTA.PIN2CTRL = PORTA.PIN3CTRL = PORTA.PIN4CTRL =
        PORTA.PIN5CTRL = PORTA.PIN6CTRL = PORTA.PIN7CTRL = PORT_ISC_INPUT_DISABLE_gc;
    PORTB.PIN1CTRL = PORTB.PIN4CTRL = PORTB.PIN5CTRL = PORT_ISC_INPUT_DISABLE_gc;
    USART0.BAUD = 1042; /* 4*10 MHz / 38400, 8N1 on PB2 */
    USART0.CTRLC = USART_CHSIZE_8BIT_gc;
    USART0.CTRLB = USART_TXEN_bm;
    TCB0.CCMP = 9999;
    TCB0.CTRLB = TCB_CNTMODE_INT_gc;
    TCB0.CTRLA = TCB_ENABLE_bm;

    guard g = {0};
    uint8_t index = 0, pos = 0, packet[7] = {0};
    for (;;) {
        while (!(TCB0.INTFLAGS & TCB_CAPT_bm)) {}
        TCB0.INTFLAGS = TCB_CAPT_bm;
        sample s = acquire(g.state);
        step(&g,s);
        if (g.state == LOCK || (TCB0.INTFLAGS & TCB_CAPT_bm)) stop();
        PORTC.OUT = (g.arm_edge ? ARM : 0) | (g.fire_edge ? FIRE : 0) |
                    (g.pilot ? TICK : 0);
        if (pos == 0) frame(packet,&g,index++);
        if (!(USART0.STATUS & USART_DREIF_bm)) stop();
        USART0.TXDATAL = packet[pos];
        if (++pos == 7) pos = 0;
        if (TCB0.INTFLAGS & TCB_CAPT_bm) stop();
        wdt_reset();
    }
}
