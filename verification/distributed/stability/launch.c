/* Reuse the integrator and the exact per-leg turn-on comparator. At startup
   with Vh <= Vl the upper interval may RAISE current. pulse.c assumes a
   positive demagnetizing slope. Preserve that path unmodified once valid. */
#include "../../outer-loop/pulse.c"

Wave boot_pulse(const Driver *d,Memory *u,double vl,double vh,double l,
                double cmd,double ss,double body) {
    if (vl<vh) return pulse(d,u,vl,vh,l,cmd,ss);
    /* Compute low time with the actual RAMP voltage and same clipped gm. */
    const double t=d->period, start=u->valley;
    double v=comp(d,*u);
    double ton=0., g=d->gm*(.25*cmd-d->gain*start);
    if (fmin(ss,v)>1.) {
        double lo=0., hi=t-.423;
        for (unsigned j=0;j<32;j++) {
            double mid=.5*(lo+hi);
            Memory tmp=*u;
            charge(d,&tmp,mid,g,g-d->gm*d->gain*mid*vl/l);
            if (fmin(ss,comp(d,tmp))>1.+vh*(1.-exp(-mid/d->ramp))) lo=mid;
            else hi=mid;
        }
        ton=fmin(t-.423,lo+d->latency);
        if (ton<d->pulse) ton=0.;
    }
    /* Trial A keeps the upper conducting while current exists. Trial B
       restores a body drop whenever the lower drive skipped this period. */
    double peak=start+ton*vl/l, free=t-ton;
    double slope=(vl-vh-(ton==0.?body:0.))/l;
    if (peak<=0.) free=0.;
    else if (slope<0.) free=fmin(free,-peak/slope);
    double end=fmax(0.,peak+slope*free);
    double gp=d->gm*(.25*cmd-d->gain*peak);
    double ge=d->gm*(.25*cmd-d->gain*end);
    charge(d,u,ton,g,gp);
    charge(d,u,free,gp,ge);
    charge(d,u,fmax(0.,t-ton-free),ge,ge);
    u->valley=end;
    Wave w={0};
    w.hi=.5*(peak+end)*free/t;
    w.average=w.hi+.5*(start+peak)*ton/t;
    w.peak=fmax(end,peak);
    w.rms2=(ton*(start*start+start*peak+peak*peak)
           +free*(peak*peak+peak*end+end*end))/(3*t);
    w.ton=ton;
    w.fall=free;
    return w;
}
