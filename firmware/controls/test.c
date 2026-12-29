#include "interlock.h"
#include "replay_path.h"
#include "monitor.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static Shot good(enum mode m, unsigned t) {
    Shot s={.start_us=5000u*t,.token=t,.code=m==B?809370:m==T?4192206:0,
        .falling_us=3100,.edges=1,.rail=true,.flushed=true,.high_before=true,
        .high_after=true,.unchanged=true,.on_time=true};
    memcpy(s.readback,registers[m],4);
    return s;
}
static void adc(void) {
    Calibration k[2]={{5,1,0,0,0,0,9980,20000},{7,1,0,0,0,0,9980,20000}};
    uint32_t id[]={5,7};
    Shot z[]={good(Z,0),good(Z,0)};
    Monitor m;
    assert(!begin(&m,k,id,z,false));
    z[1].code=15000;
    assert(!begin(&m,k,id,z,true));
    z[1]=good(Z,0); k[1].serial=5;
    assert(!begin(&m,k,id,z,true));
    k[1].serial=7; assert(begin(&m,k,id,z,true));
    for (unsigned t=1;t<=16;t++) {
        enum mode mode=((enum mode[]){C,C,B,B,C,C,T,T})[m.slot];
        Shot p[]={good(mode,t),good(mode,t)};
        for(unsigned side=0;side<2;side++) for(unsigned i=0;i<14;i++) {
            Shot q[]={p[0],p[1]};
            Shot *s=q+side;
            switch(i) {
                case 0:s->edges=2;break;
                case 1:s->edges=0;break;
                case 2:s->falling_us=2799;break;
                case 3:s->falling_us=3451;break;
                case 4:s->token--;break;
                case 5:s->high_after=false;break;
                case 6:s->rail=false;break;
                case 7:s->unchanged=false;break;
                case 8:s->readback[2]^=1;break;
                case 9:s->code=-8388608;break;
                case 10:s->code=8388607;break;
                case 11:s->start_us-=5000;break;
                case 12:s->flushed=false;break;
                case 13:s->on_time=false;break;
            }
            Monitor f=m;
            assert(!acquire(&f,q) && !acquire(&f,p) && f.latched);
        }
        if(t%2==0) {
            for(unsigned i=0;i<2;i++) {
                Monitor f=m;
                Shot q[]={p[0],p[1]};
                q[i].code=mode==T?2792499:mode==C?7400000:0;
                assert(!acquire(&f,q));
                if(mode==B) {
                    f=m; q[i].code=1300000;
                    assert(!acquire(&f,q));
                }
                if(m.slot==5) {
                    f.challenge_uv[i]=300000; assert(!acquire(&f,q));
                    f=m; q[i].code=700000; /* bracket moves >5 mV */
                    assert(!acquire(&f,q));
                }
            }
        }
        assert(acquire(&m,p));
        assert(check_age(&m,5000*t)==(t==16));
    }
    assert(m.ntc_ohm[1]>=9998 && m.ntc_ohm[1]<=10002);
    assert(check_age(&m,129999) && !check_age(&m,130000));
    puts("PASS dual clamp 2 frames, 448 token fault injections, bracket, challenge, NTC and expiry");
}
static void put(uint8_t *p, uint32_t x, unsigned n) {
    for(unsigned i=0;i<n;i++) p[i]=(uint8_t)(x>>(i*8));
}
static void seal(uint8_t *p) { put(p+44,crc32c(p,44),4); }
/* Synthetic evidence. Match the previous 216 W example without defining a
   global cap or inferring any real battery's capability. */
