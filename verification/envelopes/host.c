/* Synthetic records generated in a temporary directory by replay.py. */
#include "monitor.h"
#include <assert.h>
#include <stdio.h>
typedef struct {
    unsigned count;
    Node nodes[3];
    Evidence samples[3];
    uint16_t requests[3];
} Vector;
typedef struct {
    Node node;
    Evidence first, next;
    unsigned request, age;
} Cycle;
#include "vectors.h"

static void put(uint8_t *p, uint32_t x, unsigned n) {
    for (unsigned i = 0; i < n; ++i) p[i] = (uint8_t)(x >> (8*i));
}

static bool accepts(const Vector *v, unsigned bump) {
    Receiver r;
    const Node *order = v->nodes;
    if (!cold(&r, order, order, v->count, 1, 0, true, true)) return false;
    uint8_t p[48] = {0};
    put(p, 1, 4);
    put(p+4, 1, 2);
    p[42] = 4;
    for (unsigned i = 0; i < v->count; ++i) {
        unsigned ma = v->requests[i] + (i == bump);
        if (ma) p[6] |= (1u << i);
        put(p+10+2*i, ma, 2);
    }
    put(p+44, crc32c(p, 44), 4);
    return inspect(&r, v->samples, v->count, p, sizeof(p), 0, 0, 0, true, true);
}

static bool step(Receiver *r, Evidence e, unsigned ma, unsigned age_us, bool decay) {
    uint8_t p[48] = {0};
    e.seq = r->seq + 1;
    put(p, 1, 4);
    put(p+4, e.seq, 2);
    put(p+6, ma ? 1 : 0, 2);
    put(p+10, ma, 2);
    p[42] = 4;
    put(p+44, crc32c(p, 44), 4);
    return inspect(r, &e, 1, p, sizeof(p), age_us, 0, 0, true, decay);
}

static void recovery(void) {
    // Capture the actual host behavior as recovered voltage revokes a live request.
    const Node *n = &vectors[0].nodes[0];
    Evidence low = vectors[0].samples[0], high = low;
    high.loaded_high_mv = 29200;
    unsigned a = budget(n, &low).command_ma, b = budget(n, &high).command_ma;
    assert(a == 11585 && b == 9824);
    Receiver r;
    assert(cold(&r, n, n, 1, 1, 0, true, true));
    assert(step(&r, low, a, 2999, false));
    Receiver expired = r, smaller = r;
    assert(!step(&expired, low, a, 3000, false) && expired.latched);
    assert(!step(&r, high, 0, 0, false) && r.latched);
    assert(!step(&smaller, high, b, 0, true) && smaller.latched);
    assert(!step(&r, low, b, 0, true) && r.latched);

    // Retain the old voltage through an unproved reduction. Only the next
    // frame after measured decay can spend the lower upper-voltage reserve.
    assert(cold(&r, n, n, 1, 1, 0, true, true));
    assert(step(&r, high, b, 0, false));
    assert(step(&r, low, b, 0, false) && r.old_high_mv[0] == 29200);
    Receiver no_decay = r;
    assert(!step(&no_decay, low, a, 0, false) && no_decay.latched);
    assert(step(&r, low, b, 0, true) && r.old_high_mv[0] == 24800);
    assert(step(&r, low, a, 0, false));
}

int main(void) {
    recovery();
    assert(authorized_w() == 0);
    for (unsigned k = 0; k < sizeof(vectors)/sizeof(vectors[0]); ++k) {
        const Vector *v = &vectors[k];
        assert(v->count >= 1 && v->count <= 3);
        bool exact = accepts(v, v->count);
        for (unsigned i = 0; i < v->count; ++i) {
            CurrentBudget b = budget(&v->nodes[i], &v->samples[i]);
            printf("%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",
                   b.battery_ma, b.system_ma, b.post_ma, b.boost_ma,
                   b.command_ma, b.branch_mean_ma, b.branch_mw,
                   (unsigned)b.isolated, (unsigned)exact, (unsigned)accepts(v, i));
        }
    }
    // Reapply the same request at the loaded readback, preserving C history.
    for (unsigned k = 0; k < sizeof(cycles)/sizeof(cycles[0]); ++k) {
        const Cycle *c = &cycles[k];
        Receiver r;
        assert(cold(&r, &c->node, &c->node, 1, 1, 0, true, true));
        bool first = step(&r, c->first, c->request, 0, false);
        bool next = step(&r, c->next, c->request, c->age, false);
        bool again = step(&r, next ? c->next : c->first, c->request, 0, false);
        printf("%u,%u,%u,%u\n", (unsigned)first, (unsigned)next,
               (unsigned)again, (unsigned)r.latched);
    }
    assert(authorized_w() == 0);
}
