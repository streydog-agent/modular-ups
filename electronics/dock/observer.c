/* U90069, board-level link and register trial only. No fuse image or binary.
 * The second NC drain is always closed. Never apply DC on this population. */
#include <avr/io.h>
#include <avr/cpufunc.h>
#include <avr/wdt.h>
#include "witness.h"

#define SSEL PIN4_bm
#define RSTN PIN6_bm
#define RDYN PIN5_bm
#define CMDN PIN7_bm
#define FIELD PIN2_bm
#define ECHO PIN0_bm
#define BLEED PIN1_bm

static void refuse(void)
{
    PORTB.OUTSET = FIELD | ECHO;       /* active-low LEDs extinguished */
    PORTB.OUTCLR = BLEED;              /* NC dump B active */
    PORTA.OUTCLR = RSTN;
    PORTA.OUTSET = SSEL;
    for (;;) wdt_reset();
}

static void frame(uint8_t data[12])
{
    PORTA.OUTCLR = SSEL;
    for (uint8_t k = 0; k < 12; ++k) {
        SPI0.DATA = 0;                 /* NULL only, 24 bit default */
        while (!(SPI0.INTFLAGS & SPI_IF_bm)) {}
        data[k] = SPI0.DATA;
    }
    PORTA.OUTSET = SSEL;
}

int main(void)
{
    PORTB.OUTSET = FIELD | ECHO;
    PORTB.OUTCLR = BLEED;
    PORTB.DIRSET = FIELD | ECHO | BLEED;
    PORTA.OUTSET = SSEL;
    PORTA.OUTCLR = RSTN;
    PORTA.DIRSET = SSEL | RSTN | PIN1_bm | PIN3_bm;  /* PA1 MOSI, PA3 SCK */
    uint8_t cause = RSTCTRL.RSTFR;
    RSTCTRL.RSTFR = cause;
    if (cause != RSTCTRL_PORF_bm || (FUSE.OSCCFG & FUSE_FREQSEL_gm) != FREQSEL_16MHZ_gc)
        refuse();
    _PROTECTED_WRITE(CLKCTRL.MCLKCTRLB,CLKCTRL_PEN_bm | CLKCTRL_PDIV_2X_gc);
    _PROTECTED_WRITE(CLKCTRL.MCLKCTRLA,CLKCTRL_CLKOUT_bm);
    PORTB.DIRSET = PIN5_bm;             /* CLK_PER to CLKIN, nominal 8 MHz */
    SPI0.CTRLB = SPI_SSD_bm | SPI_MODE_1_gc;
    SPI0.CTRLA = SPI_ENABLE_bm | SPI_MASTER_bm | SPI_CLK2X_bm;
    _PROTECTED_WRITE(WDT.CTRLA,WDT_PERIOD_16CLK_gc);
    TCB0.CCMP = 4095;
    TCB0.CTRLB = TCB_CNTMODE_INT_gc;
    TCB0.CTRLA = TCB_ENABLE_bm;
    __builtin_avr_delay_cycles(24000);  /* starts with CLKOUT present */
    PORTA.OUTSET = RSTN;
    __builtin_avr_delay_cycles(100);
    uint8_t data[12];
    witness w = {0};
    uint8_t settle = 6;
    for (;;) {
        while (!(PORTA.IN & RDYN)) {}
        while (PORTA.IN & RDYN) {}
        uint16_t elapsed = TCB0.CNT;
        if (!settle && (TCB0.INTFLAGS & TCB_CAPT_bm)) refuse();
        TCB0.CNT = 0;
        TCB0.INTFLAGS = TCB_CAPT_bm;
        frame(data);
        if (settle) {
            /* Initial response and settling conversions are never observations.
             * Require consecutive fresh frames after the hardware reset. */
            if (settle <= 3 && (data[0] != 1 || data[1] != 3 || data[2] || data[11]
                || checkword(data) != (((uint16_t)data[9] << 8) | data[10])))
                refuse();
            --settle;
        } else {
            if (elapsed < 1990 || elapsed > 2106) refuse();
            if (!receive(&w,data,(PORTA.IN & CMDN) != 0)) refuse();
            /* Single write. A transient low on either LED looks like an edge. */
            PORTB.OUT = (w.live ? 0 : FIELD) | (w.echo ? 0 : ECHO);
        }
        if (!(PORTA.IN & RDYN) || TCB0.CNT >= 1900 || (TCB0.INTFLAGS & TCB_CAPT_bm)) refuse();
        wdt_reset();
    }
}