static Node station(unsigned i) {
    return (Node){.serial=i+1,.calibration=45,.firmware=12,.min_mv=20000,.max_mv=24400,
                  .max_ma=15000,.slot=i,.pack_id=201+i,.profile_id=77,
                  .policy_revision=1,.policy=USE_QUALIFIED,
                  .path=REPLAY_PATH,.board={.id=10,.post={10000,11000,15000},.boost={11000,12000,15500},
                          .branch={7000,7200,8400},.power_mode=PHYSICAL_POWER,.power_mw=216000}};
}
static Evidence sample(Node n) {
    return (Evidence){.serial=n.serial,.pack_id=n.pack_id,.profile_id=n.profile_id,
        .verified=true,.fresh=true,.characterized_ma=12000,.bms_ma=14000,
        .board_id=n.board.id,.policy_revision=n.policy_revision,.age_us=100,.valid_for_us=3000,
        .post={210,400,true},.boost={600,1300,true},.branch={400,850,true},
        .branch_hot_ma=6500,.efficiency_high_permille=1000,.branch_floor_mv=46000,
        .post_low_mv=24000,.loaded_high_mv=n.max_mv,.current_low_ma=1000,.current_high_ma=1050,.floor_mv=20000,
        .margin_mv=200,.resistance_high_mohm=100,
        .wiring_ma=11000,.thermal_ma=10000,.converter_ma=10000,
        .reachable_command_ma=10000,.auxiliary_high_ma=800,.tracking_ma=100};
}
static void snapshot(const Receiver *r, Evidence *samples) {
    for(unsigned i=0;i<r->n;i++) {
        samples[i]=sample(r->nodes[i]);
        /* Ideal synthetic pickup, separate from the tolerance fixture below. */
        samples[i].pickup_proven=true;
        samples[i].nontrip_ma=samples[i].arrest_ma=
            r->nodes[i].policy==USER_LIMIT?r->nodes[i].programmed_ma:12000;
        samples[i].session=r->session;
        samples[i].seq=(uint16_t)(r->seq+1u);
    }
}
static void current(void) {
    Node n=station(0);
    Evidence e=sample(n);
    CurrentBudget b=budget(&n,&e);
    assert(b.battery_ma==12000 && b.system_ma==9652 && b.post_ma==9652 &&
           b.boost_ma==8852 && b.command_ma==8752);
    /* Strong pack, less auxiliary draw and no 9 A scheduling cap. */
    n.min_mv=15000; n.max_mv=18000;
    e.post_low_mv=17500; e.loaded_high_mv=18000; e.floor_mv=15000;
    e.auxiliary_high_ma=300;
    b=budget(&n,&e);
    assert(b.post_ma==10000 && b.command_ma==9600);
    e.characterized_ma=6000;
    assert(budget(&n,&e).command_ma==5600);
    e.bms_ma=5200;
    assert(budget(&n,&e).command_ma==4800);
    e.thermal_ma=4100;
    assert(budget(&n,&e).command_ma==3700);
    e.wiring_ma=3750;
    assert(budget(&n,&e).command_ma==3350);
    e.converter_ma=2900;
    assert(budget(&n,&e).command_ma==2800);
    e.reachable_command_ma=2400;
    assert(budget(&n,&e).command_ma==2400);
    e.floor_mv=17200; /* 1 A now + 100 mV / 100 mOhm = 2 A total */
    assert(budget(&n,&e).post_ma==2000 && budget(&n,&e).command_ma==1600);
    e.floor_mv=17301;
    assert(!budget(&n,&e).command_ma);
    e=sample(n); e.floor_mv=15000; e.post_low_mv=17500;
    n.min_mv=17200;
    assert(budget(&n,&e).post_ma==2000);
    n.min_mv=15000;
    n.max_ma=5800;
    assert(budget(&n,&e).command_ma==4900);
    assert(!budget(NULL,&e).command_ma && !budget(&n,NULL).command_ma);
    for(unsigned k=0;k<30;k++) {
        Evidence f=e;
        switch(k) {
        case 0:f.verified=false;break;
        case 1:f.fresh=false;break;
        case 2:f.pack_id++;break;
        case 3:f.profile_id++;break;
        case 4:f.resistance_high_mohm=0;break;
        case 5:f.auxiliary_high_ma=5700;break;
        case 6:f.characterized_ma=0;break;
        case 7:f.branch_hot_ma=0;break;
        case 8:f.current_high_ma=5801;break;
        case 9:f.post_low_mv=n.max_mv+1;break;
        case 10:f.serial++;break;
        case 11:f.margin_mv=UINT16_MAX;break;
        case 12:f.current_high_ma=999;break;
        case 13:f.post_low_mv=14999;break;
        case 14:f.revoked=true;break;
        case 15:f.age_us=f.valid_for_us;break;
        case 16:f.valid_for_us=0;break;
        case 17:f.policy_revision++;break;
        case 18:f.efficiency_high_permille=1001;break;
        case 19:f.efficiency_high_permille=0;break;
        case 20:f.board_id++;break;
        case 21:f.post.ac_rms_ma=n.board.post.rms_ma;break;
        case 22:f.boost.above_mean_ma=n.board.boost.peak_ma;break;
        case 23:f.branch.ac_rms_ma=n.board.branch.rms_ma;break;
        case 24:f.isolated=true;break;
        case 25:f.post.verified=false;break;
        case 26:f.boost.verified=false;break;
        case 27:f.branch.verified=false;break;
        case 28:f.branch_floor_mv=45999;break;
        case 29:f.branch_floor_mv=50001;break;
        }
        assert(!budget(&n,&f).command_ma);
    }

    /* Check the tightest whole mA at every voltage. No step at 22 or 24.4 V. */
    for(unsigned j=0;j<3;j++) {
        n=station(0); n.min_mv=10400;
        e=sample(n); e.floor_mv=10400; e.post_low_mv=10400;
        e.current_low_ma=e.current_high_ma=1000; e.margin_mv=0;
        n.max_ma=((unsigned[]){20000,6700,9500})[j];
        n.board.power_mw=((uint32_t[]){216000,208000,UINT32_MAX})[j];
        unsigned watts=j==2?6500*46:n.board.power_mw;
        unsigned previous=10000;
        for(unsigned v=10400;v<=31500;v++) {
            n.max_mv=31500; e.loaded_high_mv=v;
            e.post_low_mv=v;
            b=budget(&n,&e);
            unsigned expected=n.max_ma<10000?n.max_ma:10000;
            unsigned sag=1000+(v-10400)*10;
            if(sag<expected)expected=sag;
            unsigned total=b.command_ma+900;
            assert(total<=expected && (total-800)*v<=watts*1000);
            assert(total+1>expected || (total-799)*v>watts*1000);
            if(v>=11301)assert(previous>=b.command_ma && previous-b.command_ma<=1);
            previous=b.command_ma;
        }
    }
    puts("PASS pack, sag, thermal, wiring, hardware range, invalid evidence and 63303 current limits");
}

