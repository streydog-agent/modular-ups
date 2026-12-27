/* Lossless differential delay graph. Units ns, pF, mm, V, ohms.
 * Each link has two independent travelling waves. Exact shunt RC solution
 * over a step with incoming waves held constant. No common-mode model. */
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

enum { CAPACITY = 36, DELAY = 1024 };
typedef struct {
    double y, c, v, sum, alpha;
} Node;
typedef struct {
    int from, to, delay, pos;
    double z, out[DELAY], back[DELAY];
} Line;
static Node node[CAPACITY];
static Line line[CAPACITY];

static void link_nodes(int j, int from, int to, double z, double delay,
                       double dt, double dc, double load)
{
    Line *w = &line[j];
    *w = (Line){.from=from, .to=to, .z=z, .delay=(int)round(delay/dt)};
    assert(w->delay>0 && w->delay<DELAY);
    node[from].y += 1/z;
    node[to].y += 1/z;
    for (int k=0; k<w->delay; k++) {
        w->out[k]  = .5*dc*(1+load*z);
        w->back[k] = .5*dc*(1-load*z);
    }
}

static void edge(int n, double first, double pitch, double tail, double stub,
                 double z, double cap, double rs, double rt, double velocity,
                 double rise, double dt)
{
    const double tap = 1./96000, end = rt>0 ? 1/rt : 0, near = 1./120;
    const double dc = -5/(1+rs*(near+n*tap+end)), launch = 7.4577;
    const int nodes = 2*n+4, lines = nodes-1;
    assert(n>=1 && nodes<=CAPACITY);
    node[0]=(Node){.y=1/rs, .c=8};
    node[1]=(Node){.c=1};
    node[n+2]=(Node){.y=end, .c=3};
    node[n+3]=(Node){.y=near, .c=1};
    for (int i=0; i<n; i++) {
        node[i+2]=(Node){.c=2};
        node[n+4+i]=(Node){.y=tap, .c=cap};
    }
    link_nodes(0, 0, 1, 120, launch/180, dt, dc, near+n*tap+end);
    link_nodes(1, 1, n+3, 120, 1.9375/180, dt, dc, near);
    for (int i=0; i<n; i++) {
        link_nodes(2+i, i+1, i+2, z, (i ? pitch : first-launch)/velocity,
                   dt, dc, (n-i)*tap+end);
        link_nodes(2+n+i, i+2, n+4+i, 120, stub/180, dt, dc, tap);
    }
    link_nodes(lines-1, n+1, n+2, z, tail/velocity, dt, dc, end);
    for (int i=0; i<nodes; i++) {
        node[i].v=dc;
        node[i].alpha=-expm1(-dt*node[i].y*1000/node[i].c);
    }
    double first_at=200, last_at=0, peak=0, slope=1e9, ripple=0;
    int recross=0, done[16]={0};
    const int steps=(int)round((n<=6 ? 90 : 150)/dt);
    for (int k=0; k<steps; k++) {
        double t=dt*k-20;
        for (int i=0; i<nodes; i++) node[i].sum=0;
        node[0].sum=5*tanh(log(9.)*t/rise)/rs;
        for (int i=0; i<lines; i++) {
            Line *w=&line[i];
            node[w->from].sum+=2*w->back[w->pos]/w->z;
            node[w->to].sum+=2*w->out[w->pos]/w->z;
        }
        for (int i=0; i<nodes; i++) {
            Node *r=&node[i];
            double change=r->alpha*(r->sum/r->y-r->v);
            r->v+=change;
            if (i<n+4) continue;
            int j=i-n-4;
            if (r->v>peak) peak=r->v;
            if (r->v>=-.2 && first_at>t) first_at=t;
            if (r->v>=.2 && !done[j]) {
                last_at=t;
                done[j]=1;
            }
            if (done[j] && r->v<-.2) recross=1;
            if (fabs(r->v)<=.2 && change/dt<slope) slope=change/dt;
            if (k>=steps-10) ripple=fmax(ripple,fabs(r->v+dc));
        }
        for (int i=0; i<lines; i++) {
            Line *w=&line[i];
            double incoming=w->out[w->pos];
            w->out[w->pos]=node[w->from].v-w->back[w->pos];
            w->back[w->pos]=node[w->to].v-incoming;
            if (++w->pos==w->delay) w->pos=0;
        }
    }
    for (int i=0; i<n; i++) assert(done[i]);
    printf("%.5f %.5f %.5f %.5f %.5f %.5f %d\n", -dc,peak,first_at,last_at,slope,ripple,recross);
}

int main(void)
{
    int n;
    double first,pitch,tail,stub,z,c,rs,rt,v,rise,dt;
    while (scanf("%d%lf%lf%lf%lf%lf%lf%lf%lf%lf%lf%lf",
                 &n,&first,&pitch,&tail,&stub,&z,&c,&rs,&rt,&v,&rise,&dt)==12)
        edge(n,first,pitch,tail,stub,z,c,rs,rt,v,rise,dt);
    return !feof(stdin);
}
