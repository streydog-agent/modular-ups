/* Host tests against the same diagnostic routine compiled for U97200.
 * No controller image, no real-time claims and no electrical I/O. */
#include "sequence.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static unsigned tests;
static guard g;
static sample s;
static void tick(unsigned n)
{
    while (n--) step(&g,s);
}

static void rejected(const char *fault)
{
    assert(g.state == LOCK);
    g.key = H_HEAD;
    s = (sample){.key=H_HEAD,.hp=1,.hn=1,.cell_mv=24000,.post_dead=1};
    tick(1000);
    assert(g.state == LOCK && !g.pilot && !g.arm_edge && !g.fire_edge);
    printf("%s,latched refusal\n",fault);
    ++tests;
}

static void reset(profile p)
{
    g = (guard){0};
    s = (sample){.key=p,.hp=1,.hn=1,.cell_mv=(p == L_REMOTE ? 13000 : 24000),
                 .total_ma=40,.post_dead=1};
}

static void idle(profile p)
{
    reset(p);
    tick(564);
    assert(g.state == TEST && !g.pilot);
    s.arm = true;
    int16_t bump = (s.cell_mv + 330)/660;
    s.total_ma += bump;
    s.cold_ma += bump;
}

static void release_arm(void)
{
    tick(138);
    assert(g.state == RETURN);
    s.arm = false;
    s.total_ma = 40;
    s.cold_ma = 0;
}

static void armed(profile p)
{
    idle(p);
    release_arm();
    tick(82);
    assert(g.state == VERIFY && g.arm_edge && !g.fire_edge);
    s.post = s.post_live = true;
    s.post_dead = false;
    tick(12);
    assert(g.state == WAIT && !g.arm_edge);
}

static void press(void)
{
    armed(H_HEAD);
    s.hp = false; tick(25);
    s.hn = false; tick(25);
    s.press = true; tick(20);
    assert(g.state == COLD && g.fire_edge);
}

static void active(void)
{
    press();
    tick(450);
    s.live = true;
    s.cold_ma = 3000;
    s.total_ma = 3050;
    tick(100);
    assert(g.seen_live && g.state == COLD && !g.fire_edge);
}

static void released(void)
{
    active();
    s.press = false;
    tick(1);
    assert(g.state == RELEASE);
    s.live = false;
    s.cold_ma = 0;
    tick(60);
    s.hp = s.hn = s.zero = true;
}

static void completed(void)
{
    released();
    tick(249);
    assert(g.state == RELEASE);
    tick(1);
    assert(g.state == RUN);
}

