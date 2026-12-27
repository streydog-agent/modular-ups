/* Distributed, nonlinear averaged plant. The complete switching waveform
   sets the two phase currents every cycle. Faster substeps carry the
   cycle averages into the head, cables, selector and regulated loads. */
#include <math.h>
#include <stddef.h>
#include <string.h>
#include "plant.h"
#define TAU 6.283185307179586
#define F_LINE 120.
#include "dispatch.h"
#include "transfer.h"

static void excite(Module *u, const Driver *d, const double *p, int i, double ss) {
    double v=u->low-.015*u->avg*.5;
    double vh=u->hv+.50;
    double reg=1.-exp(-10./p[command_rc]);
    double mean=u->duty+(u->ref-u->duty)*(1.-reg*p[command_rc]*.1);
    u->duty+=(u->ref-u->duty)*reg;
    u->excitation=fmax(0.,mean*u->duty_gain);
    double gain=u->excitation*.5;
    Wave x=pulse(d,&u->leg[0],v,vh,p[L10+10*i],gain,ss);
    Wave y=pulse(d,&u->leg[1],v,vh,p[L20+10*i],gain,ss);
    if (ss<8.) {
        for (int q=0;q<2;q++)
            u->leg[q].main=fmin(u->leg[q].main,ss-u->leg[q].delta*d->cc/(d->cc+d->hf));
    }
    u->pulse_peak=fmax(x.peak,y.peak);
    u->on=fmin(x.ton,y.ton);
    u->valley=fmax(u->leg[0].valley,u->leg[1].valley);
    u->avg=x.average+y.average;
    u->peakbar=fmax(x.average,y.average);
    u->leg_rms=sqrt(fmax(x.rms2,y.rms2));
    u->high=(x.hi+y.hi)*u->eff;
    u->q_in=v*u->avg-vh*(x.hi+y.hi);
}

static void battery(Module *u, const double *p, int i, double h, double t) {
    const double *s=p+pack0+10*i;
    /* Charge and flux equations, implicit series RL and damped input bank.
       The .075 A upstream burden is seen by the pack, not by L501/502. */
    double r=s[1]+s[4], k=s[5]/h, z=p[input_esr]+h/p[input_bulk];
    double ib=(k*u->ib+s[0]-u->vpol-r*.075-u->ein+z*u->avg)/(k+r+z);
    /* Physically open source, not an ideal short or a conducting BMS.
       A separate energy bound takes cable and switch interruption. */
    int open=t>=p[stop_us]+((((int)p[lost] & (1<<i)))?0.:p[front_stop]);
    if (open) ib=0.;
    double through=open ? 0. : ib+.075;
    u->ib=ib; u->post_amps=through;
    u->vpol+=(s[2]*through-u->vpol)*h/(s[3]+h);
    u->post=s[0]-s[1]*through-u->vpol;
    u->ein+=h*(ib-u->avg)/p[input_bulk];
    u->low=u->ein+p[input_esr]*(ib-u->avg);
}

/* Signed P2. Auxiliary currents are allocated per downstream station even
   if its export path is empty. Use magnetic coupling for AC in network.py. */
static void lines(const double *p, Module *m, double v) {
    double curr[3]={m[0].output,m[1].output,m[2].output};
    double sum=curr[0]+curr[1]+curr[2];
    v+=p[head_path]*sum;
    for (int i=0;i<3;i++) {
        v+=p[segment]*(2.*sum-(3-i)*p[aux_per_tap]);
        m[i].tap=v;
        sum-=curr[i];
    }
}

static double base_estimate(const double *p, Module *u, int k, T4 *d) {
    const double *s=p+pack0+10*k;
    u->post=s[0]; u->eff=p[efficiency];
    u->nominal=s[7]; u->cap=s[6];
    u->duty_gain=1.+p[total_tracking]/11.6797;
    if (p[mode]==2.) d->primary=high_root(p[cold_post]-.035*((((int)p[mask])&1)?5.5+.075:.075)
                                         -.12*.135,.12,p[dc_load]);
    else d->primary=high_root(p[head_start],p[run_path],p[dc_load]);
    d->vin=d->primary;
    d->order=d->proved=d->valid=-1.;
    d->sense=receiver(p,p[head_start]-d->primary);
    d->trig=p[detect];
    return u->nominal*u->cap;
}

