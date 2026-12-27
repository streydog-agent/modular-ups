#include "handoff.h"
#include <assert.h>
#include <stdio.h>

static bool playback(int event, int dt)
{
    host_guard h = {.frames={.key=H_HEAD,.state=COLD,.next=237}};
    uint8_t data[7], idx = 237;
    const int lock = 530, proven = 540, release = 750;
    for (int t=0; t<1400; ++t) {
        int decay=release+dt;
        readback s = {.post=true,.clk=true,.dc=true,.arm_a=true,.arm_b=true,
            .edm_a=true,.edm_b=true,.cut_a_ok=true,.cut_b_ok=true,
            .cold_ready=t<lock,.cold_open=t>=lock && t<decay,
            .n_proof=t>=lock && t<decay,.lock=t>=lock,.valid=t>=proven,
            .train=t>=proven && (t-proven)%20<10};
        bool request = t>=130;
        bool packet=t%7==0;
        guard g={.key=H_HEAD,.state=t<release ? COLD : t<release+326 ? RELEASE : RUN,
                 .seen_live=true,.locked=t>=proven+54};
        switch (event) {
        case 1:s.cold_open=true;break;
        case 2:s.n_proof=false;break;
        case 3:if(t==600) s.lock=false;break;
        case 4:if(t==1108) s.post=false;break;
        case 5:if(t==1245) s.edm_a=false;break;
        case 6:if(t==560) s.edm_b=false;break;
        case 7:if(t==700) s.arm_b=false;break;
        case 8:if(t==1301) s.cut_a_ok=false;break;
        case 9:if(t==635) s.clk=false;break;
        case 10:if(t==811) s.dc=false;break;
        case 11:if(t==777) s.valid=false;break;
        case 12:if(t>=proven) s.train=true;break;
        case 13:if(t>=release) s.n_proof=true;break;
        case 14:if(t>=release+350) packet=false;break;
        case 15:if(t==1190) --idx;break;
        case 16:if(t==600) s.n_proof=false;break;
        case 17:if(t==860) s.cold_ready=true;break;
        case 18:if(t==1302) s.cold_open=true;break;
        case 19:if(t==1145) request=false;break;
        case 20:if(t==730) s.arm_a=false;break;
        case 21:if(t==880) s.cut_b_ok=false;break;
        case 22:if(t>=proven+60) g.state=RELEASE;break;
        case 23:if(t>=release) g.state=RUN;break;
        case 24:if(t>=proven && t<decay) s.valid=false;break;
        }
        if(packet) frame(data,&g,idx++);
        observe_head(&h,s,request,packet?data:NULL);
        if (h.clear) assert(t>release+326 && h.invite);
        if (h.frames.failed) {
            assert(!h.clear && !h.invite);
            return false;
        }
    }
    return h.clear;
}

int main(void)
{
    for (int skew=-20;skew<=20;++skew) {
        assert(playback(0,skew));
        for(int event=1;event<=24;++event)
            assert(!playback(event,skew));
    }
    puts("T4/S4 link: 41 release offsets and 984 single-defect refusals.");
}
