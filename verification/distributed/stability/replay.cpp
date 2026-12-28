// Closed-loop nonlinear and fault fixture only. Compile in a temporary directory.
#include "plant.hpp"
#include <cstring>

struct Reading { double v,i,s,local; };
struct Lead {
    const Params &p;
    double integral=0., estimate=0., error=0., ref=0., raw=0., c;
    int n, saturated=0;
    double q[N]{}, caps[N]{};
    Reading hist[4]{}, ring[256]{};
    explicit Lead(const Params &v, double start):p(v),n(int(p.n)) {
        double a=pi*120*p.epoch*1.e-6;
        c=.5*cos(a)/(cos(a)-cos(3*a));
        double idle=p.pilot?0.:p.prime?p.demand/p.eta/start:12./start;
        for (auto &pt: ring) pt={start,idle,0.,start};
        for (auto &pt: hist) pt={start,idle,0.,start};
        for (int i=0;i<n;i++) {
            caps[i]=n==4?400.:p.limit;
            if (p.small && i==0) caps[i]=p.small;
            if (!p.pilot) q[i]=min(caps[i],p.prime?(n==4?385.:550.):75.);
        }
    }
    Reading sample(int k) const {
        auto read=[&](double us,double Reading::*what) {
            double age=(p.sample+us)/h;
            int a=int(age);
            double early=ring[(k-a-1)&255].*what;
            double late=ring[(k-a)&255].*what;
            return late+(early-late)*(age-a);
        };
        auto adc=[](double a,double step){return std::round(a/step)*step;};
        return {adc(read(0.,&Reading::v)+p.offset,.0146923828125),
                adc(read(-25.,&Reading::i),.018310546875),
                adc(read(55.,&Reading::s),.0732421875),
                adc(read(0.,&Reading::local)-p.offset,.0146923828125)};
    }
    void update(Reading pt, int mask, int local, bool freeze, int epoch) {
        if (freeze) return;
        if (local) { pt.v=pt.local; pt.i=0.; }
        for (int j=3;j>0;j--) hist[j]=hist[j-1];
        hist[0]=pt;
        estimate=0.;
        double v=0.;
        for (int j=0;j<4;j++) {
            double w=(j==0||j==3)?c:.5-c;
            if (p.bad==1.) w=(j==0);
            estimate+=w*hist[j].v*hist[j].i;
            v+=w*hist[j].v;
        }
        estimate=max(0.,estimate);
        ref=p.setpoint+((p.pilot&&epoch<8200)?0.:p.spare*clamp(1.-(estimate-12.)/500.,0.,1.));
        error=.0204*(ref*ref-v*v);
        int lim[N]{},top=0,count=0;
        for (int i=0;i<n;i++) if ((mask>>i)&1) {
            lim[i]=int(local?160.:caps[i]);
            top+=lim[i]; count++;
        }
        double aux=p.pilot&&epoch<8200?12.04632:p.bias;
        double feed=estimate+aux+1.30+count*14.20*p.fold;
        if (p.bad==2.) feed=0.;
        // PI in stored-energy coordinates, followed by integer water filling.
        raw=(feed+integral+p.kp*error)/.35;
        int goal=int(std::round(clamp(raw,0.,double(top))));
        int want[N]{},left=goal;
        while (left) {
            int available=0;
            for (int i=0;i<n;i++) available+=want[i]<lim[i];
            if (!available) break;
            int delta=max(1,left/available);
            for (int i=0;i<n&&left;i++) {
                int d=min({delta,lim[i]-want[i],left}); want[i]+=d; left-=d;
            }
        }
        int j=-1, d=0;
        bool decrease=false;
        for (int i=0;i<n;i++) {
            if (q[i]>want[i]) { q[i]=want[i]; decrease=true; }
            if (want[i]-q[i]>d) { d=int(want[i]-q[i]); j=i; }
        }
        int rise=0;
        if (!decrease && j>=0) {
            rise=min(d,int(local||(p.pilot&&epoch<=10998)?16.:p.step));
            q[j]+=rise;
        }
        bool clipped=(error>0.&&(raw>top||d>rise))||(error<0.&&raw<0.);
        if (!clipped || p.bad==3.)
            integral+=p.ki*error*p.epoch*1.e-6;
        else saturated++;
    }
};