typedef struct {
    double bus_v, bank_v, ac_v, ac_e, inverter, dc, total, residual;
} Head;

static void solve(const double *p, Module *m, T4 *d, Head *a,
                  double t, double h, double demand) {
    double g=p[link_l]/h, z=p[local_esr]+h/p[local_bulk];
    double zi=p[ac_esr]+h/fmax(1.,p[ac_bulk]), l=p[ac_ind]/h;
    double b=a->bus_v, inv=a->inverter, pin=a->ac_v;
    double jp[3]={m[0].output,m[1].output,m[2].output};
    double src=0., sink=0., current=0.;
    int abort=p[mode]==2. && t>=p[stop_us]+p[abort_us];
    int raw_loss=t>=p[stop_us] && ((int)p[lost]&1) && t<p[event_us];
    if (p[mode]==2. && raw_loss) abort=1;
    int standby=p[mode]==2. && t<p[event_us] && !abort;
    for (int n=0;n<24;++n) {
        double old=b, prev=pin;
        lines(p,m,b);
        src=0.;
        for (int i=0;i<3;i++) {
            Module *u=m+i;
            if (!((int)p[mask] & (1<<i))) continue;
            /* A departed branch is not a reachable store. Independent
               branch barriers isolate the remaining capacitors by export_stop. */
            if ((((int)p[lost] & (1<<i)) && !p[retained] && t>=p[stop_us]) ||
                    t>=p[stop_us]+p[export_stop]) {
                u->output=0.;
                continue;
            }
            /* D504 and a nonconducting reverse segment. */
            u->output=fmax(0.,(g*jp[i]+u->capacitor+z*u->high-.45-u->tap)
                           /(g+z+p[link_r]));
            src+=u->output;
        }
        if (abort) {
            d->amps=d->resistor=0.;
            d->vin=high_root(d->primary,p[pri_esr],p[dc_load]);
        } else if (!standby && d->vin>9.) feed(p,d,t,b);
        if (p[mode]==2. || t>=p[stop_us]+p[ac_stop]) {
            inv=0.;
            pin=0.;
        } else if (p[ac_bulk]<=0.) {
            pin=high_root(b,p[ac_wire],demand);
            inv=demand/pin;
        } else {
            double ip=demand/fmax(24.,pin);
            inv=(b-a->ac_e+zi*ip+l*a->inverter)/(zi+p[ac_wire]+l);
            pin=high_root(a->ac_e+zi*inv,zi,demand);
        }
        sink=inv+d->amps+(p[mode]==2. ? p[line_bias] : p[ext_w]/b);
        current=src-sink;
        b=a->bank_v+(p[head_esr]+h/p[head_bulk])*current;
        a->residual=fmax(fabs(b-old),fabs(pin-prev));
        if (n>=3 && a->residual<1.e-7) break;
    }
    a->bus_v=b; a->bank_v+=h*current/p[head_bulk];
    a->ac_v=pin; a->inverter=inv; a->total=src; a->dc=sink;
    if (p[ac_bulk]>0. && pin>0.) a->ac_e+=h*(inv-demand/pin)/p[ac_bulk];
    if (!standby && d->vin>9.) {
        d->primary+=h*(d->amps-p[dc_load]/d->vin)/p[pri_bulk];
        d->sense+=(receiver(p,b-d->vin)-d->sense)*(1.-exp(-h/p[receiver_tau]));
        double j=d->resistor, r=p[precharge], diff=b-d->vin-p[run_path]*d->amps;
        d->resistor_j+=h*1.e-6*j*j*r;
        d->linear_j+=h*1.e-6*d->amps*fmax(0.,diff-r*j);
        d->q12_j+=h*1.e-6*r*j*(d->amps-j);
        if (d->amps>=p[run_limit]*.999 && d->amps>0.) d->over+=h;
        if (!abort) witness(p,d,t,b);
    }
    for (int i=0;i<3;i++) {
        if (!((int)p[mask] & (1<<i))) continue;
        Module *u=m+i;
        u->capacitor+=h*(u->high-u->output)/p[local_bulk];
        u->hv=u->capacitor+p[local_esr]*(u->high-u->output);
        battery(u,p,i,h,t);
    }
}

