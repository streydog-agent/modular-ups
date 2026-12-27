#include "replay_path.h"
#include "review.h"
#include <assert.h>
#include <stdio.h>

/* Artificial limits only. Distinguish a retained zero-policy source from a lost position. */
static Node nodes[3];
static Evidence sample[3];
static DPBinding fixed[3];
static DPProof vote[3];
static uint8_t packet[48];

static void put(unsigned pos, unsigned value, unsigned bytes) {
    for(unsigned j=0;j<bytes;j++) packet[pos+j]=(uint8_t)(value>>(8*j));
}
static void seal(void) {put(44,crc32c(packet,44),4);}
static DPReview fixture(unsigned vacant) {
    DPReview r;
    put(0,2,4); put(4,1,2); put(6,7u^vacant,2); put(8,vacant,2); put(42,4,1);
    for(unsigned i=0;i<3;i++) {
        bool hole=vacant&(1u<<i);
        nodes[i]=(Node){.serial=i+1,.calibration=11+i,.firmware=12,.min_mv=20000,.max_mv=24400,
            .max_ma=15000,.slot=i,.pack_id=201+i,.profile_id=77,.policy_revision=1,
            .policy=hole?USER_LIMIT:USE_QUALIFIED,
            .path=REPLAY_PATH,.board={.id=10,.post={12500,13000,16000},.boost={11500,12700,15000},
                    .branch={6500,7200,8400},.power_mode=CURRENT_ONLY}};
        fixed[i]=(DPBinding){i+1,11+i,50+i,253,3,i+1,hole};
        vote[i]=(DPProof){.measured=fixed[i],.session=2,.seq=1,.through_path=true,.isolated=hole,
            .clock=!hole,.standby=hole,.independent_veto=true,.leg1=!hole,.leg2=!hole,
            .balance=!hole,.command_calibrated=!hole,.head_p40=true,
            .history_intact=true,.capture_ns=10099900};
        sample[i]=(Evidence){.serial=i+1,.pack_id=201+i,.profile_id=77,.session=2,.seq=1,.isolated=hole,
            .verified=true,.fresh=true,.characterized_ma=13500,.bms_ma=14000,
            .board_id=10,.policy_revision=1,.age_us=100,.valid_for_us=3000,
            .post={210,400,true},.boost={600,1300,true},.branch={400,850,true},
            .branch_hot_ma=6500,.efficiency_high_permille=1000,.branch_floor_mv=46000,
            .post_low_mv=24000,.loaded_high_mv=24400,.current_low_ma=hole?0:1000,
            .current_high_ma=hole?0:1050,.floor_mv=20000,.margin_mv=200,.resistance_high_mohm=100,
            .wiring_ma=12500,.thermal_ma=12500,.converter_ma=11500,
            .reachable_command_ma=11679,.auxiliary_high_ma=800,.tracking_ma=100,
            .pickup_proven=true,.nontrip_ma=12500,.arrest_ma=13000};
        put(10+2*i,hole?0:4630,2);
    }
    seal();
    assert(dp_bind(&r,nodes,nodes,fixed,3,2,1,true,true));
    return r;
}
static bool frame(DPReview *r) {
    return dp_frame(r,vote,sample,3,packet,48,10000,10100,10,10,true,false,true);
}
static void capture(uint64_t ns) {
    for(unsigned i=0;i<3;i++) vote[i].capture_ns=ns;
}
static void stopped(DPReview *r) {
    assert(r->rx.latched && !authorized_w());
    for(unsigned i=0;i<3;i++) assert(!r->timer_compare[i]);
    assert(!dp_observe(r,vote,3,10150,true));
}
int main(void) {
    for(unsigned m=0;m<7;m++) {
        DPReview r=fixture(m);
        assert(frame(&r));
        for(unsigned i=0;i<3;i++)
            assert(r.timer_compare[i]==((m&(1u<<i))?0:634) && r.rx.nodes[i].slot==i);
        DPReview t=r;
        assert(!dp_observe(&t,vote,3,10101,true)); /* no new independent proof */
        t=r; capture(10105000);
        assert(!dp_observe(&t,vote,3,10104,true)); /* future */
        t=r; capture(10100500);
        assert(!dp_observe(&t,vote,3,10111,true)); /* 10500 ns */
        t=r; capture(12988501);
        assert(dp_observe(&t,vote,3,12999,true));
        capture(12999500);
        assert(!dp_observe(&t,vote,3,13000,true));
        stopped(&t);
        t=r;
        capture(10100500);
        assert(!dp_observe(&t,vote,3,10101,false)); stopped(&t);
        t=r;
        assert(!dp_observe(&t,vote,2,10101,true)); stopped(&t);
        for(unsigned i=0;i<3;i++) {
            for(unsigned k=0;k<13;k++) {
                DPProof before=vote[i];
                switch(k) {
                    case 0:vote[i].measured.position++;break;
                    case 1:vote[i].measured.fb=333;break;
                    case 2:vote[i].leg1=!before.leg1;break;
                    case 3:vote[i].leg2=!before.leg2;break;
                    case 4:vote[i].through_path=false;break;
                    case 5:vote[i].measured.logic_id++;break;
                    case 6:vote[i].independent_veto=false;break;
                    case 7:vote[i].measured.count--;break;
                    case 8:vote[i].seq--;break;
                    case 9:vote[i].isolated=!before.isolated;break;
                    case 10:vote[i].head_p40=false;break;
                    case 11:vote[i].history_intact=false;break;
                    case 12:vote[i].capture_ns--;break;
                }
                t=r;
                assert(!dp_observe(&t,vote,3,10101,true));
                vote[i]=before; stopped(&t);
            }
        }
    }
    DPReview r=fixture(0);
    assert(frame(&r));
    for(unsigned i=0;i<3;i++) sample[i].seq=vote[i].seq=2;
    put(4,2,2);put(10,1000,2);seal();
    capture(11099500);
    assert(dp_frame(&r,vote,sample,3,packet,48,11000,11100,10,10,true,false,true));
    assert(r.rx.old_upper[0]==4730 && r.timer_compare[0]==136);
    r=fixture(0);
    sample[2].pickup_proven=false;
    assert(!frame(&r)); stopped(&r);
    r=fixture(0); put(12,11401,2);seal();
    assert(!frame(&r)); stopped(&r);
    r=fixture(0); packet[10]^=1;
    assert(!frame(&r)); stopped(&r);
    r=fixture(0); fixed[2].fb=333;
    assert(!dp_bind(&r,nodes,nodes,fixed,3,2,1,true,true)); stopped(&r);
    assert(!dp_bind(&r,nodes,nodes,fixed,14,2,1,true,true)); stopped(&r);
    for(unsigned i=0;i<=65535;i++) {
        uint16_t word;
        bool valid=dp_nominal(i,&word);
        printf("%u,%u,%u\n",i,valid,word);
    }
    return 0;
}
