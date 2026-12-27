/* Inhibited K1 evaluator, integer only. No IO, no authority on a passing row. */
#include "guard.h"

static bool near(uint16_t a,uint16_t b,uint16_t tolerance)
{
    return (a>b ? a-b : b-a)<=tolerance;
}

static bool latch(Guard *g, Reason r)
{
    g->stage=LOCKED;
    g->enable=g->watch=g->arm=g->inject=false;
    g->why=r;
    return false;
}

void begin(Guard *g, Profile p)
{
    *g=(Guard){ .p=p, .stage=DARK, .width=2, .challenge=(p.session&1u) };
    /* Test fixture profiles include independently qualified key and all
     * actual post margins. Arms use mA. The starter branch is a bound
     * outside U531. Any in-run profile or transfer change requires proof. */
    uint32_t other=75u+(p.starter?11229u:0u);
    uint32_t nominal=p.limit>1500?(uint32_t)(p.limit-1500)*10:0;
    if (!p.qualified || !p.session || p.ctr<=21 || p.ctr>790 ||
        p.limit<=1500 || p.limit>2800 || p.key<=1500 || p.key>2800 ||
        p.cap==0 || p.cap>15000 || p.mean==0 || p.starter>1 ||
        nominal+180+200+180+other>p.cap ||
        (uint32_t)p.ctr*1000u>nominal*64u ||
        (uint32_t)p.ctr*1000u<((uint32_t)p.mean+200)*64u ||
        (uint32_t)p.mean+600+180>=nominal ||
        (p.starter && (p.cap!=15000 || p.limit!=1789 || p.key!=2781))) {
        latch(g,UNQUALIFIED);
    }
}

bool review(Guard *g,const Frame *f)
{
    g->watch=g->arm=false;
    if (g->stage==LOCKED) return false;
    if (!f->power || !f->identity) return latch(g,TOKEN);
    if (g->seq>=192000000ul || f->seq!=g->seq++ || f->fresh!=255 || f->age>490) return latch(g,SEQUENCE);
    if (f->edges!=45 || f->lo<93 || f->hi>107 || f->hi<f->lo ||
        f->ticks<4210 || f->ticks>4550 || f->high>f->ticks)
        return latch(g,CAPTURE);
    if (f->supply<3220 || f->supply>3430 || !near(f->ref,3000,15) ||
        !near(f->br,2500,12) || !near(5*f->ref,6*f->br,85))
        return latch(g,BIAS);
    /* Single allowed upward transition, inside one sealed H profile.
     * Both isolation proofs and both real currents must already agree.
     * Keep the external pilot-only hold during settling and renewed proof. */
    if (g->stage==RUN && g->p.starter && f->opened==3) {
        if (!f->seal || f->post>268 || f->current>1768 || f->avg>233 ||
            !near(f->limit,2779,12)) return latch(g,SELECTOR);
        g->p.starter=0;
        g->p.limit=2779;
        g->p.ctr=790;
        g->p.mean=11585;
        g->phase=g->pairs=g->have=0;
        g->settling=72;
    }
    if (!near(f->key,g->p.key,10) || f->opened!=(g->p.starter?0:3))
        return latch(g,SELECTOR);
    if (g->stage!=RUN && f->valid) return latch(g,MIRROR);
    if (g->stage==RUN && !f->valid) return latch(g,MIRROR);
    if (g->stage!=RUN && (f->post>25 || !near(f->current,1500,12)))
        return latch(g,CURRENT);
    if (g->stage==INJECT || g->stage==DRAIN) {
        if (f->seal) return latch(g,SESSION);
    } else {
        if (!f->seal) return latch(g,SESSION);
        if (!near(f->limit,g->p.limit,12)) return latch(g,SELECTOR);
        if (f->oc) return latch(g,PRIMARY);
        if (f->trip) return latch(g,BACKUP);
    }
    /* Every completed frame after the first 45 cycles of a transition is
     * checked. +/-19 ticks/1600 includes asynchronous count quantization.
     * A timer comparison at exactly the mean is outside both windows. */
    uint16_t word=g->p.ctr+(g->challenge?21:-21);
    if (g->phase) {
        uint32_t seen=1600ul*f->high;
        if (seen<(uint32_t)(word-19)*f->ticks || seen>(uint32_t)(word+19)*f->ticks)
            return latch(g,WRONG_PWM);
    }
    if (++g->phase==g->width) {
        if ((g->stage==PROVE || g->stage==RUN) && g->have && g->settling<=36) {
            int16_t dv=(int16_t)f->set-(int16_t)g->prior;
            if ((g->challenge?dv:-dv)<5) return latch(g,STALE);
            if (g->pairs<16) ++g->pairs;
        }
        g->have=(g->stage==PROVE || g->stage==RUN);
        g->prior=f->set;
        g->phase=0;
        g->challenge^=1;
        /* Independent dwell challenge, 90 or 135 periods for each plateau.
         * This is a liveness test. Identity and replay protection are
         * independent prerequisites at LOCAL_PROFILE, never inferred here. */
        if (++g->step%2==0)
            g->width=2+((g->p.session>>((g->step/2)%8))&1);
    }
    if (g->age<65535) ++g->age;
    switch (g->stage) {
    case DARK:
        if (f->avg>25) return latch(g,FAILED_TEST);
        if (g->age==80) {
            g->enable=true;
            g->inject=true;
            g->stage=INJECT;
            g->age=0;
        }
        break;
    case INJECT:
        if (g->age>=5) {
            if (!f->oc || !f->trip || f->avg<1860 || f->avg>2120 ||
                f->limit>1400 || f->valid) return latch(g,FAILED_TEST);
            g->heard=1;
        }
        if (g->age==6) {
            g->stage=DRAIN;
            g->inject=false;
            g->age=0;
        }
        break;
    case DRAIN:
        if (g->age>=30) {
            if (!g->heard || f->oc || f->trip || f->avg>25 ||
                !near(f->limit,g->p.limit,12)) return latch(g,FAILED_TEST);
            g->stage=PROVE;
            g->age=0;
        }
        break;
    case PROVE:
    case RUN: {
        uint16_t mv=(uint16_t)(((uint32_t)g->p.ctr*25u+8u)/16u);
        if (g->settling) {
            if (f->post>268 || f->current>1768 || f->avg>233 ||
                f->set<226 || f->set>mv+38) return latch(g,CURRENT);
            if (g->settling==1 && g->pairs<12) return latch(g,STALE);
            --g->settling;
        }
        if (g->settling<=36 && !near(f->set,mv,38)) return latch(g,ANALOG);
        if (f->current<1485 || f->current>g->p.limit ||
            !near(f->current,1500+f->post,32) || f->avg>f->set+5)
            return latch(g,CURRENT);
        if (g->stage==PROVE && (f->avg>25 || f->valid)) return latch(g,FAILED_TEST);
        /* Settled disagreement, including an open averaging resistor,
         * must disappear inside 8.2 ms. Also reject demand with a blind
         * U531 comparator once independent readback reaches its limit. */
        if (!near(f->avg,f->post,45)) {
            if (++g->max_age>18) return latch(g,ANALOG);
        } else g->max_age=0;
        if (g->stage==PROVE && g->age>=80) {
            if (g->pairs<12) return latch(g,STALE);
            g->stage=RUN;
            g->arm=true;
        }
        g->watch=true;
        break;
    }
    default: return latch(g,SEQUENCE);
    }
    return true;
}