static void capture(double *r, Module *m, const Head *a, T4 *d, const Control *c,
                    double t, double power, double sum) {
    r[usec]=t; r[bus]=a->bus_v; r[bank]=a->bank_v; r[pin]=a->ac_v;
    r[source]=a->total; r[load]=a->dc; r[load_pin]=a->inverter;
    r[primary_pin]=d->vin; r[demand]=power;
    r[vavg]=c->avg; r[readback]=c->last_meas; r[request]=c->request;
    r[integral]=c->integral; r[setpoint]=c->target; r[capacity]=sum;
    r[curtailed]=c->clipped; r[recoil]=c->feed;
    r[feeder]=d->amps; r[series]=d->resistor;
    r[feed_order]=d->order; r[gate_ok]=d->proved; r[confirm]=d->valid;
    r[verdict]=d->code; r[limit_us]=d->over; r[residual]=a->residual;
    r[wire]=a->inverter*a->bus_v; r[selector_w]=d->amps*(a->bus_v-d->vin);
    r[res_j]=d->resistor_j; r[fet_j]=d->linear_j+d->q12_j;
    for (int i=0;i<3;i++) {
        Module *u=m+i;
        double *o=r+i*(c1-c0);
        o[c0]=u->command; o[excitation0]=u->excitation; o[current0]=u->avg;
        o[phase0]=u->peakbar; o[valley0]=u->valley; o[on0]=u->on;
        o[peak0]=u->pulse_peak; o[post0]=u->post; o[battery0]=u->post_amps;
        o[local0]=u->hv; o[tap0]=u->tap; o[export0]=u->output; o[cable0]=u->low;
        o[bulk0]=u->high; o[hot0]=u->leg_rms; o[down0]=u->capacitor;
        o[input0]=u->ein;
    }
}

typedef struct { double u, du; } Filter;
/* Matched unity-gain Sallen-Key filters. Exact ZOH at a physics substep. */
static void sample(Filter *f, const double *a, double in) {
    double q=f->u-in;
    f->u=in+a[0]*q+a[1]*f->du;
    f->du=a[2]*q+a[3]*f->du;
}

