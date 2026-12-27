/* ATtiny1627-MUR U91370 (COLD_SIDE) or U91480 (RUN_SIDE). Offline
 * feasibility build only. No fuse image, hardware access or programming.
 * The internal timebase supervises the selector, never a boost reference. */
#include <avr/io.h>
#include <avr/eeprom.h>
#include <avr/cpufunc.h>
#include <avr/wdt.h>
#include "sequence.h"

#if defined(COLD_SIDE) == defined(RUN_SIDE)
#error "Select exactly one side"
#endif

static inline void start_adc(void)
{
    ADC0.INTFLAGS = ADC_RESRDY_bm;
    ADC0.COMMAND = ADC_MODE_SINGLE_12BIT_gc | ADC_START_IMMEDIATE_gc;
}

static uint16_t result_adc(void)
{
    while (!(ADC0.INTFLAGS & ADC_RESRDY_bm)) {}
    return (uint16_t)ADC0.RESULT;
}

static uint16_t measure(uint8_t mux)
{
    ADC0.MUXPOS = mux;
    start_adc();
    return result_adc();
}

static void stop(void)
{
    PORTC.OUT = 0;
    PORTA.OUT = 0;
    for (;;) wdt_reset();
}

#ifdef COLD_SIDE
static bool probe(uint8_t pulse)
{
    if (measure(2) >= 30)
        return false;
    /* Last channel warmed and unchanged. Place the sampling aperture in
     * the late part of the pulse and remove the drive before waiting.
     * Inspect generated cycles and measured timing before release. */
    PORTC.OUTSET = pulse;
    __builtin_avr_delay_cycles(94);
    start_adc();
    __builtin_avr_delay_cycles(48);
    PORTC.OUTCLR = pulse;
    uint16_t plateau = result_adc();
    __builtin_avr_delay_cycles(2400);
    return plateau > 100 && plateau < 380 && measure(2) < 30;
}

static cold_sample read_cold(cold_mode m)
{
    bool probes = m == C_TEST && probe(PIN0_bm) && probe(PIN1_bm);
    uint16_t supply = measure(3);
    uint8_t a = PORTA.IN, b = PORTB.IN;
    return (cold_sample){
        .por = a & PIN1_bm, .hot = a & PIN7_bm, .pg = a & PIN6_bm,
        .low = a & PIN4_bm, .pilot = !(a & PIN5_bm),
        .on = b & PIN7_bm, .drop_low = b & PIN6_bm, .gate_low = b & PIN5_bm,
        .live = b & PIN4_bm, .lock = b & PIN3_bm, .q = b & PIN2_bm,
        .poff = b & PIN1_bm, .noff = b & PIN0_bm, .probes = probes,
        .input = supply
    };
}
#else
static trim_record EEMEM stored;
static trim_record record;
static uint8_t serial[10];
static thresholds limits;
static void init_adc(uint8_t rate, uint8_t base, uint8_t ref);

static run_sample read_run(run_mode m)
{
    uint16_t bus = 0;
    if (!fast_period(m)) {
        /* Refresh throughout RUN. Freeze for the bounded 50 µs loop only.
         * Switching references and arithmetic must fit the 1 ms slot. */
        init_adc(ADC_PRESC_DIV8_gc,21,ADC_REFSEL_1024MV_gc);
        ADC0.CTRLE = 96;
        measure(ADC_MUXPOS_TEMPSENSE_gc);
        uint16_t temp = measure(ADC_MUXPOS_TEMPSENSE_gc);
        init_adc(ADC_PRESC_DIV8_gc,21,ADC_REFSEL_4096MV_gc);
        measure(ADC_MUXPOS_VDDDIV10_gc);
        uint16_t base = measure(ADC_MUXPOS_VDDDIV10_gc);
        limits = qualify(&record,serial,temp,base);
        bus = measure(2);
    }
    uint16_t delta = measure(3), current = measure(4);
    uint8_t a = PORTA.IN, b = PORTB.IN;
    return (run_sample){
        .ready = a & PIN6_bm, .clock = b & PIN7_bm, .request = b & PIN6_bm,
        .clear = b & PIN5_bm, .lock = b & PIN4_bm, .window = b & PIN3_bm,
        .open = b & PIN2_bm, .health = a & PIN5_bm, .both = b & PIN1_bm,
        .low = b & PIN0_bm, .valid = a & PIN1_bm,
        .bus = bus, .delta = delta, .current = current, .cut = limits
    };
}
#endif