static bool receive(Receiver *r, const uint8_t *p) {
    Evidence e[16]; snapshot(r,e);
    return inspect(r,e,r->n,p,48,2999,59,299,true,false);
}
static void can(void) {
    assert(crc32c((const uint8_t *)"123456789",9)==0xe3069283u);
    Node n[16];
    Receiver r;
    for (unsigned i=0;i<16;i++) n[i]=station(i);
    assert(!cold(&r,n,n,16,7,7,true,true));
    assert(!cold(&r,n,n,16,8,7,false,true));
    assert(!cold(&r,n,n,16,8,7,true,false));
    for (unsigned i=0;i<16;i++) {
        Node x[16]; memcpy(x,n,sizeof x);
        x[i].firmware++;
        assert(!cold(&r,n,x,16,8,7,true,true));
        x[i]=n[(i+1)%16];
        assert(!cold(&r,n,x,16,8,7,true,true));
    }
    assert(cold(&r,n,n,16,8,7,true,true));
    uint8_t p[48]={8,0,0,0,1,0,1};
    p[42]=4; put(p+10,8752,2); seal(p);
    Evidence e[16]; snapshot(&r,e);
    for (unsigned bit=0;bit<384;bit++) {
        Receiver f=r;
        p[bit/8]^=1u<<(bit%8);
        assert(!receive(&f,p));
        p[bit/8]^=1u<<(bit%8);
        assert(!receive(&f,p));
    }
    for(unsigned i=0;i<5;i++) {
        Receiver f=r;
        assert(!inspect(&f,e,16,p,i==0?47:48,i==1?3000:0,i==2?60:0,i==3?300:0,i!=4,false));
    }
    for(unsigned j=0;j<6;j++) {
        Receiver f=r;
        uint8_t q[48]; memcpy(q,p,48);
        q[((int[]){0,4,6,8,42,43})[j]]^=1;seal(q);
        assert(!receive(&f,q));
    }
    assert(receive(&r,p)); Receiver f=r;
    assert(!receive(&f,p)); /* replay */
    p[4]=2;put(p+10,8753,2);seal(p); f=r;assert(!receive(&f,p));
    put(p+10,0,2);put(p+6,0,2);seal(p);
    assert(receive(&r,p) && r.old[0]==8752);
    p[4]=3;seal(p);
    snapshot(&r,e);
    assert(inspect(&r,e,16,p,48,0,0,0,true,true) && !r.old[0]);
    put(p+6,65535,2);p[4]=4;
    for(unsigned i=0;i<16;i++) put(p+10+2*i,8752,2);
    seal(p);f=r;assert(!receive(&f,p)); /* total */
    for(unsigned i=0;i<16;i++) put(p+10+2*i,7000,2);
    seal(p);f=r;assert(!receive(&f,p)); /* 2771.84 W but far tap too high */
    for(unsigned i=0;i<16;i++) put(p+10+2*i,5000,2);
    seal(p);assert(receive(&r,p));
    r.seq=65535; p[4]=0; seal(p);assert(receive(&r,p));
    assert(!authorized_w());
    puts("PASS receive only, CRC-32C and 384 single-bit errors, age, latch, wrap, ACK, roster, decay, current, total and path vetoes");
}
static void changing_limits(void) {
    Node nodes[2]={station(0),station(1)};
    nodes[0].min_mv=nodes[1].min_mv=15000;
    nodes[0].max_mv=nodes[1].max_mv=31500;
    Receiver r;
    Node wrong[2]={nodes[0],nodes[1]};
    wrong[1].pack_id++;
    assert(!cold(&r,nodes,wrong,2,8,7,true,true));
    wrong[1].pack_id=wrong[0].pack_id;
    assert(!cold(&r,wrong,wrong,2,8,7,true,true));
    assert(cold(&r,nodes,nodes,2,8,7,true,true));
    Evidence e[2]; snapshot(&r,e);
    for(unsigned j=0;j<2;j++) {
        e[j].post_low_mv=17500; e[j].loaded_high_mv=18000;
        e[j].floor_mv=15000;
    }
    e[1].nontrip_ma=e[1].arrest_ma=e[1].characterized_ma=5000;
    uint8_t p[48]={8,0,0,0,1,0,3};
    p[42]=4;
    /* Two different sources in one frame. */
    put(p+10,9100,2); put(p+12,4100,2); seal(p);
    for(unsigned k=0;k<13;k++) {
        Receiver f=r;
        Evidence q[2]={e[0],e[1]};
        switch(k) {
        case 0:q[1].fresh=false;break;
        case 1:q[1].serial++;break;
        case 2:q[1].seq++;break;
        case 3:q[0].session--;break;
        case 4:q[0].pack_id++;break;
        case 5:q[1].characterized_ma--;break;
        case 6:q[0].loaded_high_mv=31501;break;
        case 7:q[0].loaded_high_mv=16999;break;
        case 8:q[0].profile_id++;break;
        case 9:q[0].auxiliary_high_ma++;break;
        case 10:q[1].revoked=true;break;
        case 11:q[1].board_id++;break;
        case 12:q[0].policy_revision++;break;
        }
        assert(!inspect(&f,q,2,p,48,0,0,0,true,false) && f.latched);
        assert(!inspect(&f,e,2,p,48,0,0,0,true,false));
    }
    assert(inspect(&r,e,2,p,48,0,0,0,true,false));
    e[0].seq=e[1].seq=p[4]=2;
    put(p+10,0,2); put(p+12,0,2); put(p+6,0,2); seal(p);
    Receiver f=r;
    /* Fresh evidence reduces the permissible draw while a previous command
       can still be active. Even a zero request must latch a hard stop. */
    e[1].characterized_ma=4900;
    assert(!inspect(&f,e,2,p,48,0,0,0,true,false) && f.latched);
    f=r; e[1].characterized_ma=5000;
    e[0].loaded_high_mv=24400;
    assert(!inspect(&f,e,2,p,48,0,0,0,true,false) && f.latched);
    e[0].loaded_high_mv=17500; e[0].tracking_ma=50;
    e[0].efficiency_high_permille=910; e[0].branch_floor_mv=47500;
    assert(inspect(&r,e,2,p,48,0,0,0,true,false));
    assert(r.old_upper[0]==9200 && r.old_high_mv[0]==18000 && r.old_efficiency[0]==1000 && r.old_floor_mv[0]==46000);
    e[0].seq=e[1].seq=p[4]=3; seal(p);
    f=r; e[0].auxiliary_high_ma=801;
    assert(!inspect(&f,e,2,p,48,0,0,0,true,true) && f.latched);
    e[0].auxiliary_high_ma=800;
    assert(inspect(&r,e,2,p,48,0,0,0,true,true));
    assert(!r.old_upper[0] && !r.old_high_mv[0]);
    puts("PASS mixed packs, pack identity, stale evidence, reduced limits, recovery voltage and decay");
}
static void board_limits(void) {
    Node n=station(0);
    n.board=(BoardSpec){.id=11,.post={15000,15500,19000},.boost={14000,14500,17000},
                        .branch={7500,7600,9000},.power_mode=CURRENT_ONLY};
    Evidence e=sample(n);
    e.wiring_ma=e.thermal_ma=15000;
    e.converter_ma=e.reachable_command_ma=14000;
    CurrentBudget b=budget(&n,&e);
    assert(b.post_ma==12000 && b.command_ma==11100 && b.branch_mw==299000);
    assert(b.boost_ma*e.loaded_high_mv>240000000u);
    n.policy=USER_LIMIT;
    n.programmed_ma=UINT16_MAX;
    assert(budget(&n,&e).command_ma==11100); /* A program cannot increase capability. */
    n.programmed_ma=4500;
    assert(budget(&n,&e).command_ma==3600);
    n.programmed_ma=0;
    assert(!budget(&n,&e).command_ma && !budget(&n,&e).isolated);
    n.policy=USE_QUALIFIED;

    /* Exact 3-4-5 triangle, independent RMS and peak on all three paths. */
    BoardSpec spec=n.board;
    n.board.post.rms_ma=10000;
    e.post.ac_rms_ma=6000;
    assert(budget(&n,&e).post_ma==8000);
    e.post.ac_rms_ma=6001;
    assert(budget(&n,&e).post_ma==7999);
    n.board.post.peak_ma=7400;
    assert(budget(&n,&e).post_ma==7000);
    n.board=spec; e.post.ac_rms_ma=210;
    n.board.boost.rms_ma=10000;
    e.boost.ac_rms_ma=6000;
    assert(budget(&n,&e).boost_ma==8000);
    n.board.boost.peak_ma=8300;
    assert(budget(&n,&e).boost_ma==7000);
    n.board=spec; e.boost.ac_rms_ma=600;
    n.board.branch.rms_ma=6000;
    e.branch.ac_rms_ma=3600;
    assert(budget(&n,&e).branch_mean_ma==4800);
    n.board.branch.peak_ma=5300;
    assert(budget(&n,&e).branch_mean_ma==4450);
    n.board=spec; e.branch.ac_rms_ma=400;
    e.branch_hot_ma=5400;
    assert(budget(&n,&e).command_ma==10080);
    e.branch_floor_mv=48000;
    assert(budget(&n,&e).command_ma==10522);
    e.branch_floor_mv=46000;
    e.efficiency_high_permille=970;
    b=budget(&n,&e);
    assert(b.command_ma==10395 && b.branch_mw==248400);
    assert((uint64_t)b.boost_ma*24400*970 <= (uint64_t)b.branch_mw*1000000u);
    assert((uint64_t)(b.boost_ma+1)*24400*970 > (uint64_t)b.branch_mw*1000000u);

    /* A missing review of independent power constraints cannot select current-only. */
    n.board.power_mode=0;
    assert(!budget(&n,&e).command_ma);
    n.board.power_mode=PHYSICAL_POWER;
    assert(!budget(&n,&e).command_ma);
    n.board.power_mw=180000;
    assert(budget(&n,&e).branch_mw==180000);
    n.board.power_mode=CURRENT_ONLY;
    assert(!budget(&n,&e).command_ma);
    puts("PASS simultaneous post, boost and output mean, RMS and peak, thermal, efficiency and optional physical power");
}

