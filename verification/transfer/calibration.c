#include "calibration.h"

bool verify_receipt(const trim_record *r, const uint8_t *serial)
{
    const receipt *record = &r->recorded;
    if (record->revision != 0x0401)
        return false;
    const uint8_t *bytes = (const uint8_t *)record;
    for (unsigned i = 0; i < sizeof(receipt); ++i)
        if ((uint8_t)(bytes[i] ^ r->inverse[i]) != 255)
            return false;
    for (unsigned i = 0; i < sizeof(record->serial); ++i)
        if (record->serial[i] != serial[i])
            return false;
    for (unsigned i = 0; i < KNOTS; ++i) {
        const knot *p = record->points+i;
        if (p->temperature < 400 || p->temperature > 3800 ||
            p->bias < -38 || p->bias > 38 || p->span < 2520 || p->span > 2730)
            return false;
        if (i && (p->temperature < p[-1].temperature+8 ||
                  p->temperature > p[-1].temperature+192 ||
                  p->bias < p[-1].bias-16 || p->bias > p[-1].bias+16 ||
                  p->span+24 < p[-1].span || p->span > p[-1].span+24))
            return false;
    }
    return true;
}

/* Interpolate at the actual ADC temperature code, no extrapolation.
 * Bias is DELTA minus VDDDIV10 with a known zero applied. Span uses an
 * independent 11.000 V fixture difference. Include count truncation, VREF
 * behavior and thermal gradients in the installed end-to-end error bound. */
thresholds qualify(const trim_record *r, const uint8_t *serial,
                   uint16_t temperature, uint16_t baseline)
{
    if (!verify_receipt(r,serial) || baseline < 470 || baseline > 530)
        return (thresholds){0};
    const knot *p = r->recorded.points;
    if (temperature < p[0].temperature || temperature > p[KNOTS-1].temperature)
        return (thresholds){0};
    while (temperature > p[1].temperature)
        ++p;
    int16_t x = temperature - p[0].temperature;
    int16_t t = p[1].temperature - p[0].temperature;
    int16_t bias = p[0].bias + (p[1].bias - p[0].bias)*x/t;
    int16_t ds = (int16_t)p[1].span - (int16_t)p[0].span;
    uint32_t span = (int16_t)p[0].span + ds*x/t;
    uint16_t zero = baseline + bias;
    return (thresholds){
        .early = zero + span*1038/1100,     /* 10.38 V */
        .order = zero + span*1110/1100,     /* 11.10 V */
        .floor = zero - span*100/11000,     /* −0.100 V veto */
        .loaded = zero + span*215/11000    /* +0.215 V normal proof */
    };
}
