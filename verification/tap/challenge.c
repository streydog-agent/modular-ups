/* Host tests against the same diagnostic routine compiled for U97200.
 * No controller image, no real-time claims and no electrical I/O. */
#include "sequence.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

/* Both 6-bit muxes share a 2-bit VIA per DS40002234B §§30.5.13–14.
 * Exercise the same select_path() used on AVR, including a stuck-bit fault. */
#define TAP_MUX_MODEL
enum { ADC_VIA_PGA_gc=64, ADC_VIA_ADC_gc=0, ADC_MUXNEG_AIN3_gc=3, ADC_MUXNEG_GND_gc=48 };
static uint8_t shared_via, negative_bits, pos, broken;
static void model_write(uint8_t *reg, uint8_t value)
{
    *reg = value & 63u;
    shared_via = broken ? 0 : value & 192u;
}
#define WRITE_NEG(v) model_write(&negative_bits,(v))
#define WRITE_POS(v) model_write(&pos,(v))
#define READ_NEG() (negative_bits | shared_via)
#define READ_POS() (pos | shared_via)
#include "mux.h"
#include "acquisition.h"

static void registers(void)
{
    WRITE_POS(1 | ADC_VIA_PGA_gc);
    WRITE_NEG(ADC_MUXNEG_AIN3_gc);
    assert(READ_POS() == 1 && READ_NEG() == 3);
    assert(36 / 16 == 2);
    puts("positive-only VIA then direct negative write,old path loses PGA gain");
    for (int prior = 0; prior < 256; ++prior)
        for (int mux = 1; mux <= 10; ++mux) {
            WRITE_NEG(prior);
            bool diff = mux == 1 || mux == 2 || mux == 4 || mux == 5;
            assert(select_path(mux,diff));
            assert(shared_via == (diff ? 64 : 0) && pos == mux);
            assert(negative_bits == ((mux == 4 || mux == 5) ? 48 : 3));
            assert(select_path(mux,false) && !shared_via);
        }
    for (uint8_t i=1;i<=5;++i) {
        assert(select_direction(i,true,true));
        assert(READ_NEG()==(i|64) && READ_POS()==((i>=4 ? 48 : 3)|64));
    }
    assert(!select_direction(8,true,true) && !select_direction(2,false,true));
    broken = 1;
    assert(!select_path(1,true));
    broken = 0;
    for (int mv=11000; mv<=31500; mv+=100) {
        /* 5 V reference. Replay encoding and controller's fixed point
         * conversion on the newly attenuated differential channels. */
        int raw=(int)(mv/137.2/5000*2048*16+.5);
        int recovered=(int)((int32_t)raw*51450/2458);
        assert(raw>0 && raw<2047 && recovered>mv-20 && recovered<mv+20);
    }
    puts("shared VIA register and 256 previous states,gain restored and readback fault denied");
}

