/* ATtiny1627 DS40002234B §§30.5.13–14. Writing either register writes
 * both VIA fields. Supplying the same VIA to both avoids losing gain. */
#ifndef TAP_MUX_H
#define TAP_MUX_H
#include <stdbool.h>
#include <stdint.h>
#ifndef TAP_MUX_MODEL
#define WRITE_NEG(v) (ADC0.MUXNEG = (v))
#define WRITE_POS(v) (ADC0.MUXPOS = (v))
#define READ_NEG() ADC0.MUXNEG
#define READ_POS() ADC0.MUXPOS
#endif
static inline bool select_direction(uint8_t mux, bool diff, bool reverse)
{
    uint8_t via = diff ? ADC_VIA_PGA_gc : ADC_VIA_ADC_gc;
    uint8_t neg = (mux == 4 || mux == 5) ? ADC_MUXNEG_GND_gc : ADC_MUXNEG_AIN3_gc;
    if (reverse) {
        if (!diff || mux > 7) return false;
        uint8_t hold = mux;
        mux = neg;
        neg = hold;
    }
    WRITE_NEG(neg | via);
    WRITE_POS(mux | via);
    return READ_NEG() == (neg | via) && READ_POS() == (mux | via);
}
static inline bool select_path(uint8_t mux, bool diff)
{
    return select_direction(mux, diff, false);
}
#endif
