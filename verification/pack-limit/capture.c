/* Build/inspect only. Outputs disabled unconditionally. No programmer,
 * no firmware image, grant, watchdog pulses, connection or release. */
#include <avr/io.h>
#include <avr/cpufunc.h>
#include <avr/interrupt.h>
#include "guard.h"

volatile uint16_t highs,elapsed;
static volatile uint16_t raw[8];
static volatile uint8_t reject;

static void sink(void)
{
    cli();
    PORTB.OUTCLR=PIN0_bm;
    PORTC.OUTCLR=PIN0_bm|PIN1_bm|PIN3_bm|PIN4_bm;
    reject=1;
    for (;;) {}
}

static void init_inputs(void)
{
    /* Requires the 20 MHz factory oscillator configuration, divided by two.
     * TCB0 FRQ on each PC2 rising edge and TCA0 integrates high time.
     * Leave every output pulled down by actual hardware throughout. */
    if ((FUSE.OSCCFG & FUSE_FREQSEL_gm)!=FREQSEL_20MHZ_gc) sink();
    _PROTECTED_WRITE(CLKCTRL.MCLKCTRLB,CLKCTRL_PDIV_2X_gc|CLKCTRL_PEN_bm);
    PORTA.PIN1CTRL=PORTA.PIN2CTRL=PORTA.PIN3CTRL=PORTA.PIN4CTRL=PORT_ISC_INPUT_DISABLE_gc;
    PORTA.PIN5CTRL=PORTA.PIN6CTRL=PORTA.PIN7CTRL=PORTB.PIN5CTRL=PORT_ISC_INPUT_DISABLE_gc;
    EVSYS.CHANNEL2=EVSYS_CHANNEL2_PORTC_PIN2_gc;
    EVSYS.USERTCB0CAPT=EVSYS_USER_CHANNEL2_gc;
    EVSYS.USERTCA0CNTA=EVSYS_USER_CHANNEL2_gc;
    TCA0.SINGLE.PER=UINT16_MAX;
    TCA0.SINGLE.EVCTRL=TCA_SINGLE_CNTAEI_bm|TCA_SINGLE_EVACTA_CNT_HIGHLVL_gc;
    TCA0.SINGLE.CTRLA=TCA_SINGLE_CLKSEL_DIV1_gc|TCA_SINGLE_ENABLE_bm;
    TCB1.CCMP=UINT16_MAX;
    TCB1.CTRLA=TCB_ENABLE_bm;
    ADC0.CTRLB=ADC_PRESC_DIV2_gc;
    ADC0.CTRLC=(11<<ADC_TIMEBASE_gp)|ADC_REFSEL_VDD_gc;
    ADC0.CTRLE=10;
    ADC0.CTRLA=ADC_ENABLE_bm|ADC_LOWLAT_bm;
    TCB0.CTRLB=TCB_CNTMODE_FRQ_gc;
    TCB0.CNT=0;
    TCB0.EVCTRL=TCB_CAPTEI_bm;
    TCB0.CTRLA=TCB_ENABLE_bm;
    /* Acquire the first boundary while all permissions are held off. */
    while (!(TCB0.INTFLAGS&TCB_CAPT_bm))
        if (TCB1.CNT>3000) sink();
    (void)TCB0.CCMP;
    TCB0.INTCTRL=TCB_CAPT_bm;
    sei();
}

int main(void)
{
    init_inputs();
    uint8_t seq=GPIOR1;
    uint16_t old=TCB1.CNT,prev=0;
    for (;;) {
        /* In this probe, only the foreground reads the live timer between
         * frames. Split reads of TCB1 can race the ISR TEMP register.
         * A failed read or a skipped publication is a refusal. */
        while (GPIOR1==seq) {
            uint8_t before=GPIOR1;
            uint16_t now=TCB1.CNT;
            if (GPIOR2 || (TCB0.INTFLAGS&TCB_OVF_bm)) sink();
            if (before==GPIOR1 && (uint16_t)(now-old)>4900) sink();
        }
        if (GPIOR1!=++seq || GPIOR2) sink();
        uint16_t next=elapsed,count=highs;
        if ((uint16_t)(next-old)>4800 || (uint16_t)(count-prev)>4800) sink();
        old=next;
        prev=count;
        /* Eight terminal words only. Calibrated conversion, arm, clock
         * qualification, reference switching and fault reader are absent.
         * Host guard link retained separately for SRAM and timing review. */
        for (uint8_t j=0;j<8;++j) {
            if (ADC0.INTFLAGS || (ADC0.COMMAND&ADC_START_gm)) sink();
            ADC0.MUXPOS=ADC_MUXPOS_AIN1_gc+j;
            ADC0.COMMAND=ADC_MODE_SINGLE_12BIT_gc|ADC_START_IMMEDIATE_gc;
            while (!(ADC0.INTFLAGS&ADC_RESRDY_bm))
                if (GPIOR2 || GPIOR1!=seq) sink();
            if (ADC0.INTFLAGS!=(ADC_RESRDY_bm|ADC_SAMPRDY_bm)) sink();
            (void)ADC0.SAMPLE;
            raw[j]=(uint16_t)ADC0.RESULT;
        }
        if (GPIOR1!=seq || GPIOR2) sink();
    }
}