static void init_adc(uint8_t rate, uint8_t base, uint8_t ref)
{
    ADC0.CTRLA = 0;
    ADC0.CTRLB = rate;
    ADC0.CTRLC = (base << ADC_TIMEBASE_gp) | ref;
    ADC0.CTRLE = 2;
    ADC0.CTRLA = ADC_ENABLE_bm | ADC_LOWLAT_bm;
}

int main(void)
{
    PORTA.OUT = PORTC.OUT = 0;
    PORTC.DIR = 0x3f;
    PORTA.PIN2CTRL = PORTA.PIN3CTRL = PORT_ISC_INPUT_DISABLE_gc;
#ifdef RUN_SIDE
    PORTA.PIN4CTRL = PORT_ISC_INPUT_DISABLE_gc;
    PORTA.DIR = PIN7_bm;
#endif
    uint8_t cause = RSTCTRL.RSTFR;
    RSTCTRL.RSTFR = cause;
    if (cause != RSTCTRL_PORF_bm || (FUSE.OSCCFG & FUSE_FREQSEL_gm) != FREQSEL_20MHZ_gc)
        stop();
    /* Start at reset /6. Do not request the full rate with low bias.
     * An independently qualified BOD setting and rail decay are still needed. */
    init_adc(ADC_PRESC_DIV2_gc,4,ADC_REFSEL_1024MV_gc);
    uint16_t v = 0;
    for (uint16_t n = 0; n < 1000 && v < 1850; ++n)
        v = measure(ADC_MUXPOS_VDDDIV10_gc);
    if (v < 1850 || v > 2180)
        stop();
    _PROTECTED_WRITE(CLKCTRL.MCLKCTRLB,0);
    while (WDT.STATUS & WDT_SYNCBUSY_bm) {}
    _PROTECTED_WRITE(WDT.CTRLA,WDT_PERIOD_8CLK_gc);
    while (WDT.STATUS & WDT_SYNCBUSY_bm) {}
    if (WDT.CTRLA != WDT_PERIOD_8CLK_gc)
        stop();
    #ifdef RUN_SIDE
    eeprom_read_block(&record,&stored,sizeof(record));
    for (unsigned i = 0; i < sizeof(serial); ++i)
        serial[i] = (&SIGROW.SERNUM0)[i];
    if (!verify_receipt(&record,serial))
        stop();
#endif
    init_adc(ADC_PRESC_DIV8_gc,21,ADC_REFSEL_4096MV_gc);
    measure(2);
    TCB0.CCMP = 19999;
    TCB0.CTRLB = TCB_CNTMODE_INT_gc;
    TCB0.CTRLA = TCB_ENABLE_bm;
#ifdef COLD_SIDE
    cold_guard q = {0};
#else
    run_guard q = {0};
#endif
    for (;;) {
        while (!(TCB0.INTFLAGS & TCB_CAPT_bm)) {}
        TCB0.INTFLAGS = TCB_CAPT_bm;
#ifdef COLD_SIDE
        cold_step(&q,read_cold(q.phase));
        if (q.phase == C_TRIP)
            stop();
        PORTC.OUT = (q.fire ? PIN2_bm : 0) | (q.boost ? PIN3_bm : 0) |
                    (q.keep ? PIN4_bm : 0) | (q.request ? PIN5_bm : 0);
#else
        bool fast = fast_period(q.phase);
        run_step(&q,read_run(q.phase));
        if (q.phase == R_TRIP)
            stop();
        PORTC.OUT = (q.relay ? PIN0_bm : 0) | (q.arm ? PIN1_bm : 0) |
                    (q.cut ? PIN2_bm : 0) | (q.keep ? PIN3_bm : 0) |
                    (q.bypass ? PIN4_bm : 0) | (q.confirm ? PIN5_bm : 0);
        PORTA.OUT = q.train ? PIN7_bm : 0;
        if (fast != fast_period(q.phase)) {
            TCB0.CTRLA = 0;
            TCB0.CNT = 0;
            TCB0.CCMP = fast ? 19999 : 999;
            TCB0.CTRLA = TCB_ENABLE_bm;
        }
#endif
        if (TCB0.INTFLAGS & TCB_CAPT_bm)
            stop();
        wdt_reset();
    }
}
