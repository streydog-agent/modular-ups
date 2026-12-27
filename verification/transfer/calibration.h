/* Production receipt format only. No programming path or release defaults.
 * All ADC quantities are in native counts for this receiver and converter. */
#ifndef TRANSFER_CALIBRATION_H
#define TRANSFER_CALIBRATION_H
#include <stdbool.h>
#include <stdint.h>
#define KNOTS 7
typedef struct {
    uint16_t temperature;
    int16_t bias;
    uint16_t span;
} knot;
typedef struct {
    uint16_t revision;
    uint8_t serial[10];
    knot points[KNOTS];
} receipt;
typedef struct {
    receipt recorded;
    uint8_t inverse[sizeof(receipt)];
} trim_record;
typedef struct {
    uint16_t early, order, floor, loaded;
} thresholds;
bool verify_receipt(const trim_record *, const uint8_t *);
thresholds qualify(const trim_record *, const uint8_t *, uint16_t, uint16_t);
#endif
