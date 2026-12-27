/* Cold self-tests with synthetic data in stack memory only.
   No acceptance of a real or persistent profile. */
#include "replay_path.h"
#include "monitor.h"

static Shot token(unsigned i,unsigned side,enum mode mode) {
    Shot x={.start_us=i*5000u,.token=i,.falling_us=3000u+100u*side,
            .edges=1,.high_before=true,.high_after=true,.unchanged=true,
            .rail=true,.flushed=true,.on_time=true,
            .code=mode==B?809370:mode==T?4192206:0};
    for (unsigned j=0;j<4;j++) x.readback[j]=registers[mode][j];
    return x;
}
static uint32_t clamps(void) {
    const uint32_t ids[2]={5,7};
    Calibration k[2]={{5,1,0,0,0,0,9980,20000},{7,1,0,0,0,0,9980,20000}};
    Shot shots[2]={token(0,0,Z),token(0,1,Z)};
    Monitor m;
    if (begin(&m,k,ids,shots,false) || !m.latched) return 0;
    if (!begin(&m,k,ids,shots,true)) return 0;
    static const enum mode order[]={C,C,B,B,C,C,T,T};
    for (unsigned i=1;i<=16;i++) {
        for (unsigned j=0;j<2;j++) shots[j]=token(i,j,order[(i-1)%8]);
        if (!acquire(&m,shots) || check_age(&m,i*5000u)!=(i==16u)) return 1;
    }
    if (!check_age(&m,129999u) || check_age(&m,130000u) || !m.latched) return 3;
    return 7;
}
static uint32_t commands(void) {
    const Node x={.serial=1,.pack_id=201,.profile_id=77,.calibration=45,.firmware=12,
        .min_mv=10400,.max_mv=31500,.max_ma=15000,.policy_revision=1,
        .policy=USER_LIMIT,.programmed_ma=7000,
        .path=REPLAY_PATH,.board={.id=11,.post={14000,14500,16100},.boost={12000,12700,15000},
                .branch={7000,7200,8400},.power_mode=CURRENT_ONLY}};
    Node invalid=x;
    invalid.profile_id=0;
    Receiver r;
    if (cold(&r,&x,&invalid,1,9,8,true,true) || !r.latched) return 0;
    Evidence e={.serial=1,.pack_id=201,.profile_id=77,.session=9,.seq=1,.verified=true,
        .fresh=true,.board_id=11,.policy_revision=1,.age_us=100,.valid_for_us=3000,
        .post={210,400,true},.boost={600,1300,true},.branch={400,850,true},
        .characterized_ma=12000,.bms_ma=14000,.post_low_mv=24000,.loaded_high_mv=24400,
        .current_high_ma=850,.floor_mv=10400,.margin_mv=200,.resistance_high_mohm=100,
        .wiring_ma=13000,.thermal_ma=12500,.converter_ma=11500,.reachable_command_ma=11000,
        .auxiliary_high_ma=800,.tracking_ma=100,.branch_hot_ma=6500,.efficiency_high_permille=1000,
        .branch_floor_mv=46000,.pickup_proven=true,.nontrip_ma=5662,.arrest_ma=6981};
    unsigned flags=8u;
    for (unsigned i=0;i<4;i++) {
        if (!cold(&r,&x,&x,1,9,8,true,true)) return flags;
        uint8_t p[48]={9,0,0,0,1,0,1};
        p[42]=4;
        unsigned cmd=(i==1)?4763u:4762u;
        p[10]=(uint8_t)cmd;
        p[11]=(uint8_t)(cmd>>8);
        uint32_t crc=crc32c(p,44);
        for (unsigned j=0;j<4;j++) p[44+j]=(uint8_t)(crc>>(8*j));
        e.pickup_proven=i!=3;
        bool inspected=inspect(&r,&e,1,p,48,i==2?3000:1,1,1,true,false);
        if (inspected!=(i==0) || r.latched==inspected) return flags;
        flags|=16u<<i;
    }
    return flags;
}
uint32_t diagnostics(void) {
    if (crc32c((const uint8_t *)"123456789",9)!=0xe3069283u) return 0;
    return clamps()|commands();
}
