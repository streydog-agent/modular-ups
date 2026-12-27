/* Current loop per U501 channel. The charge coordinates for R528/C516
   in parallel with C517 let us propagate an affine gm current exactly
   on each linear winding segment. See README for timing approximations. */
#include <math.h>
#include "pulse.h"

static inline double comp(const Driver *d, Memory x) {
    return x.main + x.delta * d->cc / (d->cc + d->hf);
}

static void affine(const Driver *d, Memory *x, double a, double b, double span) {
    double sum = d->cc+d->hf, tau = d->rc*d->cc*d->hf/sum;
    double decay = exp(-span/tau);
    x->main += span*(a+b)/(2.*sum);
    x->delta = decay*x->delta + tau/d->hf *
        ((1.-decay)*a + (b-a)*(1.-tau*(1.-decay)/span));
}

/* +/-2 mA transconductance limits are typical, not a guaranteed trip. */
static inline double clip(double x) { return fmin(.002, fmax(-.002,x)); }
static void charge(const Driver *d, Memory *x, double t, double a, double b) {
    if (t<1.e-10) return;
    double first=0., last=1., da=clip(a), db=clip(b);
    if (da==db) {
        affine(d,x,da,db,t);
        return;
    }
    if (da!=a) first=(da-a)/(b-a);
    if (db!=b) last =(db-a)/(b-a);
    if (first>1.e-10) affine(d,x,da,da,first*t);
    if (last-first>1.e-10) affine(d,x,da,db,(last-first)*t);
    if (1.-last>1.e-10) affine(d,x,db,db,(1.-last)*t);
}

/* Positive threshold turns off earlier; a negative time error intentionally
   keeps the synchronous switch on past zero. Negative current then needs a
   real path (in particular LEG_H cannot draw charge backwards through D503). */
Wave pulse(const Driver *d, Memory *x, double vl, double vh, double L,
           double target, double ss) {
    Wave w={0};
    double t=d->period, up=vl/L, down=(vh-vl)/L;
    double a=x->valley, command=target/4., k=d->gain;
    double g0=d->gm*(command-k*a);
    double v0=comp(d,*x);
    double limit=t-.250-.173; /* conservative minimum off + dead time */
    double rise=0.;
    if (fmin(ss,v0)>1.) {
        /* Solve COMP(t)=1+RAMP(t). Safeguard Newton in [0,Dmax*T]. */
        double lo=0., hi=limit;
        rise=fmin(limit,(fmin(ss,v0)-1.)*d->ramp/vh);
        for (int it=0; it<9; ++it) {
            Memory y=*x;
            double g1=d->gm*(command-k*(a+rise*up));
            charge(d,&y,rise,g0,g1);
            double e=exp(-rise/d->ramp), v=comp(d,y);
            double gap=fmin(ss,v)-1.-vh*(1.-e);
            if (fabs(gap)<1.e-7 || (rise==limit && gap>=0.)) break;
            if (gap>0.) lo=rise; else hi=rise;
            double dg=(ss<v?0.:(clip(g1)-y.delta/d->rc)/d->hf)-vh*e/d->ramp;
            double alt=dg<0.? rise-gap/dg:hi;
            rise=(alt>=lo && alt<=hi) ? alt : (lo+hi)*.5;
        }
        rise=fmin(limit,rise+d->latency);
        if (rise<d->pulse) rise=0.;
    }
    double peak=a+up*rise;
    double fall=fmin(t-rise,peak/down);
    double rest=t-rise-fall;
    double low=fmax(0.,peak-down*fall);
    double gp=d->gm*(command-k*peak);
    charge(d,x,rise,g0,gp);
    w.peak_comp=fmax(v0,comp(d,*x));
    charge(d,x,fall,gp,d->gm*(command-k*low));
    charge(d,x,rest,d->gm*command,d->gm*command);
    /* Illustrate a late zero decision. No negative charge benefit. */
    w.reverse=down*fmin(rest,fmax(0.,d->zero));
    x->valley=low;
    w.ton=rise;
    w.fall=fall;
    w.hi=.5*(peak+low)*fall/t;
    w.average=w.hi+.5*(peak+a)*rise/t;
    w.peak=peak;
    w.rms2=((peak*peak+peak*a+a*a)*rise+
        (peak*peak+peak*low+low*low)*fall)/(3.*t);
    return w;
}

void integrate(const Driver *d, Memory *x, double *result, int n, double vl, double vh,
               double L, double target, double ss, double *history) {
    for (int i=0;i<n;i++) {
        Wave w=pulse(d,x,vl,vh,L,target,ss);
        double *p=history?history+i*11:result;
        p[0]=x->main; p[1]=x->delta; p[2]=x->valley;
        p[3]=w.average; p[4]=w.hi; p[5]=w.peak; p[6]=w.ton;
        p[7]=w.fall; p[8]=w.reverse; p[9]=w.rms2; p[10]=w.peak_comp;
    }
}