struct Record {
    double us, voltage, pin, source, load, aux, cap, reference, feedback, integral;
    double saturation, requested, stop, latch, pair, worst, event, vb, io, isum, vl;
    double pre, cmd[N], branch[N];
    double main[N], post[N], raw[N], hv[N], pk[N], leg[N][2], rms[N][2], peak[N][2];
};
extern "C" int columns(){return sizeof(Record)/sizeof(double);}
extern "C" int run(const Params *cfg,Record *out,int count,int stride) {
    auto p=*cfg; Plant model(p);
    int n=model.n, every=int(p.epoch/h), mult=int(1./p.sense+.1);
    int uncut=(1<<n)-1;
    int event=int(p.event/h), fail=int(p.fail);
    bool ramp=p.pilot!=0, missing=false;
    double start=p.vstart?p.vstart:p.setpoint+(p.prime?0.:p.spare);
    State x=model.init(start);
    Lead boss(p,start);
    Meter y{}; y.v=start;
    double veto=1.e15,cause=-1.,trip=-1.,warm=-1.,efuse=0.,pre=0.;
    int pairs=0,off=0,lost=0,denied=-1,open=0;
    int finished=0;
    Reading aperture{};
    for (int k=0;k<count;k++) {
        double t=k*h;
        double rel=t-p.event;
        int seq=k%mult, epoch=1+k/every-(ramp?(event/every-1499):0);
        int active=uncut;
        if (ramp) {
            active=2;
            if (epoch>1725) active|=1;
            if (epoch>2450) active|=4;
        }
        bool boundary=k%every==0;
        int edge=0;
        if (fail && k==event) {
            if (denied<0) { denied=k; cause=t; }
            veto=min(veto,t+p.clear);
            if (fail<=n) {
                int lost_station=fail-1;
                off|=1<<lost_station; open|=1<<lost_station;
                edge=3<<(2*lost_station);
            } else if (fail>10&&fail<=10+2*n) {
                lost=fail-10; edge=1<<(lost-1);
            } else if (fail==23) { off=open=uncut; edge=(1<<(2*n))-1; }
        }
        if (p.hard && trip<0.) {
            for (int i=0;i<n;i++) if (y.high[i]>=p.hard) {
                trip=t; veto=min(veto,t+p.optical);
                if (denied<0) { denied=k; cause=t; }
            }
        }
        if (ramp && p.bad==4. && rel>=-3*p.epoch) {
            missing=true;
            if (denied<0) { denied=k; cause=t; veto=t+285.; }
        }
        // Late failure after truthful voting can leave one scheduled rise.
        if (fail && p.stale>=0 && k==event+int(p.stale/h) && t<veto) {
            for (int i=0;i<n;i++) if (!(off>>i&1) && i==1) {
                boss.q[i]=min(boss.caps[i],boss.q[i]+p.step);
                break;
            }
        }
        if (boundary && denied<0 && (!p.hold || t!=p.hold)) {
            Reading r=aperture=boss.sample(k);
            if (ramp && rel>=-8*p.epoch&&rel<0.) {
                bool valid=!missing&&r.v>=46.5&&r.v<=48.&&r.local>=46.5&&r.local<=48.
                        && abs(r.local-r.v-(.009307+p.common+2.*p.pitch)*r.s)<=.16&&r.s>=0.&&r.s<=1.
                        && abs(r.i)<=.1;
                if (valid) pairs++;
            }
            if (ramp&&rel==0.&&(pairs!=8||abs(r.v-r.local)>.16)) {
                denied=k; cause=t; veto=t+285.;
            } else {
                boss.update(r,active,ramp&&rel<0.,ramp&&rel>=-12*p.epoch&&rel<=0.,epoch);
            }
            if (p.probe>0.) {
                for (int i=0;i<n;i++) boss.q[i]=min(boss.caps[i],p.probe);
            }
        }
        if (t>=veto) {
            for (int i=0;i<n;i++) {
                if (!(off>>i&1)) edge|=3<<(2*i);
                boss.q[i]=0.;
            }
            off=open=uncut;
        }
        double demand=12.,bias=p.bias;
        if (p.prime || rel>=-p.early) {
            double frac=p.slew>0.?clamp(rel/p.slew,0.,1.):1.;
            demand=12.*(1.-frac)+frac*p.demand/p.eta*(1+p.mod*sin(p.angle+2*pi*1.e-6*(rel+p.early)*p.freq));
        }
        if (t>=p.release) {
            demand=fail?0.:12.;
            if (fail) { bias=0.; model.p.cf=0.; }
        }
        if (ramp) {
            model.p.cf=epoch<=5242?0.:p.cf;
            bias=y.v*.005; demand=0.;
            if (y.v>=33.273546 || efuse>0.) {
                double delta=min(y.v-efuse,.000379204545*h);
                efuse+=delta; bias+=y.v*max(0.,delta)*500./h;
                if (warm<0. && efuse>=y.v-.001) warm=t;
            }
            if (warm>0.) {
                double elapsed=t-warm;
                bias=elapsed<110000.?6.232256:elapsed<180000.?16.627891:12.04632;
                if (elapsed<30000.) bias+=4.;
            }
            if (epoch>3084) bias=15.68847;
            if (epoch>3111) bias=23.898507;
            if (epoch>3144&&epoch<=5242) {
                bias=25.727381;
                double current=(y.v-pre)/42.;
                demand=y.v*current;
                pre+=(current-.0015)*h/(p.cf?p.cf:10000.);
            }
            if (epoch==5243 && boundary) { x.inv=pre; x.input=0.; }
            if (epoch>5242) { bias=27.557555; demand=.0015*y.v; }
            if (epoch>5266) bias=25.727381;
            if (epoch>5457) { bias=26.82533; demand=12.; }
            if (epoch>10957) bias=p.bias;
            if (epoch>10998)
                demand=p.demand/p.eta*(1+p.mod*sin(p.angle+2*pi*1.e-6*t*p.freq));
        }
        double ss=ramp?min(8.,t*.000025/.022):8.;
        model.step(x,y,boss.q,demand,bias,seq,off|(uncut^active),lost,edge,
                   open|(uncut^active),ss);
        boss.ring[(k+1)&255]={x.volts.value,x.load.value,x.total.value,y.tap[1]};
        if (k%stride && std::isfinite(y.v) && y.v<=61. && y.pin>=(ramp?18.:38.9)) continue;
        Record &r=out[finished];
        r.vb=aperture.v; r.io=aperture.i; r.isum=aperture.s; r.vl=aperture.local;
        r.pre=pre; r.us=t+h; r.voltage=y.v; r.pin=y.pin; r.source=y.src;
        r.load=y.load; r.aux=y.aux; r.cap=x.cap; r.reference=boss.ref;
        r.feedback=boss.estimate; r.integral=boss.integral;
        r.saturation=boss.saturated; r.requested=boss.raw;
        r.stop=off; r.latch=cause; r.pair=pairs; r.worst=y.err; r.event=trip;
        for (int i=0;i<n;i++) {
            r.cmd[i]=boss.q[i]; r.branch[i]=x.m[i].ih;
            r.main[i]=x.m[i].main; r.post[i]=y.post[i]; r.raw[i]=y.raw[i];
            r.hv[i]=y.high[i]; r.pk[i]=y.peak[i];
            for (int j=0;j<2;j++) {
                r.leg[i][j]=y.avg[i][j]; r.rms[i][j]=sqrt(y.square[i][j]);
                r.peak[i][j]=y.crest[i][j];
            }
        }
        finished++;
        if (!std::isfinite(y.v)||y.pin<(ramp?18.:38.9)||y.v>61.) break;
    }
    return finished;
}