static void programmed_packs(void) {
    Node n[2]={station(0),station(1)};
    n[0].policy=n[1].policy=USER_LIMIT;
    n[0].programmed_ma=6000;
    n[1].programmed_ma=0;
    Receiver r;
    for (unsigned j=0;j<8;++j) {
        Node x[2]={n[0],n[1]};
        switch(j) {
        case 0:x[0].programmed_ma++;break;
        case 1:x[0].policy_revision++;break;
        case 2:x[1].policy=USE_QUALIFIED;break;
        case 3:x[0].board.post.mean_ma++;break;
        case 4:x[0].board.boost.rms_ma++;break;
        case 5:x[1].board.branch.peak_ma++;break;
        case 6:x[0].board.power_mw++;break;
        case 7:x[1].board.id++;break;
        }
        assert(!cold(&r,n,x,2,8,7,true,true));
    }
    assert(cold(&r,n,n,2,8,7,true,true));
    Evidence e[2]; snapshot(&r,e);
    uint8_t p[48]={8,0,0,0,1,0,1};
    p[42]=4;
    put(p+10,5100,2);seal(p);
    Receiver f=r;
    assert(!inspect(&f,e,2,p,48,0,0,0,true,false));
    e[1].isolated=true;
    f=r;
    assert(!inspect(&f,e,2,p,48,0,0,0,true,false)); /* residual current */
    e[1].current_low_ma=e[1].current_high_ma=0;
    f=r;
    assert(inspect(&f,e,2,p,48,0,0,0,true,false));
    f=r;
    put(p+10,5101,2);seal(p);
    assert(!inspect(&f,e,2,p,48,0,0,0,true,false));
    put(p+10,5100,2); put(p+6,3,2);seal(p);
    assert(!inspect(&r,e,2,p,48,0,0,0,true,false));
    puts("PASS pack-bound cold program, board substitutions, zero with isolation proof, one-mA overrequest");
}

