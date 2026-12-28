// Linearize the same winding and line solver at a DC constant-power operating point.
// Use the cycle mean of ISETD here. replay.cpp integrates each actual high interval.
#include "plant.hpp"
#include <cstring>
#include <type_traits>
static_assert(std::is_trivially_copyable<State>::value && sizeof(State)==61*sizeof(double));

static double balance(Plant &p,State &x,double v,double q) {
    double src=0.;
    for (int i=0;i<p.n;i++) {
        const Pack &a=p.station[i];
        Module &m=x.m[i]; m.decoded=q/64.;
        m.current=m.main=m.decoded*a.gain;
        double r=a.rs+a.rp+a.wire;
        double pin=Plant::root(a.voc-r*(m.main+p.extra),r+.121,a.bias);
        double total=m.main+p.extra+a.bias/pin;
        m.pol=a.rp*total;
        m.lv=a.voc-r*total-p.front*m.main;
        m.ih=m.current*m.lv/v;
    }
    for (int it=0;it<16;it++) {
        src=0.;
        for (int i=0;i<p.n;i++) {
            Module &m=x.m[i];
            m.local=v+.475+p.p.branch*m.ih;
            for (int j=0;j<p.n;j++)
                m.local+=(p.p.pitch*(min(i,j)+1)+p.p.common+p.rsum)*x.m[j].ih;
            double vl=m.lv-.0075*m.current;
            double saved=0.;
            if (p.p.sense!=1.) {
                for (int k=0;k<2;k++) {
                    double avg=m.current*((i+k)%2?.475:.525);
                    double delta=vl*(1.-vl/(m.local+.5))*h/p.station[i].length[k];
                    double ms=avg<.5*delta?2*avg*sqrt(2*avg*delta)/3.:avg*avg+delta*delta/12.;
                    saved+=.005*1.0275*(1.-p.p.sense)*ms;
                }
            }
            m.ih=m.current*vl/(m.local+.50)-(p.p.fold*(14.2+.6*m.current)-saved)/m.local;
            src+=m.ih;
        }
    }
    return src;
}

extern "C" double linear(const Params *cfg,double *mat,double *op,double eps) {
    Plant p(*cfg);
    double load=cfg->demand/cfg->eta;
    double v=cfg->setpoint,pin=0.;
    for (int j=0;j<12;j++) {
        pin=p.root(v,cfg->dock,load);
        v=cfg->setpoint+cfg->spare*clamp(1.-(load*v/pin-12.)/500.,0.,1.);
    }
    State x=p.init(v);
    double lo=10.,hi=750.,draw=load/pin;
    double sum=draw+cfg->bias/v+6*(cfg->leakage+v/21780.);
    for (int j=0;j<60;j++) {
        double q=.5*(lo+hi);
        if (balance(p,x,v,q)>sum) hi=q; else lo=q;
    }
    balance(p,x,v,lo);
    x.inv=pin; x.input=draw;
    x.load.value=draw; x.total.value=sum;
    double ticks[N]{lo,lo,lo,lo};
    Meter y{};
    for (int j=0;j<6000;j++) p.windings(x,y,ticks,0,0,0,0,8.,true);
    // A nonzero fixed-point residual invalidates this smooth linearization.
    State base=x;
    p.step(base,y,ticks,load,cfg->bias,0,0,0,0,0,8.,true);
    constexpr int full=sizeof(State)/sizeof(double);
    double old[full],next[full];
    std::memcpy(old,&x,sizeof(State)); std::memcpy(next,&base,sizeof(State));
    int n=9+13*p.n;
    double residual=0.;
    for (int j=0;j<n;j++) residual=max(residual,abs(old[j]-next[j]));
    op[0]=lo; op[1]=v; op[2]=pin; op[3]=draw; op[4]=residual;
    for (int j=0;j<n+p.n;j++) {
        double plus[full],minus[full];
        double step=eps*max(1.,j<n?abs(old[j]):lo);
        for (int sign:{-1,1}) {
            double w[full]; std::memcpy(w,old,sizeof(State));
            if (j<n) w[j]+=sign*step; else ticks[j-n]=lo+sign*step;
            State z;
            std::memcpy(static_cast<void*>(&z),w,sizeof(State));
            p.step(z,y,ticks,load,cfg->bias,0,0,0,0,0,8.,true);
            std::memcpy(sign==1?plus:minus,&z,sizeof(State));
        }
        if (j>=n) ticks[j-n]=lo;
        for (int k=0;k<n;k++)
            mat[k*(n+p.n)+j]=(plus[k]-minus[k])/(2*step);
    }
    return residual;
}
