/* U97200 diagnostic only. Elapsed clocks are from the free-running TCB1.
 * The hardware trip, key and reset must work through a dead ADC or clock. */
#ifndef S4_ACQUISITION_H
#define S4_ACQUISITION_H
#include <stdbool.h>
#include <stdint.h>

enum { S4_PERIOD = 10000, S4_LATE = 9850, S4_MIN_REF = 2353, S4_MAX_REF = 2563 };

static inline bool poll_ok(uint16_t previous, uint16_t now)
{
    uint16_t elapsed = (uint16_t)(now - previous);
    return elapsed >= S4_PERIOD - 64 && elapsed <= S4_PERIOD + 64;
}

/* 5 MHz trial, two CLK_PER per ADC clock. Single conversion rates per
 * DS40002234B §30.3.3.6, and N times (SAMPDUR+20+2) + 14 for a burst.
 * The per-command check complements the deadline on the whole scan. */
static inline bool elapsed_ok(uint16_t clocks, uint8_t sample, bool diff, uint8_t n)
{
    if (n != 1 && (!diff || (n != 4 && n != 8))) return false;
    uint16_t cost = n == 1 ? 2u * sample + (diff ? 71u : 30u)
                           : 2u * ((sample + 22u)*n + 14u);
    return clocks + 8u >= cost && clocks <= cost + 64u;
}

/* INTFLAGS and COMMAND use the device encodings in §§30.5.6 and 11.
 * Non-accumulating transactions require identical last-sample and result.
 * In a burst SAMPOVR is expected. RESOVR never is. */
static inline bool fresh_result(uint8_t n, bool diff, uint8_t flags,
                                uint8_t command, int16_t last, int32_t result)
{
    uint8_t mode = (diff ? 0x80 : 0) | (n == 1 ? 0x10 : 0x40);
    if (n != 1) flags &= (uint8_t)~0x10;
    if (flags != 3 || command != mode) return false;
    if (diff ? (last <= -2048 || last >= 2047) : (last < 0 || last >= 4095)) return false;
    if (n == 1) return result == last;
    if (!diff || (n != 4 && n != 8) || result <= -2048L*n || result >= 2047L*n)
        return false;
    int32_t delta = result - (int32_t)last*n;
    return delta >= -24L*n && delta <= 24L*n;
}

/* One rounded reciprocal per poll. Avoid four long division loops in an
 * already busy 10 MHz target. On a valid 2353..2563 code the reciprocal is
 * 52367..57041, error <= 0.5. Keep every intermediate product in 32 bits. */
static inline uint16_t reciprocal(uint16_t ref)
{
    if (ref < S4_MIN_REF || ref > S4_MAX_REF) return 0;
    /* Linear seed about 2458, one Newton step, then exact half-up.
     * The residual fits a signed word after division by eight. */
    int16_t delta = (int16_t)ref - 2458;
    uint16_t x = 54604L - ((delta*2844L + 64)>>7);
    int16_t residual = ((1L<<27) - (int32_t)x*ref + 4) >> 3;
    x += ((int32_t)residual*x + (1L<<23))>>24;
    int32_t error = ((1L<<27) + ref/2) - (int32_t)x*ref;
    if (error < 0) --x;
    if (error >= ref) ++x;
    return x;
}

static inline int32_t wide(int16_t code, uint16_t ref, uint16_t inv, uint16_t scale)
{
    int16_t mult = ((uint32_t)inv*scale + 32768) >> 16;
    return ((int32_t)(code-(int16_t)(ref/2))*mult) >> 11;
}

static inline uint16_t cell_voltage(uint16_t code, uint16_t inv)
{
    uint16_t mult = ((uint32_t)inv*51450u + 32768) >> 16;
    return ((uint32_t)code*mult + 1024) >> 11;
}

/* PGA x16. Swap the actual MUX inputs in the second burst, cancelling
 * common signed offset. Test the sum as well as their difference. */
static inline bool chopped(int16_t plus, int16_t minus, uint8_t n, uint16_t inv,
                           int16_t *ma)
{
    if ((n != 4 && n != 8) || !inv) return false;
    const int32_t common = (int32_t)plus + minus;
    int32_t signal = (int32_t)plus - minus;
    if (common < -72L*n || common > 72L*n ||
        signal < -2L*1900*n || signal > 2L*1900*n) return false;
    /* Rounded factors in Q16 for 100 and 250 mV/A respectively. */
    int16_t factor = n == 4 ? ((uint32_t)inv*3750 + 8192)>>14 :
                              ((uint32_t)inv*1500 + 16384)>>15;
    signal = (int32_t)(int16_t)signal * factor;
    *ma = (signal + (signal < 0 ? 32767 : 32768)) >> 16;
    return true;
}

/* Opposed ground measurements remove a common zero shift on PA5.
 * Require a valid fit, not an arbitrary negative result or saturation. */
static inline bool restored(int16_t forward, int16_t reverse, int16_t *code)
{
    int32_t sum = (int32_t)forward + reverse;
    int32_t difference = (int32_t)forward - reverse;
    if (sum < -80 || sum > 80 || difference < -10 || difference >= 4040)
        return false;
    *code = (int16_t)(difference+1)/2;
    return true;
}
#endif