static void aggregate_overflow(void) {
    /* Three individually valid arithmetic extremes would wrap a uint32_t
       accumulator below the trunk limit. These are synthetic stress inputs. */
    Node n[3];
    for (unsigned i=0;i<3;i++) {
        n[i]=station(i);
        n[i].max_mv=30000;
        n[i].max_ma=UINT16_MAX;
        Rating high={UINT16_MAX,UINT16_MAX,UINT16_MAX};
        n[i].board=(BoardSpec){.id=998,.post=high,.boost=high,.branch=high,.power_mode=CURRENT_ONLY};
    }
    Receiver r;
    assert(cold(&r,n,n,3,8,7,true,true));
    Evidence e[3]; snapshot(&r,e);
    uint8_t p[48]={8,0,0,0,1,0,7};p[42]=4;
    for (unsigned i=0;i<3;i++) {
        e[i].post_low_mv=29000;
        e[i].wiring_ma=e[i].thermal_ma=e[i].converter_ma=e[i].reachable_command_ma=
            e[i].characterized_ma=e[i].bms_ma=e[i].branch_hot_ma=UINT16_MAX;
        e[i].arrest_ma=e[i].nontrip_ma=UINT16_MAX;
        assert(budget(n+i,e+i).command_ma>50000);
        put(p+10+2*i,50000,2);
    }
    seal(p);
    assert(!inspect(&r,e,3,p,48,0,0,0,true,false));
    puts("PASS 4.509 kW synthetic aggregate overflow rejected");
}