int simulate(const double *p, const Driver *d, int n, double *out,
             int stride, double *stats) {
    double sum=0., h=p[h_us];
    Module m[3]={0};
    Head a={0};
    T4 z={0};
    Control c={0};
    double initial=p[head_start];
    for (int i=0;i<3;i++) {
        if (((int)p[mask] & (1<<i))) sum+=base_estimate(p,m+i,i,&z);
    }
    double base=predict(p,0.);
    int cold=p[soft_time]>0.;
    init_control(p,m,&c,cold?0.:base,initial,sum);
    if (cold) c.target=48.27;
    a.bus_v=a.bank_v=initial;
    a.ac_v=a.ac_e=initial;
    a.inverter=p[watts0]/p[inv_eta]/initial;
    /* Run and T4 start in regulation. A distinct passive-prebias trial
       starts the compensators discharged and follows the SS clamp. */
    for (int i=0;i<3;i++) {
        if (!((int)p[mask] & (1<<i))) continue;
        Module *u=m+i;
        const double *s=p+pack0+10*i;
        u->ib=u->avg=u->ref;
        u->vpol=s[2]*(u->ib+.075);
        u->post=s[0]-s[1]*(u->ib+.075)-u->vpol;
        u->low=u->ein=u->post-s[4]*(u->ib+.075);
        u->output=u->avg*u->nominal/initial;
        u->capacitor=u->hv=initial+.45+p[link_r]*u->output;
        if (!cold) {
            u->leg[0].main=u->leg[1].main=1.;
            for (int j=0;j<2400;j++) excite(u,d+i,p,i,8.);
        }
    }
    double inst=0., max_res=0., max_sel=0., min_gate=1.e6;
    double next_adc=p[sense_us]-68., next_i=p[sense_us]-43., next_frame=0.;
    Filter adc={initial,0.}, measured={a.inverter,0.};
    double r=p[adc_omega]/(2.*p[adc_q]), v=sqrt(p[adc_omega]*p[adc_omega]-r*r);
    double ca=exp(-r*h)*cos(v*h), sa=exp(-r*h)*sin(v*h)/v;
    double coeff[4]={ca+r*sa,sa,-p[adc_omega]*p[adc_omega]*sa,ca-r*sa};
    double receive[3]={1.e20,1.e20,1.e20}, queued[3][3]={{0.}};
    int tx=0, extra=1;
    int decimation=(int)round(10./h), k=0;
    for (int q=0;q<n;++q) {
        double t=h*q;
        if (t+1.e-8>=next_adc) {
            c.last_meas=round((adc.u+p[meter_error])/p[adc_lsb])*p[adc_lsb];
            next_adc+=p[sense_us];
        }
        if (t+1.e-8>=next_i) {
            double i=measured.u*p[gain_a]+p[offset_a];
            inst=c.last_meas*round(i/p[adc_amp_lsb])*p[adc_amp_lsb];
            next_i+=p[sense_us];
        }
        if (t+1.e-8>=next_frame && t<p[stop_us]) {
            if (t>=p[event_us]+p[release_after_us] && (p[mode]!=2. || z.valid>=0.))
                c.target=fmax(48.1,c.target-p[release_rate]*p[frame_us]*1.e-6);
            dispatch(p,t,m,&c,inst,sum);
            int issue=extra && t>=p[event_us];
            if (!(issue && p[skip]>0.)) {
                for (int i=0;i<3;i++) queued[tx][i]=m[i].next;
                receive[tx]=t+p[transit_us]+(issue?p[extra_us]:0.);
                tx=(tx+1)%3;
            }
            if (issue) extra=0;
            next_frame+=p[frame_us];
        }
        for (int j=0;j<3;j++) {
            if (t+1.e-8>=receive[j] && t<p[stop_us]) {
                for (int i=0;i<3;i++) m[i].ref=queued[j][i];
                receive[j]=1.e20;
            }
        }
        for (int i=0;i<3;i++) {
            if (!((int)p[mask] & (1<<i))) continue;
            Module *u=m+i;
            if (t>=p[stop_us]+(((int)p[lost] & (1<<i)) ? 0. : p[gate_stop])) {
                u->avg=u->high=u->pulse_peak=u->peakbar=u->leg_rms=u->on=0.;
                u->valley=u->excitation=0.;
            } else if ((q%decimation)==0) {
                if (u->hv+.50<=u->low-.0075*u->avg) return -2;
                excite(u,d+i,p,i,cold?fmin(8.,t/p[soft_time]):8.);
            }
        }
        double x=fraction(p,t);
        double theta=(t-p[event_us])*p[hz]*1.e-6*TAU+p[ac_phase];
        double power=p[mode]==2. || t>=p[stop_us]+p[ac_stop] ? 0. :
            x*450./p[inv_eta]*(1.+sin(theta))+(1.-x)*p[idle_w];
        if (p[drop_idle]!=0. && t>=p[stop_us] && t<p[stop_us]+p[ac_stop]) power=p[idle_w];
        solve(p,m,&z,&a,t,h,power);
        if (!isfinite(a.bus_v) || a.bus_v<20. || a.bus_v>78.) return -1;
        sample(&adc,coeff,a.bus_v);
        sample(&measured,coeff,a.inverter);
        max_res=fmax(max_res,a.residual);
        if (t>=p[event_us]) {
            max_sel=fmax(max_sel,z.amps);
            min_gate=fmin(min_gate,z.vin);
        }
        if (q%stride==0) capture(out+outputs*(k++),m,&a,&z,&c,t,power,sum);
    }
    stats[0]=max_res;
    stats[1]=max_sel;
    stats[2]=min_gate;
    return k;
}