static void diagnostic(void)
{
    for (uint32_t t=0;t<=UINT16_MAX;++t) {
        uint16_t tick=t;
        assert(poll_ok(tick,(uint16_t)(tick+10000u)));
        assert(!poll_ok(tick,(uint16_t)(tick+20000u)));
        assert(!poll_ok(tick,tick));
    }
    assert(elapsed_ok(540,255,false,1) && !elapsed_ok(530,255,false,1));
    assert(elapsed_ok(620,15,true,8) && !elapsed_ok(305,15,true,8));
    assert(!elapsed_ok(720,15,true,8) && !elapsed_ok(150,12,true,4));
    for (int flags=0;flags<64;flags++) {
        assert(fresh_result(1,false,flags,0x10,1234,1234)==(flags==3));
        assert(fresh_result(8,true,flags,0xc0,-123,-984)==(flags==3 || flags==19));
    }
    assert(!fresh_result(8,true,19,0xc1,0,0));
    assert(!fresh_result(8,true,19,0xc0,-2048,0));
    assert(!fresh_result(8,true,19,0xc0,0,INT32_MAX));
    assert(!fresh_result(8,true,19,0xc0,44,-352));
    assert(!fresh_result(1,true,3,0x90,2,1));
    puts("65536 timer phases and ADC faults,missed and repeated ticks stale results rail codes and overrun denied");
    int16_t ma=0;
    for (uint32_t ref=0;ref<=UINT16_MAX;++ref) {
        uint16_t inv=reciprocal(ref);
        if (ref<2353 || ref>2563) {
            assert(!inv);
            continue;
        }
        assert(inv==((1UL<<27)+ref/2)/ref);
        for (int32_t code=0;code<4096;++code) {
            if (code<2048) {
                int32_t e=cell_voltage(code,inv)*(int32_t)ref-code*51450;
                assert(e>=-2*(int32_t)ref && e<=2*(int32_t)ref);
            }
            for (int scale=12000;scale<=30000;scale+=18000) {
                int32_t e=wide(code,ref,inv,scale)*(int32_t)ref-(code-(int32_t)(ref/2))*scale;
                assert(e>=-3*(int32_t)ref && e<=3*(int32_t)ref);
            }
        }
        for (int32_t sum=-30400;sum<=30400;++sum) {
            int n=8;
            assert(chopped(sum/2,sum/2-sum,n,inv,&ma));
            int32_t e=ma*(int32_t)ref*2*n-sum*1500;
            assert(e>=-2*(int32_t)ref*2*n && e<=2*(int32_t)ref*2*n);
            if (sum>=-15200 && sum<=15200) {
                n=4;
                assert(chopped(sum/2,sum/2-sum,n,inv,&ma));
                e=ma*(int32_t)ref*2*n-sum*3750;
                assert(e>=-2*(int32_t)ref*2*n && e<=2*(int32_t)ref*2*n);
            }
            if ((sum>=-2400 && sum<=2400))
                assert(e>=-0.55*(int32_t)ref*2*n && e<=0.55*(int32_t)ref*2*n);
        }
    }
    puts("211 reference codes all cell wide and burst results,rounded reciprocal and bounded fixed-point conversions");
    for (int offset=-28;offset<=28;++offset) {
        for (int signal=-164;signal<=164;++signal) {
            assert(chopped(8*(signal+offset),8*(-signal+offset),8,reciprocal(2458),&ma));
            int32_t residual = (int32_t)ma*2458-1500L*signal;
            assert(residual>=-1310 && residual<=1310);
            assert(chopped(4*(signal+offset),4*(-signal+offset),4,reciprocal(2458),&ma));
            residual = (int32_t)ma*2458-3750L*signal;
            assert(residual>=-1310 && residual<=1310);
        }
        assert(restored(16+offset,-16+offset,&ma) && ma==16);
        assert(restored(offset,offset,&ma) && ma==0);
    }
    assert(!chopped(300,300,8,reciprocal(2458),&ma));
    assert(!chopped(0,0,8,0,&ma));
    assert(!restored(120,120,&ma));
    assert(!restored(-14,14,&ma));
    puts("57 differential offsets and 329 signals per path,common offset removed only if stationary between opposed bursts");
}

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

static void trained(void)
{
    active();
    s.cold_ma = 65;
    for (int i = 0; i < 3; ++i) {
        s.zero = true; tick(10);
        assert(!g.locked);
        s.zero = false; tick(10);
    }
    assert(g.locked && g.state == COLD);
}

