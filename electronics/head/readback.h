/* Offline supervisor input contract. The hardware latches always take priority. */
#ifndef HEAD_INPUTS_H
#define HEAD_INPUTS_H
#include "../../verification/transfer/handoff.h"

typedef struct {
    uint16_t scan[3];      /* bit 0 read first, seat challenge low, high, low */
    uint8_t tail[3];       /* extra serial bit after 16 clocks, must be zero */
    uint32_t when;        /* sample time, microseconds, monotonic modulo 2^32 */
    uint32_t frame_start; /* time of first byte, supplied by UART capture */
    uint16_t scan_us;     /* observed time for three complete scans */
    bool uart_ok, clock_ok, p2_ok, live_session, meter_ok, timing_ok;
    bool request;
    const uint8_t *packet; /* NULL or exactly one complete 7-byte packet */
} observation;

typedef struct {
    host_guard q;
    bool began, have_frame;
    uint32_t last_tick, last_frame;
} receiver;

bool unpack_io(const observation *o, readback *r);
void observe_inputs(receiver *h, const observation *o);
#endif
