/* One central controller. All arguments are simulation stimuli. */
#ifndef UPS_DISPATCH_H
#define UPS_DISPATCH_H
#include "plant.h"

static double fraction(const double *p, double t) {
    if (t<p[event_us]) return p[watts0]/450.;
    double x=p[rise_us]>0.?fmin((t-p[event_us])/p[rise_us],1.):1.;
    return (p[watts0]+x*(p[watts1]-p[watts0]))/450.;
}

/* A bounded mean load forecast. The real controller needs independent
   load permission, calibration and time alignment before using it. */
static double predict(const double *p, double tt) {
    if (p[mode]==2.) {
        if (tt < p[event_us]+p[gap]) return p[pilot_floor]*48.3;
        if (tt < p[event_us]+p[gap]+p[pilot_raise_us]) return p[pilot_rise_w];
        return p[dc_load]+48.3*p[line_bias]+.25;
    }
    double x=fraction(p,tt), v=450.*x/p[inv_eta];
    double mean=v+p[idle_w]*(1.-x);
    return p[dc_load]+p[ext_w]+.4+mean+
           p[ac_wire]*(mean*mean+.5*v*v)/(47.*47.);
}

/* 8 + 1/3 samples at 1 ms and 60 Hz, or 16 + 2/3 at 500 us.
   A bounded look-back on measurements, no knowledge of the next sample. */
static double average(const double *a, int head_ix, double width) {
    double sum=0.;
    while (width>1.) { sum+=a[head_ix]; head_ix=(head_ix+1)%32; width-=1.; }
    return sum+width*a[head_ix];
}

static void command(Module *u, double aim) {
    /* 160 MHz TIM1, ARR=1599. First floor in mA per v4, then in counts.
       A separately qualified calibration sets effective full scale. */
    u->command=floor(fmin(fmax(aim,0.),u->cap)*1e3+1.e-8)*.001;
    u->next=floor(u->command*1600./11.67970+1.e-8)*11.67970/1600.;
}

static void init_control(const double *p, Module *m, Control *c, double power,
                         double target, double sum) {
    c->target=target;
    c->avg=c->last_meas=c->target+p[meter_error];
    c->request=c->feed=power;
    double base=power-p[dc_load]-p[ext_w]-.4;
    for (int i=0;i<32;i++) { c->a[i]=c->avg; c->b[i]=base; }
    /* Back-calculated, steady initialization. At a cold ramp the PI starts
       at zero. Never track an old session through a reset. */
    for (int i=0;i<3;i++) {
        command(m+i,m[i].cap*fmin(1.,power/sum));
        m[i].ref=m[i].next;
        m[i].duty=m[i].ref;
    }
}

static void dispatch(const double *p, double t, Module *m, Control *c,
                     double power, double sum) {
    double dt=p[frame_us]*1.e-6;
    double width=1./(F_LINE*dt);
    c->head=(c->head+31)%32;
    c->a[c->head]=c->last_meas;
    c->b[c->head]=power;
    c->avg=average(c->a,c->head,width)/width;
    double mass=p[test_mass]*1.e-6*48.1;
    double kp=TAU*p[fb_hz]*mass;
    double ki=TAU*p[zero_hz]*kp;
    double error=c->target-c->avg;
    double ft=p[mode]==0. ? p[dc_load]+p[ext_w]+.4+
        average(c->b,c->head,width)/width : predict(p,t+p[ff_lead]);
    if (p[mode]==3.) {
        double a=2.*cos(TAU*F_LINE*dt);
        double b=c->b[(c->head+1)%32], prior=c->b[(c->head+2)%32];
        double raw=(power-a*b+prior)/(2.-a);
        /* A 2x crest is a conditional bound for the measured DC
           profile. The raw 3-tap predictor can reverse on the second
           sample after a discontinuity, especially near a crest. */
        raw=fmax(.5*power,raw);
        ft=p[dc_load]+p[ext_w]+.4+fmin(506.,fmax(0.,raw));
    }
    c->feed=ft*p[ff_scale];
    double raw=c->feed+kp*error+c->integral;
    double factor=fmin(1.,fmax(0.,raw/sum));
    double allocated=0.;
    int blocked=0;
    for (int i=0;i<3;i++) {
        double desired=factor*m[i].cap;
        double move=p[slope]*dt*1.e3;
        double slew=fmin(fmax(desired,m[i].command-move),m[i].command+move);
        if ((desired-slew)*error>1.e-9) blocked=1;
        command(m+i,slew);
        allocated+=m[i].nominal*m[i].command;
    }
    c->request=allocated;
    c->clipped=(blocked || raw>sum || raw<0.);
    /* Conditional integration on attained slew and both hard rails.
       Hardware hard stop, stale data and loss take priority elsewhere. */
    if (!blocked && !((raw>=sum && error>0.) || (raw<=0. && error<0.)))
        c->integral=fmin(.35*sum,fmax(-.35*sum,c->integral+ki*dt*fmin(.18,fmax(-.18,error))));
}
#endif