static void released(void)
{
    trained();
    s.zero = true; tick(10);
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
    tick(319);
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
    idle(H_HEAD); tick(34); s.cold_ma=0; tick(1); rejected("one missing ARM conversion");
    idle(H_HEAD); tick(84); s.total_ma=40; tick(1); rejected("single frozen total during challenge");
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
    active(); tick(23000); rejected("button held beyond diagnostic deadline");
    active(); s.live = false; tick(1); rejected("power lost during hold");
    active(); s.zero = true; tick(1); rejected("lock pulse under starter load");
    active(); s.press = false; tick(1); rejected("early release even after live current");
    active(); s.cold_ma = 50; s.zero = true; tick(13); rejected("static high lock");
    active(); s.cold_ma = 50; s.zero = true; tick(7); s.zero = false; tick(1);
    rejected("short lock high");
    active(); s.cold_ma = 50; s.zero = true; tick(10); s.zero = false; tick(7);
    s.zero = true; tick(1); rejected("short lock low");
    trained(); s.press = false; tick(1); rejected("no two-report lock dwell");
    trained(); tick(3); rejected("frozen lock after challenge");
    trained(); s.live = false; tick(1); rejected("lost live during lock");
    trained(); s.cold_ma = 251; tick(1); rejected("load resumes after transfer");
    active(); s.post = false; tick(1); rejected("hard trip observed");
    released(); s.hp = false; tick(1000); rejected("weld positive");
    released(); s.hn = false; tick(1000); rejected("weld negative");
    released(); s.zero = false; s.live = true; tick(1000); rejected("backfed dock");
    released(); s.zero = false; tick(100); rejected("unpowered witness after release");
    released(); s.cold_ma = 5; tick(1000); rejected("positive current at release");
    released(); s.cold_ma = -5; tick(1000); rejected("negative current at release");
    trained(); s.zero = true; tick(10); s.press = false; tick(1);
    s.hp = s.hn = true; s.cold_ma = 0; tick(760);
    rejected("PX live stuck high masks quiet");
    completed(); s.press = true; tick(1); rejected("repeat start after handoff");
    completed(); s.zero = false; tick(1); rejected("loss of V5 in operation");
    completed(); s.key = NO_KEY; tick(1); rejected("invalid key in operation");
    completed(); s.post_live = false; tick(1); rejected("post loss with latch high");
    completed(); s.arm = true; tick(1); rejected("repeat ARM");
    completed(); tick(90000); assert(g.state == RUN);
    puts("H head challenge then stable release,conditional run report");
    armed(L_REMOTE); s.live = true; tick(300); assert(g.state == RUN);
    puts("L run only after local V5,conditional run report");
    s.live = false; tick(1); rejected("remote local rail lost");
    armed(H_REMOTE); s.live = true; tick(300); assert(g.state == RUN);
    puts("H remote after local V5,conditional run report");
}

static void pulse_train(void)
{
    int accepted=0, refused=0;
    for (int high=1; high<=16; ++high) {
        for (int low=1; low<=16; ++low) {
            active();
            s.cold_ma=50;
            for (int k=0; k<6; ++k) {
                s.zero=true; tick(high);
                s.zero=false; tick(low);
            }
            if (high>=8 && high<=12 && low>=8 && low<=12) {
                assert(g.state==COLD && g.locked && g.lock_age==18);
                ++accepted;
            } else {
                assert(g.state==LOCK && !g.pilot);
                ++refused;
            }
        }
    }
    assert(accepted==25 && refused==231);
    puts("256 lock high and low combinations,25 bounded and 231 rejected");
}

/* The pressure pilot and the powered voltage witness cross independent
 * barriers. Compare their *samples*. An earlier analog edge between polls
 * cannot be distinguished from a concurrent edge. */
static void opened(void)
{
    trained();
    s.zero=true;
    tick(8);
    assert(g.lock_age==18 && g.locked);
    s.press=s.live=s.zero=false;
    s.cold_ma=0;
}

