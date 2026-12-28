// B3 isolated boost after open export. Units V, A, us, uH, uF, uJ.
// Midpoint integration. The ceramic-bank current is an algebraic KCL variable.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <iomanip>
#include <iostream>

using std::array;
using std::max;
using std::min;
using std::sqrt;

struct Tank {
    double c, r, inv_l;
};
struct State {
    double j[2]{};                // two unilateral winding currents
    double v[4]{}, i[4]{};       // ceramic group, C524, C554/5, C502
    double ov{}, witness{};       // RC pickup, proposed voltage readout
};
struct Point {
    double hv, signal, sw, stack, cap, gyc, chip, bulk, power, loss, out;
};
struct Ramp {
    double t, x, target;
    double value(double now, double edge, double &rate) const {
        const double z = std::clamp((now-t)/edge, 0., 1.);
        rate = 6*z*(1-z)*(target-x)/edge;
        return x + (target-x)*z*z*(3-2*z);
    }
    void change(double now, double edge, double dest) {
        if (dest != target) {
            double r;
            *this = {now, value(now, edge, r), dest};
        }
    }
};
struct Case {
    double vin, start, period, shift, mean, share, pk, inductance[2], edge, neck;
    int links, hybrids;
    double ceramic, vf, tau, pickup, delay, cutoff, witness_tau, monitor, trip;
    double phase, dt;
    bool plot;
    array<Tank,4> w{};
    Ramp f[2]{};
    double export0{};

