// Host fixture only. V, A, ohms, us, uF, uH. No firmware or peripheral access.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>
extern "C" {
#include "../../outer-loop/pulse.h"
Wave boot_pulse(const Driver *,Memory *,double,double,double,double,double,double);
}

using std::abs;
using std::max;
using std::min;
using std::sqrt;
using std::exp;
using std::clamp;

constexpr double pi=3.141592653589793, h=10., hot=0.0970575;
constexpr int N=4;

struct Params {
    double n, cap, rb, branch, pitch, common, line, lb, dock, lc, cf, rf;
    double tau, sense, scale, part, cc, gm, gain, resistance, wire, tank, bulk;
    double eta, mod, freq, bias, offset, sample, kp, ki, step, spare, setpoint;
    double demand, angle, epoch, event, duration, release, fail, clear, stale;
    double pilot, weak, small, lag, battery, fold, lead, prime, body;
    double probe, dt, bad, slew, hard, vstart, optical, leakage, limit, trim, early, hold, drop, approach;
};
struct Filter {
    double value=0., slope=0.;
    void update(double input, const double *f) {
        double q=value-input;
        value=input+f[0]*q+f[1]*slope;
        slope=f[2]*q+f[3]*slope;
    }
};
struct Module {
    double pol=0., main=0., lv=0., ih=0., local=0., decoded=0., current=0.;
    Memory legs[2]{};
};
struct State {
    double cap=0., inv=0., input=0.;
    Filter volts{}, load{}, total{};
    Module m[N]{};
};
struct Meter {
    double v=0., pin=0., load=0., src=0., aux=0., kw=0., err=0., bank=0.;
    double post[N]{}, raw[N]{}, high[N]{}, tap[N]{}, peak[N]{}, rect[N]{};
    double avg[N][2]{}, crest[N][2]{}, square[N][2]{}, pulse_at[N][2]{};
};
struct Pack {
    double voc, rs, rp, tp, wire, lead, bias;
    double gain, length[2];
    Driver driver[2];
};
struct Plant {
    Params p;
    Pack station[N]{};
    int n, sub;
    double f[4], zl[N][N]{}, ll[N][N]{}, dt;
    double res_in=.0265, res_out=.020;
    static constexpr double front=.0338275, extra=.065, rsum=.009307;
    explicit Plant(Params config):p(config), n(int(p.n)),sub(int(h/config.dt)),dt(config.dt) {
        // Different cells/impedance and tracking. p.gain=0 is the mixed roster.
        constexpr double oc[N]={26.45,26.73,26.60,26.52};
        constexpr double r[N]={.038,.018,.026,.030}, b[N]={.021,.012,.032,.017};
        constexpr double time[N]={120000,10000,50000,75000};
        constexpr double gains[N]={.97,1.024,1.006,.99};
        for (int i=0;i<n;i++) {
            Pack &a=station[i];
            a.voc=p.battery?p.battery:oc[i];
            a.rs=p.resistance*r[i]; a.rp=p.resistance*b[i]; a.tp=time[i];
            a.wire=p.wire; a.lead=p.lead;
            a.bias=(i==n-1?23.71679516463335:19.50397373606192)/.8;
            a.gain=p.gain?p.gain:(1.+(gains[i]-1.)*p.trim);
            if (i+1==int(p.weak)) { a.voc=26.2; a.rs=.09; a.rp=.045; }
            for (int j=0;j<2;j++) {
                int odd=(i+j)%2;
                a.length[j]=p.part*(odd?11.:9.);
                double share=odd?.475:.525;
                // k=Gcs*Rshunt, target/4 per leg. Keep both gains independent.
                a.driver[j]=Driver{196.*p.scale,.33*p.cc/p.scale,.001/p.scale,
                    .001*p.gm,.25*p.sense/(a.gain*2*share),95.3,h,.05,.10,0.};
            }
            for (int j=0;j<n;j++) {
                double shared=1+min(i,j);
                ll[i][j]=(p.approach+p.line*shared+(i==j?p.lb:0.))/dt;
                zl[i][j]=p.pitch*shared+p.common+rsum+ll[i][j]+
                    (i==j?p.branch+res_out+dt/p.bulk:0.);
            }
        }
        double w=2*pi*.00204/p.lag, a=w/(2*.732);
        double b0=sqrt(w*w-a*a), s=sin(b0*h)/b0, c=cos(b0*h);
        f[0]=exp(-a*h)*(c+a*s); f[1]=exp(-a*h)*s;
        f[2]=-w*w*f[1]; f[3]=exp(-a*h)*(c-a*s);
    }
    State init(double v) const {
        State x;
        x.cap=v; x.inv=v; x.volts.value=v;
        for (int i=0;i<n;i++) {
            x.m[i].lv=station[i].voc-.1;
            x.m[i].local=v+.475;
            x.m[i].legs[0].main=x.m[i].legs[1].main=1.;
        }
        return x;
    }
    static double root(double v,double r,double w) {
        // High voltage root only. Loss of it is terminal in this fixture.
        return .5*(v+sqrt(max(0.,v*v-4*r*w)));
    }
    // Integrate an actual periodic ISETD high/low waveform, not a voltage DAC.
    double decode(Module &m, double ticks, int seq, bool small_signal) const {
        double full=25./p.sense, period=h/p.sense;
        double q=ticks/1600.*p.sense;
        double old=m.decoded;
        if (small_signal) {
            m.decoded=q*full+(old-q*full)*exp(-h/p.tau);
            return q*full+(old-m.decoded)*p.tau/h;
        }
        double high=clamp(q*period-h*seq,0.,h);
        double peak=full+(old-full)*exp(-high/p.tau);
        m.decoded=peak*exp(-(h-high)/p.tau);
        return (high*full+(old-m.decoded)*p.tau)/h;
    }
    void windings(State &x,Meter &y,const double *tick,int seq,int off,
                  int lost,int edges,double ss,bool linear) const {
        for (int i=0;i<n;i++) {
            Module &m=x.m[i];
            const Pack &a=station[i];
            double input=m.lv+res_in*(m.main-m.current)-.0075*m.current;
            double high=m.local+p.drop;
            bool block=(off>>i)&1;
            double cmd=decode(m,block?0.:tick[i],seq,linear);
            double rect=0., phase_ms=0.;
            m.current=0.;
            for (int j=0;j<2;j++) {
                bool stop=block||(lost==1+2*i+j);
                Memory &u=m.legs[j];
                Wave w{};
                if (stop) {
                    // Instant of gate removal can coincide with a winding crest.
                    // Use the prior full crest on a transition instead of valley.
                    if ((edges>>(2*i+j))&1) u.valley=y.crest[i][j];
                    double start=u.valley;
                    u.valley=start>0. ? max(0.,start-h*(high-input)/a.length[j]) : 0.;
                    w.fall=start>0. && high>input ? min(h,start*a.length[j]/(high-input)) : 0.;
                    w.peak=start;
                    w.average=w.hi=.5*(start+u.valley)*w.fall/h;
                    w.rms2=(start*start+start*u.valley+u.valley*u.valley)*w.fall/(3*h);
                    u.main=u.delta=0.;
                } else {
                    const auto &d=a.driver[j];
                    w=boot_pulse(&d,&u,input,high,a.length[j],.5*cmd*p.sense,ss,p.body);
                    if (ss<8.) u.main=min(u.main,ss-u.delta*d.cc/(d.cc+d.hf));
                }
                y.crest[i][j]=w.peak; y.avg[i][j]=w.average;
                y.square[i][j]=w.rms2; y.pulse_at[i][j]=w.ton;
                m.current+=w.average; rect+=w.hi; phase_ms+=w.rms2;
            }
            y.peak[i]=max(y.crest[i][0],y.crest[i][1]);
            // Residual switching, device and magnetic loss fitted to the B2
            // ledger AFTER front, seven-and-a-half mOhm, D503, D504 and export.
            double loss=block?0.:p.fold*(14.2+.60*m.current)
                        -.005*1.0275*(1.-p.sense)*phase_ms;
            y.rect[i]=max(0.,rect-loss/max(1.,m.local));
        }
    }
    void battery(State &x,Meter &y,int off) const {
        for (int i=0;i<n;i++) {
            const Pack &a=station[i]; Module &m=x.m[i];
            bool open=(off>>i)&1;
            double z=res_in+dt/p.tank, q=a.lead/dt, rc=a.wire+a.rs;
            double raw=a.voc-m.pol;
            double split=root(raw-rc*(m.main+extra),rc+.121,a.bias);
            double aux=open?0.:extra+a.bias/split;
            m.main=open?0.:(q*m.main+raw-rc*aux-m.lv+z*m.current)/(q+rc+front+z);
            double total=m.main+aux;
            m.pol=(a.tp*m.pol+dt*a.rp*total)/(a.tp+dt);
            m.lv+=dt*(m.main-m.current)/p.tank;
            y.raw[i]=total;
            y.post[i]=a.voc-m.pol-a.rs*total;
        }
    }
    void step(State &x,Meter &y,double *ticks,double demand,double aux,int seq=0,
              int off=0,int lost=0,int edges=0,int isolate=0,
              double ss=8.,bool linear=false) const {
        windings(x,y,ticks,seq,off,lost,edges,ss,linear);
        for (int k=0;k<sub;k++) {
            battery(x,y,off);
            // Backward Euler. Positive D504 drop plus unilateral branch current.
            // KVL with full pairwise common R,L up to shorter shared pitch.
            double rhs[N]{},out[N]{};
            for (int i=0;i<n;i++) {
                Module &m=x.m[i];
                rhs[i]=m.local-.475+(res_out+dt/p.bulk)*y.rect[i];
                for (int j=0;j<n;j++) rhs[i]+=ll[i][j]*x.m[j].ih;
                out[i]=m.ih;
            }
            double zv=p.rb+dt/p.cap;
            double v=x.cap, sink=0., load=x.input, pin=x.inv, src=0., target=0.;
            for (int iter=0;iter<32;iter++) {
                double err=0.;
                src=0.;
                for (int i=0;i<n;i++) {
                    double rhs0=rhs[i]-v;
                    for (int j=0;j<n;j++) if (i!=j) rhs0-=zl[i][j]*out[j];
                    double next=(isolate>>i)&1?0.:max(0.,rhs0/zl[i][i]);
                    err=max(err,abs(out[i]-next)); out[i]=next; src+=next;
                }
                if (p.cf>0.) {
                    double a=p.lc/dt, b=p.rf+dt/p.cf, d=p.dock+a;
                    double drive=(b*(v+a*x.input)+d*x.inv)/(b+d);
                    pin=root(drive,b*d/(b+d),demand);
                    target=demand/max(1.,pin);
                    load=(v+a*x.input-pin)/d;
                } else {
                    pin=root(v,p.dock,demand);
                    load=target=demand/max(1.,pin);
                }
                sink=aux/max(1.,v)+6*(p.leakage+v/21780.);
                double next=x.cap+zv*(src-load-sink);
                err=max(err,abs(next-v));
                // Under-relax the voltage update at high bank ESR.
                v+=.76*(next-v);
                if (err<(linear?1.e-12:1.e-8)) break;
            }
            x.cap+=dt*(src-load-sink)/p.cap;
            if (p.cf>0.) x.inv+=dt*(load-target)/p.cf;
            else x.inv=pin;
            x.input=load;
            y.v=v; y.pin=pin; y.load=load; y.src=src; y.aux=sink;
            y.err=max(y.err,abs(v-x.cap-p.rb*(src-load-sink)));
            for (int i=0;i<n;i++) {
                Module &m=x.m[i];
                m.ih=out[i];
                m.local+=dt*(y.rect[i]-out[i])/p.bulk;
                y.high[i]=m.local+res_out*(y.rect[i]-out[i]);
                y.tap[i]=v+(rsum+p.common)*src;
                for (int j=0;j<n;j++) y.tap[i]+=p.pitch*(min(i,j)+1)*out[j];
            }
        }
        x.volts.update(y.v,f);
        x.load.update(y.load,f);
        x.total.update(y.src,f);
    }
};
