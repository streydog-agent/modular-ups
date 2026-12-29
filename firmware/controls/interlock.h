#ifndef UPS_INTERLOCK_H
#define UPS_INTERLOCK_H

#include <stdbool.h>
#include <stdint.h>

/* S7 on PC3, 12-bit ADC, VREF+ tracking V3V3_LOCAL. Study only.
 * Refresh PB15 before reporting progress. 'fresh' requires a valid conversion
 * from the present acquisition, after the key and analog filter have settled.
 * Discard a previous pass on every invalid acquisition or role change.
 * The FPGA ignores PB15 on a member. A substitute 2k2 looks like the end.
 */
static inline bool end_loop_ok(bool key, bool settled, bool fresh, uint16_t pc3)
{
    return key && settled && fresh && pc3 >= 2867u && pc3 <= 3112u;
}

/* Call only after writing the outputs of a complete control pass, including
 * PB15. Use the DMA sample sequence to tag the checked inputs and the
 * committed outputs. A true result authorizes one PA9 pulse. No periodic
 * interrupt may produce it. A completed decision to remain off is valid work.
 * Seed *last with the previous sequence at cold start. Never resync on a gap.
 * This detects stale or partial work, not bad decisions with valid tags.
 */
static inline bool take_progress(uint32_t *last, uint32_t acquired,
                                 uint32_t checked, uint32_t committed)
{
    if (acquired != *last + 1u || checked != acquired || committed != acquired)
        return false;
    *last = acquired;
    return true;
}

#endif