static void release_edges(void)
{
    active(); s.press=s.live=false; s.cold_ma=0; tick(1);
    rejected("simultaneous loss before lock");
    trained(); s.zero=true; tick(7); assert(g.lock_age==17);
    s.press=false; tick(1); rejected("opening sample cannot finish lock");
    trained(); s.zero=true; tick(7); s.press=s.live=s.zero=false;
    tick(1); rejected("early concurrent loss at 17 ticks");
    opened(); s.post=false; tick(1); rejected("concurrent post loss");
    opened(); s.cold_ma=121; tick(1); rejected("concurrent high branch load");
    opened(); s.hp=true; tick(1); rejected("positive home before first break");
    opened(); s.hn=true; tick(1); rejected("negative home before first break");
    opened(); tick(1); s.live=true; tick(1); rejected("live returns after concurrent loss");
    opened(); tick(94); assert(g.state==RELEASE); tick(1);
    rejected("concurrent unpowered witness persists");
    opened(); tick(1); s.press=true; tick(1); rejected("pilot bounces after concurrent loss");
    opened(); tick(1); s.hp=s.hn=s.zero=true;
    tick(319); assert(g.state==RELEASE); s.zero=false; tick(1);
    rejected("last quiet sample missing");
    /* Validate the final prior sample, first released sample, persistence
     * and fresh host state for every possible transmit-byte phase. */
    for (int offset=0;offset<7;++offset) {
        active();
        monitor m={.key=H_HEAD,.state=COLD};
        evidence e={true,true,true,false,false,false};
        uint8_t p[7];
        bool permit=false;
        for (int t=0;t<515;++t) {
            if (t>=28 && t<128) {
                s.cold_ma=65;
                e.held_proved=e.lock_cold=e.run_valid=true;
                s.zero=((t-28)%20)<10;
            } else if (t==128) {
                s.cold_ma=0;
                s.press=s.live=s.zero=false;
            } else if (t==165) s.hp=s.hn=s.zero=true;
            tick(1);
            assert(g.state==(t<128? COLD : t<484? RELEASE : RUN));
            if (t%7==offset) {
                frame(p,&g,m.next);
                monitor bad=m;
                evidence f=e;
                f.lock_cold=false;
                if (g.state==RELEASE)
                    assert(!observe(&bad,p,f) && bad.failed);
                assert(observe(&m,p,e));
            }
            permit=power_allowed(&m,e,1);
            assert(permit==(m.state==RUN && m.count==2));
            if (t<491) assert(!permit);
        }
        assert(permit && !m.failed);
    }
    puts("all 7 report phases on concurrent loss,only fresh ordered released reports authorize");
}

