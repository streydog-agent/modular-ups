/* Adversarial fixtures only. All current, policy, measurement and clock
   inputs below are synthetic. Tables are generated in a temporary directory. */
#include "replay_path.h"
#include "receipt.h"
#include "vectors.h"

static EvidenceAtEdge edge(unsigned k) {
    return (EvidenceAtEdge){9,k,491,510,578,553,300,true,true,true,true,true,true};
}

static Appointment profile(unsigned n) {
    return (Appointment){.session=9,.next=1,.count=(uint8_t)n,
                         .active=(uint16_t)((1u<<n)-1),.use_witness=true};
}

static void inputs(Node *x, Evidence *e, unsigned n) {
    for(unsigned i=0;i<n;i++) {
        x[i]=(Node){.serial=i+1,.calibration=101+i,.firmware=3,.min_mv=20000,.max_mv=25000,
            .max_ma=15000,.slot=(uint8_t)i,.pack_id=11+i,.profile_id=8,.policy_revision=1,
            .policy=USE_QUALIFIED,.path=REPLAY_PATH,.board={.id=10,.post={12500,13000,16000},
            .boost={11500,12700,15000},.branch={6500,7200,8400},.power_mode=CURRENT_ONLY}};
        e[i]=(Evidence){.serial=i+1,.pack_id=11+i,.profile_id=8,.session=9,.seq=1,
            .verified=true,.fresh=true,.characterized_ma=13500,.bms_ma=14000,
            .board_id=10,.policy_revision=1,.age_us=100,.valid_for_us=5000,
            .post={210,400,true},.boost={600,1300,true},.branch={400,850,true},
            .branch_hot_ma=6500,.efficiency_high_permille=1000,.branch_floor_mv=46000,
            .post_low_mv=24000,.loaded_high_mv=24500,.current_low_ma=1000,.current_high_ma=1100,
            .floor_mv=20000,.margin_mv=200,.resistance_high_mohm=100,.wiring_ma=12500,
            .thermal_ma=12500,.converter_ma=11500,.reachable_command_ma=11679,
            .auxiliary_high_ma=800,.tracking_ma=100,.pickup_proven=true,.nontrip_ma=12500,
            .arrest_ma=13000};
    }
}

/* Include fixture construction in the emulated instruction counts. */
int prepare_trial(unsigned n) {
    if(n!=3 && n!=4 && n!=6) return 0;
    Node nodes[6];
    Evidence proof[6];
    Receiver r;
    inputs(nodes,proof,n);
    Appointment a=profile(n);
    return cold(&r,nodes,nodes,n,9,8,true,true) &&
           reserve(&a,&r,proof,n,limit[n],48,1,10,10);
}
int edge_trial(unsigned n) {
    if(n!=3 && n!=4 && n!=6) return 0;
    Appointment a=profile(n);
    for(unsigned i=0;i<n;i++) a.ceiling[i]=5500;
    a.prepared=true;
    EvidenceAtEdge t=edge(1);
    return compare(&a,&t,request[n],48,tag[n],12);
}
int head_trial(unsigned n) {
    if(n!=3 && n!=4 && n!=6) return 0;
    Appointment a=profile(n);
    uint8_t p[48],m[12];
    uint16_t values[6];
    for(unsigned i=0;i<n;i++) {
        a.ceiling[i]=5500;
        values[i]=5010;
    }
    a.prepared=true;
    if(!encode_trial(&a,values,p,m)) return 0;
#ifdef HOST
    for(unsigned i=0;i<48;i++) if (p[i]!=request[n][i]) return 0;
    for(unsigned i=0;i<12;i++) if (m[i]!=tag[n][i]) return 0;
#endif
    return 1;
}

#ifdef HOST
#include <assert.h>
#include <string.h>
#include <stdio.h>

static bool test(Appointment a, EvidenceAtEdge t, const uint8_t *p, const uint8_t *m) {
    bool ok=compare(&a,&t,p,48,m,12);
    assert(!a.prepared && a.latched!=ok);
    if (!ok) {
        t=edge(1);
        assert(!compare(&a,&t,request[a.count],48,tag[a.count],12));
    }
    return ok;
}

