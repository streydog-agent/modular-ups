/* T4 loads and measurements, adapted from ../transfer/dynamics.py for a
   closed-loop source. All verdicts refer to offline observables only. */
#ifndef UPS_TRANSFER_H
#define UPS_TRANSFER_H
#include "plant.h"
#define GAIN (48./201.)

static double receiver(const double *p, double dv) {
    return fmin(p[ctrl_supply]-.05,fmax(.05,.1*p[ctrl_supply]+GAIN*(dv+p[receiver_error])));
}

static double high_root(double v, double r, double w) {
    return .5*(v+sqrt(fmax(0.,v*v-4.*r*w)));
}

static void feed(const double *p, T4 *d, double t, double bus) {
    double lim=p[run_limit], path=p[run_path], ep=d->primary;
    double r=p[pri_esr], watts=p[dc_load];
    if (p[mode]!=2.) {
        d->amps=(bus-ep+r*watts/fmax(d->vin,30.))/(path+r);
        d->amps=fmax(0.,d->amps);
        d->vin=high_root(ep+r*d->amps,r,watts);
        return;
    }
    double elapsed=t-p[event_us]-p[gap];
    double on=d->order>=0. ? elapsed-d->order-p[gate]+p[gap] : -1.;
    double shunt=lim*fmin(1.,fmax(0.,on/p[ramp_up]));
    double active=lim*fmin(1.,fmax(0.,elapsed/5.));
    double pre=p[precharge];
    /* Active current cap plus staged shunt and precharge path.
       Equal ESR and path-current KCL to first order in each microstep. */
    double trial=high_root(ep+r*active,r,watts);
    double a=active;
    if (bus-path*active<trial+pre*fmax(0.,active-shunt)) {
        double rp=path*r/(path+r);
        trial=high_root(rp*(ep/r+bus/path),rp,watts);
        a=(bus-trial)/path;
        if (a>shunt && on<p[ramp_up]) {
            rp=(path+pre)*r/(path+pre+r);
            trial=high_root(rp*(ep/r+(bus+pre*shunt)/(path+pre)),rp,watts);
            a=(bus+pre*shunt-trial)/(path+pre);
        }
        if (a<0.) { a=0.; trial=high_root(ep,r,watts); }
    }
    d->amps=a;
    d->vin=trial;
    d->resistor=fmax(0.,a-shunt);
}

static void witness(const double *p, T4 *d, double t, double bus) {
    double t0=t-p[event_us], dv=bus-d->vin;
    double drop=p[precharge]*d->resistor, supply=p[ctrl_supply];
    if (p[mode]!=2. || d->code || t0<0.) return;
    if (d->vin<9. || d->vin>75.) d->code=1;
    else if (bus<46. || bus>50.) d->code=2;
    else if (d->amps>11.0001 || d->over>1980.) d->code=3;
    else if (t0>9650. && d->proved<0.) d->code=4;
    else if (t0>16343. && d->valid<0.) d->code=5;
    else if (d->valid>=0. && fabs(dv)>.30) d->code=6;
    if (d->order>=0. && d->proved<0. && t0>=d->order+p[final_gate] && drop<=.27)
        d->proved=t0;
    if (t0+1.e-8<d->trig) return;
    d->trig+=p[detect];
    double sample=(d->sense-.1*supply)/GAIN;
    ++d->n;
    if (d->n>=3 && d->order<0.) {
        if (d->amps<.05 || drop<=.28 || d->n>145) d->code=7;
        else if (sample<=11.1) {
            if (sample<10.38 || d->amps<2.55 || d->amps>4.00) d->code=8;
            else if ((sample-p[receiver_error]+.16)*GAIN+.1*supply>
                     supply*18.7/28.7-.010) d->code=9;
            d->order=t0+p[cross];
        }
    }
    if (d->order>=0. && d->valid<0.) {
        double dt=t0-(d->order-p[cross]);
        if (dt>114.*p[detect]) d->code=10;
        if (dt>=60.*p[detect] && drop<=.26 && sample>=-.1 && sample<=.215 &&
            d->amps>=.45 && d->amps<=2.31)
            ++d->held;
        else d->held=0;
        if (d->held==5) {
            if (d->proved<0. || (sample-p[receiver_error]+.16)*GAIN+.1*supply>
                            supply*10./83.2-.006) d->code=11;
            else d->valid=t0;
        }
    }
    if (d->valid>=0. && (sample<-.10 || sample>.215)) d->code=12;
}
#endif