    double winding(const State& a) const {
        return .5*(a.j[0]*a.j[0]*inductance[0]+a.j[1]*a.j[1]*inductance[1]);
    }
    double store(const State& a, double chip) const {
        double u = 0.;
        for (int n=0;n<4;n++) {
            double amp = n ? a.i[n] : chip;
            if(w[n].inv_l) u += .5*(a.v[n]*a.v[n]*w[n].c+amp*amp/w[n].inv_l);
        }
        return u;
    }
    Point slope(double now, const State& a, State& d) const {
        // d(sum capacitor currents)/dt = d(sum f*j - export)/dt.
        // Reciprocal ESL and conducting winding terms determine node voltage.
        double driver[2], rate, branch = Ramp{0., export0, 0.}.value(now, edge, rate);
        double k = 0., rhs = -rate, chip = -branch, rect = 0., heat = 0.;
        for (int n=0;n<2;n++) {
            const double h = driver[n] = f[n].value(now,edge,rate);
            double amp = max(0.,a.j[n]);
            rect += h*amp;
            if (amp > 0. || h*start < vin) {
                rhs += rate*amp+h*(vin-h*vf)/inductance[n];
                k += h*h/inductance[n];
            }
        }
        chip += rect;
        for (int n=1;n<4;n++) chip -= a.i[n];
        for (int n=0;n<4;n++) {
            const auto& p = w[n];
            const double i = n ? a.i[n] : chip;
            rhs += p.inv_l*(a.v[n]+p.r*i);
            k += p.inv_l;
            heat += i*i*p.r;
            d.v[n] = i/p.c;
        }
        const double hv = rhs/k;
        double rise = 0.;
        for (int n=0;n<4;n++) {
            double i = n ? a.i[n] : chip;
            d.i[n] = (hv-a.v[n]-w[n].r*i)*w[n].inv_l;
            rise += d.i[n];
        }
        double sw = 0.;
        for (int n=0;n<2;n++) {
            d.j[n]=(vin-driver[n]*(hv+vf))/inductance[n];
            if(a.j[n]<=0. && d.j[n]<0.) d.j[n]=0.;
            // Off-state body/upper FET and diode drop + common neck trial.
            // Switch overshoot and TVS conduction are demands, outside energy solve.
            if(a.j[n]>0.) sw=max(sw,driver[n]*(hv+vf+1.)+neck*max(0.,rise));
        }
        d.ov = (hv-a.ov)/tau;
        d.witness = (hv-a.witness)/witness_tau;
        const double cap = a.v[3]+.021*a.i[3]+.004*d.i[3];
        return {hv,rect,sw,hv+vf+neck*max(0.,rise),cap,a.i[2]/max(hybrids,1),
                chip,a.i[3],vin*(a.j[0]+a.j[1]),heat+vf*rect,hv*branch};
    }
    static State move(const State& a, const State& d, double h) {
        State q{};
        for(int i=0;i<2;i++) q.j[i]=max(0.,a.j[i]+h*d.j[i]);
        for(int i=0;i<4;i++) {
            q.v[i]=a.v[i]+h*d.v[i];
            q.i[i]=i ? a.i[i]+h*d.i[i] : 0.;
        }
        q.ov=a.ov+h*d.ov;
        q.witness=a.witness+h*d.witness;
        return q;
    }
    void run() {
        // Same aged mounted corner as the switching spectrum. No zero-C credit.
        w[0]=ceramic==6 ? Tank{6.,.002,2000.} : Tank{ceramic,.004,1200.};
        w[1]={.010,.080,125.};
        w[2]={31.36*max(1,hybrids),.053/max(1,hybrids),hybrids/.015};
        w[3]={557.6,links==1?.0365:.03125,links ? 1./(links==1?.065:.060):0.};
        State x{},d{};
        for(double& v:x.v) v=start;
        x.ov=x.witness=start;
        double next[2], peak[2];
        bool active[2];
        for (int n=0;n<2;n++) {
            const double local=std::fmod(phase+(n ? period*(1.-shift) : 0.),period);
            const double l=inductance[n], full=period*(1.-vin/(start+vf))*vin/l;
            const double m=mean*(n ? 1.-share : share);
            peak[n]=pk ? pk : (2*m>=full ? m+full*.5 : sqrt(2*m*full));
            double valley=max(0.,peak[n]-full);
            const double rise=(peak[n]-valley)*l/vin;
            active[n]=local < rise;
            x.j[n]=active[n] ? valley+local*vin/l
                     : max(0.,peak[n]-(local-rise)*(start+vf-vin)/l);
            double frac=active[n]?0.:1.;
            f[n]={-period,frac,frac};
            next[n]=period-local;
            export0+=(peak[n]+valley)*.5*(peak[n]-valley)/full*vin/(start+vf);
        }
        auto p0=slope(0.,x,d);
        double initial=store(x,p0.chip),magnetic=winding(x);
        double hit=-1., sensed=-1., continuous=0., end=-1., stop=-1.;
        double source=0., heat=0., output=0., peak_v=start, peak_sw=0., peak_stack=0.,
            peak_gyc=0., peak_chip=0., peak_bulk=0., max_cap=0., peak_rect=0., at_peak=0.,
            over95=0., max95=0., sw95=0., maxsw95=0., sw100=0., over85=0., over60sw=0., over80=0., q2=0., time=0.;
        Point p{};
        bool stopped=false;
        const int stride=max(1,int(std::round(.20/dt)));
        for(int step=0;step*dt < 6000.;step++) {
            const double now=step*dt;
            if(!stopped && now+1.e-10>=cutoff) {
                stopped=true;
                stop=now;
            }
            for(int n=0;n<2;n++) {
                if(now+1.e-10>=next[n]) {
                    next[n]+=period;
                    active[n]=true;
                }
                if(x.j[n]>=peak[n] || stopped) active[n]=false;
                f[n].change(now,edge,active[n]?0.:1.);
            }
            slope(now,x,d);
            State mid=move(x,d,.5*dt);
            p=slope(now+.5*dt,mid,d);
            // A one-sided zero in the half-step prevents midpoint from taking the remaining tail.
            for (int n=0;n<2;n++)
                if(mid.j[n]==0. && x.j[n]>0. && d.j[n]==0.) d.j[n]=-2*x.j[n]/dt;
            x=move(x,d,dt);
            time=now+dt;
            source+=dt*p.power;
            heat+=dt*p.loss;
            output+=dt*p.out;
            if(p.hv>peak_v) peak_v=p.hv, at_peak=now+.5*dt;
            peak_sw=max(peak_sw,p.sw);
            peak_stack=max(peak_stack,p.stack);
            peak_gyc=max(peak_gyc,std::abs(p.gyc));
            peak_chip=max(peak_chip,std::abs(p.chip)/6);
            peak_bulk=max(peak_bulk,std::abs(p.bulk));
            max_cap=links ? max(max_cap,p.cap) : 0.;
            peak_rect=max(peak_rect,p.signal);
            over95=p.hv>95 ? over95+dt : 0.;
            max95=max(max95,over95);
            sw95=p.sw>95 ? sw95+dt : 0.;
            maxsw95=max(maxsw95,sw95);
            sw100+=dt*(p.sw>100);
            over85+=dt*(p.hv>85);
            over80+=dt*(p.hv>80);
            over60sw+=dt*(p.sw>60);
            q2+=dt*p.signal*p.signal;
            if(x.witness>=monitor && sensed<0.) {
                sensed=time;
                if(trip>0.) cutoff=min(cutoff,time+trip);
            }
            if(hit<0.) {
                continuous=x.ov>=pickup ? continuous+dt : 0.;
                if(continuous+1.e-10>=delay) {
                    hit=time-continuous;
                    cutoff=min(cutoff,time+.12035);
                }
            }
            if(plot && step%stride==0)
                std::cout<<"T "<<time<<' '<<p.hv<<' '<<x.ov<<' '<<x.witness<<' '
                         <<x.j[0]<<' '<<x.j[1]<<' '<<p.signal<<' '<<p.sw<<' '<<p.gyc<<'\n';
            if(stopped && end<0. && x.j[0]+x.j[1]<1.e-12) end=time;
            if(end>=0. && now-end>40.) break;
        }
        assert(end>=stop && stop>=0.);
        const double residual=store(x,slope(time,x,d).chip)-initial;
        const double err=source+magnetic-heat-output-residual;
        std::cout<<"R "<<peak[0]<<' '<<peak[1]<<' '<<hit<<' '<<sensed<<' '<<stop<<' '<<end<<' '
          <<peak_v<<' '<<at_peak<<' '<<x.v[0]<<' '<<max_cap<<' '<<peak_stack<<' '<<peak_sw<<' '
          <<peak_rect<<' '<<q2/1e6<<' '<<peak_gyc<<' '<<peak_chip<<' '<<peak_bulk<<' '<<over60sw<<' '
          <<over80<<' '<<over85<<' '<<max95*1000<<' '
          <<maxsw95*1000<<' '<<sw100<<' '<<magnetic/1000<<' '<<source/1000<<' '
          <<heat/1000<<' '<<output/1000<<' '<<residual/1000<<' '<<err<<'\n';
    }
};

int main() {
    std::cout<<std::setprecision(12);
    Case q{};
    while(std::cin>>q.vin>>q.start>>q.period>>q.shift>>q.mean>>q.share>>q.pk
        >>q.inductance[0]>>q.inductance[1]>>q.edge>>q.neck>>q.links>>q.hybrids
        >>q.ceramic>>q.vf>>q.tau>>q.pickup>>q.delay>>q.cutoff>>q.witness_tau>>q.monitor
        >>q.trip>>q.phase>>q.dt>>q.plot) {
        assert(q.dt>0. && q.dt<=.005 && q.period>0.);
        q.run();
        q=Case{};
    }
    return std::cin.eof()?0:1;
}