static void pickup(void) {
    /* Reproduce the Control C 7 A synthetic pack study. Compare both sides. */
    Node n=station(0);
    n.policy=USER_LIMIT; n.programmed_ma=7000;
    Receiver r;
    assert(cold(&r,&n,&n,1,8,7,true,true));
    Evidence e; snapshot(&r,&e);
    e.nontrip_ma=5662; e.arrest_ma=6981;
    uint8_t p[48]={8,0,0,0,1,0,1};
    p[42]=4;
    for(unsigned j=0;j<6;j++){
        Receiver f=r; Evidence q=e;
        if(j==1)q.pickup_proven=false;
        if(j==2)q.arrest_ma=7001;
        if(j==3)q.nontrip_ma=7000;
        if(j==4)q.current_high_ma=5663;
        put(p+10,j==5?4763:4762,2); seal(p);
        assert(inspect(&f,&q,1,p,48,0,0,0,true,false)==(j==0));
    }
    puts("PASS total pack pickup, readback loss, late arrest and early trip, one-mA boundary");
}

static void path_inputs(void) {
    Node n[2]={station(0),station(1)}, scan=n[0];
    Receiver r;
    Evidence e=sample(n[0]);
    scan.path=(PathSpec){0};
    assert(!cold(&r,&scan,&scan,1,8,7,true,true));
    assert(!budget(&scan,&e).command_ma);
    scan=n[0]; scan.path.loop_uohm++;
    assert(!cold(&r,n,&scan,1,8,7,true,true));
    n[1].path.command_us--;
    assert(!cold(&r,n,n,2,8,7,true,true));
    /* An alternate verified window can straddle the former fixture bounds. */
    n[0].max_mv=32000; e.branch_floor_mv=45000;
    assert(!budget(n,&e).command_ma);
    n[0].path.post_max_mv=32000;
    assert(!budget(n,&e).command_ma);
    n[0].path.bus_min_mv=45000;
    assert(budget(n,&e).command_ma);
    uint8_t p[48]={8,0,0,0,1,0,1};
    p[42]=4; put(p+10,1000,2); seal(p);
    for(unsigned i=0;i<4;i++) {
        Node t=n[0];
        if(i==1)t.path.export_mw=1;
        if(i==2)t.path.rise_uv=1;
        if(i==3)t.path.command_us=1;
        assert(cold(&r,&t,&t,1,8,7,true,true));
        snapshot(&r,&e);
        assert(inspect(&r,&e,1,p,48,1,0,0,true,false)==(i==0));
    }
}
uint32_t diagnostics(void);

