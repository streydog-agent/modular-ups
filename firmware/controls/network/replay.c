/* Reduce each one-microsecond cell of the existing #50 model, without
 * reimplementing its controller, sensor, selector or nonlinear pulse map. */
#include "plant.h"
#include <math.h>
#include <stdlib.h>

int replay(const double *p,const Driver *d,int pilot,double *metrics) {
    int n=(int)p[duration_us],edge=(int)p[event_us];
    if(pilot<0 || pilot>2 || p[mask]!=(1<<pilot) || p[h_us]!=1. ||
       edge<100000 || n<edge+20000 || n>150000) return 0;
    double (*y)[outputs]=calloc((size_t)n,sizeof *y);
    if (!y) return 0;
    double stats[3];
    int k=simulate(p,d,n,*y,1,stats),ok=(k==n && stats[0]<1.e-5);
    if (ok) {
        double f=p[dc_load]+48.5*p[line_bias]+.25;
        double arm_min=100.,arm_max=0.,delta=0.,vmin=100.;
        double local_min=1.e6,supply_min=1.e6;
        int a=0,b=0;
        int m=local0+pilot*(local1-local0),e=bulk0+pilot*(bulk1-bulk0);
        for(int i=edge-100000;i<edge+20000;i++) {
            if (y[i][usec]!=i || !isfinite(y[i][bus]) || !isfinite(y[i][readback])) ok=0;
            if(i<edge) {
                arm_min=fmin(arm_min,y[i][readback]);
                arm_max=fmax(arm_max,y[i][readback]);
                delta=fmax(delta,fabs(y[i][readback]-y[i][bus]));
                continue;
            }
            double u=y[i][m]*y[i][e],v=y[i][source]*y[i][bus];
            if(!isfinite(u) || !isfinite(v)) ok=0;
            if(u<f) a=i-edge+1;
            if(v<f) b=i-edge+1;
            if(i>=edge+2000) {
                local_min=fmin(local_min,u);
                supply_min=fmin(supply_min,v);
            }
            vmin=fmin(vmin,y[i][bus]);
        }
        double values[]={arm_min,arm_max,delta,a,b,local_min,supply_min,vmin,
            y[n-1][res_j],y[n-1][fet_j],y[n-1][gate_ok],y[n-1][confirm],y[n-1][verdict]};
        for(size_t j=0;j<sizeof values/sizeof *values;j++) {
            if(!isfinite(values[j])) ok=0;
            metrics[j]=values[j];
        }
    }
    free(y);
    return ok;
}
