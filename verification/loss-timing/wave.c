/* Backward-Euler branch replay. Three DC paths with four local series RLC
   branches apiece. No imposed export current, only a ceiling on the taper.
   The rectifier conducts until zero. Mechanical losses are external stimuli.
   Units are V, A, us, uF, uH, ohms. */
#include <math.h>

static double max2(double a,double b) { return a>b?a:b; }
static double min2(double a,double b) { return a<b?a:b; }

/* The path matrix is symmetric positive definite. Coordinate descent solves
   the strictly convex box problem. Upper multiplier = voltage needed from the
   cut pair, lower multiplier = reverse voltage sustained by the rectifier.
   The caller checks the separate KKT residual in volts. */
static int solve(double a[3][3],double b[3],double hi[3],double i[3]) {
    for (int q=0;q<160;q++) {
        double err=0.;
        for (int n=0;n<3;n++) {
            double v=b[n];
            for (int k=0;k<3;k++) if (n!=k) v-=a[n][k]*i[k];
            double x=min2(hi[n],max2(0.,v/a[n][n]));
            err=max2(err,fabs(x-i[n]));
            i[n]=x;
        }
        if (err<1.e-10) return q+1;
    }
    return -1;
}

/* Parameters: time step, head C/R/L, pitch loop L, branch L, tail L,
   initial mean load, aperture of first commanded opening (integer step),
   four [C, R, L] local branches. Initial vector [head V, 3 exports, 12
   capacitor internal voltages, 12 capacitor currents]. Input per step:
   3 converter currents, demand current and relative switch ceiling.
   Observation: bank, head, load, source, KCL, KKT, 3 tee volts,
   3 J104 volts, 3 HV_LOCAL volts, 3 branch amps, 3 switch V, 3 ceilings. */
int coupled(int samples, const double *p, const double *initial,
            const double *in, double *out) {
    double h=p[0],cl=h/p[1],rl=p[2],lh=p[3]/h,along=p[4]/h;
    double lb=p[5]/h,post=p[6]/h;
    double bank=initial[0],load=p[7],zin=rl+lh+cl;
    double i[3],cap[3][4],ic[3][4],threshold[3]={1.e5,1.e5,1.e5};
    double g[4],l[4],step[4],z=0.;
    double a[3][3],rt[3][3],lt[3][3],aux[3]={0.};
    for (int k=0;k<4;k++) {
        step[k]=h/p[9+3*k];
        l[k]=p[11+3*k]/h;
        g[k]=1./(p[10+3*k]+l[k]+step[k]);
        z+=g[k];
    }
    z=1./z;
    for (int n=0;n<3;n++) {
        i[n]=initial[1+n];
        for (int k=0;k<4;k++) {
            cap[n][k]=initial[4+4*n+k];
            ic[n][k]=initial[16+4*n+k];
        }
        for (int k=0;k<3;k++) {
            double pitch=1.+min2(n,k);
            rt[n][k]=.0004+.002*pitch;
            lt[n][k]=pitch*along;
            aux[n]+=.001*2.8*pitch;
            a[n][k]=rt[n][k]+lt[n][k]+zin;
        }
        a[n][n]+=lb+.068+z;
    }
    for (int q=0;q<samples;q++,in+=5,out+=24) {
        double old[3]={i[0],i[1],i[2]},oldhead=i[0]+i[1]+i[2]-load;
        double b[3],v[3],lim[3];
        load=in[3];
        for (int n=0;n<3;n++) {
            double weighted=in[n];
            for (int k=0;k<4;k++) weighted+=g[k]*(cap[n][k]-l[k]*ic[n][k]);
            v[n]=z*weighted;
            b[n]=v[n]-.45-bank+zin*load+lh*oldhead+lb*i[n]+aux[n];
            for (int k=0;k<3;k++) b[n]+=lt[n][k]*i[k];
            if (q==(int)p[8]) threshold[n]=i[n];
            lim[n]=in[4]*threshold[n];
        }
        if (solve(a,b,lim,i)<0) return -1;
        double total=i[0]+i[1]+i[2];
        double bus_i=total-load;
        bank+=cl*bus_i;
        double head=bank+rl*bus_i+lh*(bus_i-oldhead);
        out[0]=bank; out[1]=head; out[2]=load; out[3]=total;
        out[4]=out[5]=0.;
        for (int n=0;n<3;n++) {
            double node=v[n]-z*i[n],test=i[n]-in[n];
            for (int k=0;k<4;k++) {
                double current=g[k]*(node-cap[n][k]+l[k]*ic[n][k]);
                cap[n][k]+=step[k]*current;
                ic[n][k]=current;
                test+=current;
            }
            double tee=head-aux[n];
            for (int k=0;k<3;k++) tee+=rt[n][k]*i[k]+lt[n][k]*(i[k]-old[k]);
            double drop=node-.45-tee-.068*i[n]-lb*(i[n]-old[n]);
            double kkt=0.;
            if (i[n]>0.) kkt=max2(kkt,-drop);
            if (i[n]<lim[n]) kkt=max2(kkt,drop);
            out[4]=max2(out[4],fabs(test));
            out[5]=max2(out[5],kkt);
            out[6+n]=tee;
            out[9+n]=tee+.030*i[n]+post*(i[n]-old[n]);
            out[12+n]=node;
            out[15+n]=i[n]; out[18+n]=drop; out[21+n]=lim[n];
        }
    }
    return 0;
}