static void end_loop(void) {
    for (unsigned mask=0; mask<8; ++mask) {
        for (uint16_t code=0; code<4096u; ++code) {
            /* 70 to 76 percent of 12-bit full scale, inclusive. */
            bool pass=mask==7 && 100u*code>=70u*4095u && 100u*code<=76u*4095u;
            assert(end_loop_ok(mask&1u,mask&2u,mask&4u,code)==pass);
        }
    }
    assert(!end_loop_ok(true,true,true,UINT16_MAX));
}

static void heartbeat(void) {
    uint32_t last=UINT32_MAX;
    assert(take_progress(&last,0,0,0)); /* wrap */
    assert(!take_progress(&last,0,0,0)); /* same work twice */
    assert(!take_progress(&last,1,0,0)); /* DMA still running, control stalled */
    assert(!take_progress(&last,1,1,0)); /* output update missing */
    assert(!take_progress(&last,2,2,2)); /* dropped epoch */
    assert(last==0);
    assert(take_progress(&last,1,1,1));
    assert(!take_progress(&last,1,1,1));
    assert(take_progress(&last,2,2,2));
}

int main(void) {
    heartbeat();
    end_loop();
    assert(diagnostics() == 0xffu && !authorized_w());
    path_inputs(); adc(); current(); pickup(); board_limits(); programmed_packs(); aggregate_overflow();
    changing_limits(); can(); return 0;
}