static void vectors(void)
{
    reset(NO_KEY); tick(500); rejected("unrecognized key");
    reset(H_HEAD); s.press = true; tick(1); rejected("held at application");
    reset(H_HEAD); s.arm = true; tick(1); rejected("ARM already pressed");
    reset(H_HEAD); s.hp = false; tick(1); rejected("positive contact not parked");
    reset(H_HEAD); s.hn = false; tick(1); rejected("negative contact not parked");
    reset(H_HEAD); s.post_dead = false; tick(500); rejected("upstream FET short live post");
    reset(H_HEAD); s.live = true; tick(1); rejected("trunk already alive");
    idle(H_HEAD); s.total_ma = 40; tick(138); rejected("bridged R9670 or frozen high-side ADC");
    idle(H_HEAD); s.cold_ma = 0; tick(138); rejected("bridged R9672 or frozen cold ADC");
    idle(H_HEAD); s.cold_ma = -36; tick(138); rejected("negative branch test");
    idle(H_HEAD); s.total_ma = 2000; tick(138); rejected("open sense railed high");
    idle(H_HEAD); s.cold_ma = -1000; tick(138); rejected("open sense railed low");
    idle(H_HEAD); tick(2100); rejected("ARM stuck on");
    idle(H_HEAD); release_arm(); s.total_ma = 75; tick(20); rejected("test FET stuck on");
    idle(H_HEAD); release_arm(); tick(83); rejected("no latch feedback");
    armed(H_HEAD); s.key = H_REMOTE; tick(1); rejected("lost head dog");
    armed(H_HEAD); s.key = L_REMOTE; tick(1); rejected("changed pack key");
    armed(H_HEAD); tick(60000); rejected("expired arm");
    armed(L_REMOTE); s.press = true; tick(1); rejected("10 A cold denied");
    armed(H_REMOTE); s.press = true; tick(1); rejected("remote start denied");
    armed(H_HEAD); s.hn = false; tick(1); s.press = true; tick(1);
    rejected("positive home stuck high on travel");
    armed(H_HEAD); s.hp = false; tick(1); s.press = true; tick(1);
    rejected("negative home stuck high on travel");
    press(); s.press = false; tick(1); rejected("release before monitored transfer");
    press(); tick(2000); rejected("no V5 witness");
    press(); s.live = true; tick(2000); rejected("voltage without load challenge");
    active(); s.total_ma = 20; tick(1); rejected("cold load without post response");
    active(); s.total_ma = -500; tick(1); rejected("aggregate reverse after boot");
    active(); s.cold_ma = 11501; tick(1); rejected("branch above secondary limit");
    active(); s.cold_ma = -101; tick(1); rejected("reverse branch after boot");
    active(); tick(22000); rejected("button held beyond diagnostic deadline");
    active(); s.live = false; tick(1); rejected("power lost during hold");
    active(); s.zero = true; tick(1); rejected("simultaneous live and zero");
    active(); s.post = false; tick(1); rejected("hard trip observed");
    released(); s.hp = false; tick(1000); rejected("weld positive");
    released(); s.hn = false; tick(1000); rejected("weld negative");
    released(); s.zero = false; s.live = true; tick(1000); rejected("backfed dock");
    released(); s.zero = false; tick(100); rejected("unpowered witness after release");
    released(); s.cold_ma = 5; tick(1000); rejected("positive current at release");
    released(); s.cold_ma = -5; tick(1000); rejected("negative current at release");
    completed(); s.press = true; tick(1); rejected("repeat start after handoff");
    completed(); s.zero = false; tick(1); rejected("loss of V5 in operation");
    completed(); s.key = NO_KEY; tick(1); rejected("invalid key in operation");
    completed(); s.post_live = false; tick(1); rejected("post loss with latch high");
    completed(); s.arm = true; tick(1); rejected("repeat ARM");
    completed(); tick(90000); assert(g.state == RUN);
    puts("H head challenge then stable release,conditional run report");
    armed(L_REMOTE); s.zero = true; tick(300); assert(g.state == RUN);
    puts("L run only with zero dock,conditional run report");
    armed(H_REMOTE); s.zero = true; tick(300); assert(g.state == RUN);
    puts("H remote with zero dock,conditional run report");
}

static void stream(void)
{
    uint8_t p[7], q[7];
    completed();
    for (unsigned i = 0; i < 256; ++i) {
        frame(p,&g,i);
        assert(receive(p,i,H_HEAD,RUN));
        assert(!receive(p,i+1,H_HEAD,RUN));
        assert(!receive(p,i,L_REMOTE,RUN));
        assert(!receive(p,i,H_HEAD,COLD));
        for (unsigned bit = 0; bit < 56; ++bit) {
            memcpy(q,p,7);
            q[bit/8] ^= 1u << (bit%8);
            assert(!receive(q,i,H_HEAD,RUN));
        }
    }
    memset(p,0,7); assert(!receive(p,0,H_HEAD,RUN));
    memset(p,255,7); assert(!receive(p,255,H_HEAD,RUN));
    puts("256 sequence numbers and 14336 bit flips,bad frames denied");
    puts("stale or static frames,denied");
}

int main(void)
{
    puts("case,result");
    vectors();
    stream();
    assert(tests >= 40);
    return 0;
}