static void sampling(void)
{
    const int periods[]={952,1000,1053};
    const int delays[]={-1100,-500,-1,0,1,218,500,1053,1500};
    int prior=0, same=0, later=0;
    for (int high=8;high<=12;++high) for (int low=8;low<=12;++low) {
        int period=high+low;
        active();
        s.cold_ma=65;
        for (int n=0;n<6*period;++n) {
            s.zero=n%period<high;
            tick(1);
        }
        assert(g.lock_age==18 && g.locked);
        for (int phase=0;phase<period;++phase) {
            guard held=g;
            sample last=s;
            for (unsigned k=0;k<sizeof periods/sizeof *periods;++k) {
                int us=periods[k];
                /* d is the elapsed time since the pilot opened at t=0.
                 * The prior PRESS-high sample was at t=d-us. */
                for (int d=0;d<us;d+=100) {
                    for (unsigned j=0;j<sizeof delays/sizeof *delays;++j) {
                        int lag=delays[j];
                        g=held; s=last;
                        s.live=lag>d-us;
                        s.zero=s.live && phase<high;
                        tick(1);
                        if (!s.live) {
                            assert(g.state==LOCK && !g.pilot);
                            s.press=false; tick(2);
                            assert(g.state==LOCK);
                            ++prior;
                            continue;
                        }
                        s.press=false;
                        s.cold_ma=0;
                        s.live=lag>d;
                        s.zero=s.live && (phase+1)%period<high;
                        tick(1);
                        assert(g.state==RELEASE && !g.fire_edge);
                        if (s.live) ++later;
                        else ++same;
                        /* Instant voltage decay cannot imply instant home. */
                        for (int n=1;n<=2;++n) {
                            s.live=lag>d+n*us;
                            s.zero=s.live && (phase+1+n)%period<high;
                            tick(1);
                        }
                        assert(!s.live && !s.zero && g.lost_live);
                        tick(30);
                        s.hp=s.hn=s.zero=true;
                        tick(319); assert(g.state==RELEASE);
                        tick(1); assert(g.state==RUN);
                    }
                }
            }
            g=held; s=last;
            s.zero=phase<high;
            tick(1);
        }
    }
    assert(prior==23000 && same==72000 && later==44500);
    puts("139500 sampled release offsets,23000 prior losses rejected 72000 concurrent and 44500 later require fresh quiet");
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

static void semantic_frames(void)
{
    uint8_t p[7];
    guard packet = {.state=RUN,.key=H_HEAD,.seen_live=true,.locked=true};
    for (int total=-128; total < 128; ++total) {
        for (int branch=-128; branch<128; ++branch) {
            packet.post_ma=total*125;
            packet.branch_ma=branch;
            frame(p,&packet,0);
            bool valid = total >= -2 && total <= 120 && branch >= -4 && branch <= 4;
            assert(receive(p,0,H_HEAD,RUN) == valid);
            packet.state = RELEASE;
            frame(p,&packet,0);
            valid = total >= -2 && total <= 120 && branch >= -120 && branch <= 120;
            assert(receive(p,0,H_HEAD,RELEASE) == valid);
            packet.state = COLD;
            packet.locked = false;
            packet.branch_ma = branch*125;
            frame(p,&packet,0);
            valid = total >= -2 && total <= 120 && branch >= -1 &&
                    branch <= 92 && branch <= total+7;
            assert(receive(p,0,H_HEAD,COLD) == valid);
            packet = (guard){.state=RUN,.key=H_HEAD,.seen_live=true,.locked=true};
        }
    }
    packet.branch_ma = 2000;
    frame(p,&packet,0);
    assert(p[5] == 127 && !receive(p,0,H_HEAD,RUN));
    packet = (guard){.state=RUN,.key=L_REMOTE,.post_ma=10125};
    frame(p,&packet,0);
    assert(!receive(p,0,L_REMOTE,RUN));
    packet.post_ma = 9000;
    frame(p,&packet,0);
    assert(receive(p,0,L_REMOTE,RUN));
    packet.state = RELEASE;
    frame(p,&packet,0);
    assert(!receive(p,0,L_REMOTE,RELEASE));
    puts("196608 CRC-correct current tuples plus saturation,implausible states and current denied");
}

static void host(void)
{
    monitor m = {.key=H_HEAD, .state=COLD, .next=254};
    evidence e = {true,true,true,false,false,false};
    guard packet = {.state=COLD,.key=H_HEAD,.seen_live=true,.post_ma=3000,.branch_ma=2900};
    uint8_t p[7];
    for (int i=0; i<8; ++i) {
        packet.state = i<4 ? COLD : i<6 ? RELEASE : RUN;
        if (i==2) {
            packet.locked = true;
            packet.branch_ma = 0;
        }
        frame(p,&packet,m.next);
        monitor fault = m;
        if (i==2) {
            assert(!observe(&fault,p,e) && fault.failed);
            e.held_proved = e.lock_cold = e.run_valid = true;
            assert(!observe(&fault,p,e));
        }
        if (i==3) {
            packet.state = RELEASE;
            uint8_t other[7];
            frame(other,&packet,m.next);
            assert(!observe(&fault,other,e));
            packet.state = COLD;
        }
        if (i==4) {
            packet.state = RUN;
            uint8_t other[7];
            frame(other,&packet,m.next);
            assert(!observe(&fault,other,e));
            packet.state = RELEASE;
        }
        assert(observe(&m,p,e));
        assert(power_allowed(&m,e,7) == (i==7));
    }
    for (int i=0; i<6; ++i) {
        monitor fault = m;
        evidence f = e;
        bool *signals[] = {&f.stop_a_ok,&f.stop_b_ok,&f.post_ok,&f.held_proved,&f.lock_cold,&f.run_valid};
        *signals[i] = false;
        assert(!power_allowed(&fault,f,0) && fault.failed);
        assert(!power_allowed(&fault,e,0));
    }
    assert(power_allowed(&m,e,11));
    assert(!power_allowed(&m,e,1) && m.failed);
    puts("host independent LOCK and proof expiry,no conversion on frames alone");
}

int main(void)
{
    puts("case,result");
    registers();
    diagnostic();
    vectors();
    pulse_train();
    release_edges();
    sampling();
    semantic_frames();
    host();
    stream();
    assert(tests >= 40);
    return 0;
}