int main(void) {
    for(unsigned n=3;n<=6;n+=n==3?1:2) {
        assert(prepare_trial(n) && edge_trial(n) && head_trial(n));
        Node nodes[6];
        Evidence e[6];
        inputs(nodes,e,n);
        Receiver r;
        assert(cold(&r,nodes,nodes,n,9,8,true,true));
        Appointment a=profile(n);
        assert(reserve(&a,&r,e,n,limit[n],48,1,10,10));
        EvidenceAtEdge t=edge(1);
        assert(test(a,t,request[n],tag[n]));
        assert(!test(a,t,limit[n],tag[n]));
        assert(!test(a,t,request[n],0));
        assert(!test(a,t,above[n],above_tag[n]));
        assert(!test(a,t,inconsistent[n],inconsistent_tag[n]));
        assert(!test(a,t,flags[n],flags_tag[n]));
        assert(!test(a,t,unused[n],unused_tag[n]));
        Appointment direct=a;
        direct.use_witness=false;
        uint8_t p0[48];
        uint16_t vector[6]={5010,5010,5010,5010,5010,5010};
        assert(encode_trial(&direct,vector,p0,0) && !memcmp(p0,request[n],48));
        assert(compare(&direct,&t,p0,48,0,0));
        direct.prepared=true;
        direct.next=65537;
        EvidenceAtEdge old=edge(65537);
        assert(!encode_trial(&direct,vector,p0,0));
        assert(!compare(&direct,&old,p0,48,0,0));
        for(unsigned k=0;k<480;k++) {
            uint8_t p[48],m[12];
            memcpy(p,request[n],48); memcpy(m,tag[n],12);
            uint8_t *q=k<384?p:m;
            q[(k<384?k:k-384)/8]^=(uint8_t)(1u<<(k%8));
            assert(!test(a,t,p,m));
        }
        for(unsigned k=0;k<13;k++) {
            t=edge(1);
            switch(k) {
            case 0:t.issuer=false; break;
            case 1:t.roster=false; break;
            case 2:t.continuous=false; break;
            case 3:t.capture=false; break;
            case 4:t.interlocks=false; break;
            case 5:t.supplies=false; break;
            case 6:t.session--; break;
            case 7:t.epoch++; break;
            case 8:t.ready_us=501; break;
            case 9:t.edge_us=505; break;
            case 10:t.age0_us=580; break;
            case 11:t.age2_us=555; break;
            case 12:t.witness_ns=10500; break;
            }
            assert(!test(a,t,request[n],tag[n]));
        }
        t=edge(1);
        Appointment duplicate=a;
        assert(compare(&duplicate,&t,request[n],48,tag[n],12));
        assert(!compare(&duplicate,&t,request[n],48,tag[n],12));
        /* Boundary fixture. A separate issuer clock now expects 65537.
           The current bytes are identical but the stale tag must fail. */
        a.next=65537;
        assert(!test(a,edge(65537),request[n],tag[n]));
        assert(test(a,edge(65537),request[n],wrapped[n]));
        assert(!test(a,edge(65537),limit[n],wrapped[n]));
        /* An unverified ceiling, age expiry and a vacancy at START fail. */
        for(unsigned k=0;k<4;k++) {
            a=profile(n);
            assert(cold(&r,nodes,nodes,n,9,8,true,true));
            inputs(nodes,e,n);
            if(k==0) e[0].pickup_proven=false;
            if(k==1) e[n-1].age_us=900;
            if(k==2) a.active&=(uint16_t)~1u;
            if(k==3) e[n-1].bms_ma=3500;
            assert(!reserve(&a,&r,e,n,limit[n],48,1,10,10) && a.latched);
        }
        /* A constant aggregate request exercises expansion at unchanged
           nominal power. No support or energy is inferred from the request. */
        inputs(nodes,e,n);
        assert(cold(&r,nodes,nodes,n,9,8,true,true));
        a=profile(n);
        for(unsigned k=1;k<=3;k++) {
            for(unsigned i=0;i<n;i++) e[i].seq=(uint16_t)k;
            /* Keep the previous maximum even while unloading. */
            const uint8_t *high=k==1?limit[n]:k==2?run[n]:0;
            uint8_t p[48],m[12];
            for(unsigned i=0;i<n;i++) vector[i]=(uint16_t)(k==1?5010:k==2?33600/n:0);
            if(k==3) {
                Appointment planned=a;
                planned.prepared=true;
                uint16_t held[6];
                for(unsigned i=0;i<n;i++) held[i]=(uint16_t)(33600/n);
                assert(encode_trial(&planned,held,p,m));
                high=p;
            }
            assert(reserve(&a,&r,e,n,high,48,k,30,100));
            assert(encode_trial(&a,vector,p,m));
            assert(!memcmp(p,k==1?request[n]:k==2?run[n]:off[n],48));
            t=edge(k);
            assert(compare(&a,&t,p,48,m,12));
        }
        assert(r.old_upper[0]==33600/n+100);
        /* A cold isolated pack needs its own zero policy and proofs. */
        inputs(nodes,e,n);
        nodes[1].policy=USER_LIMIT;
        e[1].current_low_ma=e[1].current_high_ma=0;
        e[1].isolated=true;
        assert(cold(&r,nodes,nodes,n,9,8,true,true));
        a=profile(n);
        a.active&=(uint16_t)~2u;
        assert(reserve(&a,&r,e,n,isolated[n],48,1,10,10));
        assert(!test(a,edge(1),request[n],tag[n]));
        assert(!authorized_w());
        printf("PASS %u stations, 480 single-bit changes and cold/expiry/rollover cases\n",n);
    }
}
#else
/* Freestanding emulation only. No vector table, start code or registers. */
#include <stddef.h>
void *memcpy(void *dest,const void *src,size_t n) {
    unsigned char *d=dest;
    const unsigned char *s=src;
    while(n--) *d++=*s++;
    return dest;
}
void *memset(void *dest,int c,size_t n) {
    unsigned char *d=dest;
    while(n--) *d++=(unsigned char)c;
    return dest;
}
#endif
