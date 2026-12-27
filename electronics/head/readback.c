/* Desk model, no GPIO writes or oscillator configuration. The caller admits a
 * fresh physical session with q.frames.key, .state and .next already set. */
#include "readback.h"

bool unpack_io(const observation *o, readback *r)
{
    uint16_t a=o->scan[0], b=o->scan[1], c=o->scan[2];
    if (o->scan_us==0 || o->scan_us>100 || o->tail[0] || o->tail[1] || o->tail[2])
        return false;
    if ((a & 0x8000) || !(b & 0x8000) || (c & 0x8000)) return false;
    /* All sixteen channels are latched in parallel. T4's slow train may change
     * once in this window. An observed bounce or other incoherence is terminal. */
    if (((a^b) | (b^c)) & 0x3fff) return false;
    if ((a^b) & (b^c) & 0x4000) return false;
#define BIT(n) ((c & (1u<<(n)))!=0)
    *r=(readback){.post=BIT(0),.cold_ready=BIT(1),.cold_open=BIT(2),.n_proof=BIT(3),
                 .lock=BIT(4),.valid=BIT(5),.clk=BIT(6),.dc=BIT(7),
                 .cut_a_ok=BIT(8),.arm_a=BIT(9),.edm_a=BIT(10),
                 .cut_b_ok=BIT(11),.arm_b=BIT(12),.edm_b=BIT(13),.train=BIT(14)};
#undef BIT
    return true;
}

void observe_inputs(receiver *h, const observation *o)
{
    readback r;
    if (h->q.frames.failed || !o->uart_ok || !o->clock_ok || !o->p2_ok ||
        !o->live_session || !o->meter_ok || !o->timing_ok || !unpack_io(o,&r))
        goto fail;
    if (h->began && (o->when-h->last_tick<980u || o->when-h->last_tick>1020u)) goto fail;
    h->began=true;
    h->last_tick=o->when;
    /* Use age from capture of byte 0. Leave at least one service period
     * and clock guard before 18 ms, including on the tick of replacement. */
    if (h->have_frame && o->when-h->last_frame>16500u) goto fail;
    if (o->packet) {
        if (o->when-o->frame_start>8500u || o->when-o->frame_start<5500u) goto fail;
        if (h->have_frame && (o->frame_start-h->last_frame<6200u ||
                              o->frame_start-h->last_frame>7800u)) goto fail;
        h->last_frame=o->frame_start;
        h->have_frame=true;
    } else if (!h->have_frame) goto fail;
    observe_head(&h->q,r,o->request,o->packet);
    if (!h->q.frames.failed) return;
fail:
    h->q.frames.failed=true;
    h->q.clear=h->q.invite=h->q.requested=false;
}
