// Grid search for low-current escape and fan-out. KiCad 9 remains the
// independent geometric and electrical acceptance check. All distances in mm.
// Routing layers in this file are compact indices assigned by router.py.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <queue>
#include <set>
#include <stdexcept>
#include <tuple>
#include <vector>

using namespace std;
using Cells = vector<int>;
using P = pair<double, double>;
constexpr int INF = 1 << 30;

struct Pin {
    int index, layers;
};
struct Group {
    bool rail, ordered;
    vector<Pin> pins;
};
struct Path {
    Cells wire;
    bool drill;
};
struct Net {
    int id, profile, layers;
    int viaCost, bendCost;
    vector<Group> groups;
    vector<Path> result;
};
struct Rule {
    double width, gap;
    vector<int16_t> fixed;
    vector<uint16_t> used;
    // Each stencil is a list of lattice offsets: line-line,
    // line-via, via-line and via-via for one counterpart rule.
    vector<array<Cells, 4>> stencil;
};
struct Node {
    int dist, parent, visit;
};
struct Task {
    int estimate, distance, index;
    bool operator<(const Task& b) const {
        if (estimate != b.estimate) return estimate > b.estimate;
        if (distance != b.distance) return distance < b.distance;
        return index > b.index;
    }
};

class Router {
    int W, H, N, L, V, M;
    int viaGrid;
    double width, height, p, via, edge, viaGap, guard;
    vector<Net> nets;
    vector<Rule> rules;
    vector<Node> search;
    vector<uint16_t> history;
    vector<uint8_t> target, noVia;
    map<int, vector<uint8_t>> planes;
    Cells tree, temporary;
    int mark = 0, level = 0;
    bool hard = false;

    int x(int i) const { return i % W; }
    int y(int i) const { return (i % N)/W; }
    int z(int i) const { return i / N; }
    double mmx(int i) const { return x(i)*p; }
    double mmy(int i) const { return y(i)*p; }
    int site(double x, double y) const {
        if (x < 0 || x > width || y < 0 || y > height)
            throw runtime_error("endpoint outside board");
        return int(lround(y/p))*W+int(lround(x/p));
    }
    int cost(double mm) const { return int(lround(mm*10/p)); }
    int octile(int a, int b) const {
        int dx = abs(x(a)-x(b)), dy = abs(y(a)-y(b));
        return max(dx,dy)*10+min(dx,dy)*4;
    }
    bool diag(int d) const { return abs(d) == W-1 || abs(d) == W+1; }
    bool viaPoint(int t) const { return t >= V; }
    int viaAt(int t) const { return V+t%N; }
    int profile(double w, double c) {
        for (int i=0; i<(int)rules.size(); ++i)
            if (rules[i].width == w && rules[i].gap == c) return i;
        Rule r{};
        r.width=w; r.gap=c;
        rules.push_back(move(r));
        return (int)rules.size()-1;
    }

    template<class F>
    void region(double x1, double y1, double x2, double y2, double g, F f) const {
        const int left = max(0, (int)floor((x1-g)/p));
        const int right = min(W-1, (int)ceil((x2+g)/p));
        for (int j=max(0, (int)floor((y1-g)/p)); j<=min(H-1,(int)ceil((y2+g)/p)); j++)
            for (int i=left; i<=right; i++) f(i+j*W, i*p, j*p);
    }
    static double distance(double u, double v, double a, double b, double c, double d) {
        double dx = c-a, dy = d-b, denom = dx*dx+dy*dy;
        double t = denom ? clamp(((u-a)*dx+(v-b)*dy)/denom,0.,1.) : 0.;
        return hypot(u-a-t*dx,v-b-t*dy);
    }
    static vector<P> polygon() {
        int count; cin >> count;
        if (count < 3) throw runtime_error("polygon needs >=3 vertices");
        vector<P> poly(count);
        for (auto& [x,y] : poly) cin >> x >> y;
        return poly;
    }
    template<class F>
    void scan(const vector<P>& poly, double g, F f) const {
        double x1=width, y1=height, x2=0, y2=0;
        for (auto [x,y] : poly) {
            x1=min(x,x1); x2=max(x,x2); y1=min(y,y1); y2=max(y,y2);
        }
        region(x1,y1,x2,y2,g,[&](int i, double u, double v) {
            bool inside=false;
            double r=INF;
            P last=poly.back();
            for (auto point : poly) {
                auto [a,b]=last;
                auto [c,d]=point;
                if ((b>v)!=(d>v) && u < a+(c-a)*(v-b)/(d-b)) inside=!inside;
                r=min(r,distance(u,v,a,b,c,d));
                last=point;
            }
            f(i, inside ? -r : r);
        });
    }
    static void stain(int16_t& cell, int owner) {
        if (!owner || (cell && cell!=owner)) cell=-1;
        else cell=(int16_t)owner;
    }
    // Negative distances are inside. A pad, via or paste aperture may
    // prohibit drilling even when it belongs to the current net.
    void obstacle(int s, double r, int owner, int mask, double gap,
                  bool drills, double sameNetViaGap=-1) {
        for (auto& rule : rules) {
            const double c=max(rule.gap,gap);
            if (r < c+rule.width*.5+guard)
                for (int j=0; j<L; ++j) if (mask & (1<<j))
                    stain(rule.fixed[s+j*N],owner);
            if (!drills) continue;
            if (sameNetViaGap>=0 && r < via*.5+sameNetViaGap-1e-8)
                rule.fixed[V+s]=-1;
            else if (r < c+via*.5-1e-8)
                stain(rule.fixed[V+s],owner);
        }
    }
    void setup() {
        for (auto& rule : rules) {
            rule.fixed.resize(M);
            rule.used.resize(M);
            for (int i=0; i<N; ++i) {
                const double u=mmx(i), v=mmy(i);
                const double e=min({u,v,width-u,height-v});
                if (e < edge+.5*rule.width-1e-8)
                    for (int j=0; j<L; j++) rule.fixed[i+j*N]=-1;
                if (e < edge+.5*via-1e-8) rule.fixed[i+V]=-1;
            }
            for (auto& other : rules) {
                rule.stencil.emplace_back();
                auto& offsets=rule.stencil.back();
                for (int k=0; k<4; k++) {
                    double radius=.5*((k&2 ? via : rule.width)+(k&1 ? via : other.width));
                    radius+=max(rule.gap,other.gap);
                    // Diagonal samples are sqrt(2)*pitch apart. Guard
                    // against missing a worst-case half step in between.
                    const double threshold=radius*radius+(k==3 ? 0 : .5*p*p)-1e-10;
                    const int span=int(ceil(radius/p))+1;
                    for (int b=-span; b<=span; ++b)
                        for (int a=-span; a<=span; ++a)
                            if ((a*a+b*b)*p*p < threshold) offsets[k].push_back(b*W+a);
                }
            }
        }
        search.resize(V);
        history.resize(M);
        target.resize(V);
        noVia.resize(N);
    }
    void addGroup(Net& net) {
        Group g;
        int n; cin >> g.rail >> g.ordered >> n;
        for (int j=0; j<n; ++j) {
            double a,b; int layers;
            cin >> a >> b >> layers;
            g.pins.push_back({site(a,b),layers & net.layers});
        }
        net.groups.push_back(move(g));
    }
    template<class F>
    void centres(const Net& net, F f) const {
        for (const auto& path : net.result) {
            int prev=-1;
            for (int a : path.wire) {
                if (prev>=0 && z(prev)!=z(a)) f(viaAt(a));
                f(a);
                prev=a;
            }
            if (path.drill) f(viaAt(prev));
        }
    }
    // The origin may be near a board edge. Modulo-wrap cells must never
    // poison copper on the opposite edge, including for wide profiles.
    void occupy(const Net& net, int change) {
        auto& rule=rules[net.profile];
        int r=0;
        for (auto& other : rules) {
            auto& st=rule.stencil[r++];
            auto record=[&](int from, int base, const Cells& offsets) {
                for (int d : offsets) {
                    int to=base+d;
                    if (to<0 || to>=M || z(to)!=z(base) || abs(x(to)-x(from))>W/2) continue;
                    other.used[to]+=change;
                }
            };
            centres(net,[&](int a) {
                if (viaPoint(a)) {
                    for (int j=0; j<L; ++j) record(a,a%N+j*N,st[2]);
                    record(a,a,st[3]);
                } else {
                    record(a,a,st[0]);
                    record(a,viaAt(a),st[1]);
                }
            });
        }
    }
    bool denied(const Net& net, int s) const {
        const Rule& rule=rules[net.profile];
        const int owner=rule.fixed[s];
        return (owner && owner!=net.id) || (hard && rule.used[s]);
    }
    int crowd(const Net& net, int s) const {
        if (hard) return 0;
        return history[s]+(rules[net.profile].used[s] ? level : 0);
    }
    void aim(int a) {
        if (target[a]) return;
        target[a]=1;
        tree.push_back(a);
    }
    void attach(const Net& net, int i, int mask) {
        for (int j=0; j<L; j++)
            if ((mask & net.layers & (1<<j)) && !denied(net,i+j*N)) aim(i+j*N);
    }
    void drill(const Net& net, int i) {
        attach(net,i,net.layers);
        region(mmx(i),mmy(i),mmx(i),mmy(i),via+viaGap,[&](int k, double u, double v) {
            if (hypot(u-mmx(i),v-mmy(i)) < via+viaGap-1e-8) {
                if (!noVia[k]) temporary.push_back(k);
                noVia[k]=1;
            }
        });
    }
    void resetTree() {
        for (int a : tree) target[a]=0;
        tree.clear();
    }
    void resetDrills() {
        for (int i : temporary) noVia[i]=0;
        temporary.clear();
    }
    int angle(int d1, int d2) const {
        if (!d1 || !d2 || d1==d2 || abs(d1)>=N || abs(d2)>=N) return 0;
        const int d1y=(d1>W/2)-(d1<-W/2), d2y=(d2>W/2)-(d2<-W/2);
        int dot=(d1-d1y*W)*(d2-d2y*W)+d1y*d2y;
        return dot>0 ? 1 : (dot==0 ? 4 : 10);
    }
    int style(const Net& net, const Cells& w, bool drill) const {
        int prev=-1, last=0, length=0, score=0;
        for (int a : w) {
            if (prev!=-1) {
                const int d=a-prev;
                if (z(a)!=z(prev)) {
                    score+=net.viaCost;
                    last=0;
                } else {
                    score+=diag(d) ? 14 : 10;
                    if (d!=last) {
                        score+=net.bendCost*angle(last,d);
                        if (last && length*p<.34) score+=cost(.38);
                        length=0;
                    }
                    last=d; length++;
                }
            }
            prev=a;
        }
        return score+(drill ? min(net.viaCost, cost(2.2)) : 0);
    }
    int style(const Net& net) const {
        int score=0;
        for (const auto& path : net.result) score+=style(net,path.wire,path.drill);
        return score;
    }
    // Rewrite runs using only axis-aligned or 45-degree segments. The
    // splice is accepted only on the active layer with no new conflicts
    // and a lower whole-path score including both neighbouring bends.
    void polish(const Net& net, Path& path) const {
        auto& w=path.wire;
        if (w.size()<3) return;
        int best=style(net,w,path.drill);
        for (int round=0; round<10; round++) {
            Cells b{0};
            for (int i=1; i+1<(int)w.size(); ++i)
                if (w[i+1]-w[i]!=w[i]-w[i-1]) b.push_back(i);
            b.push_back((int)w.size()-1);
            bool done=false;
            for (int span=(int)b.size()-1; span>=2 && !done; span--) {
                for (int u=0; u+span<(int)b.size() && !done; u++) {
                    int i=b[u], j=b[u+span], a=w[i], c=w[j];
                    if (z(a)!=z(c)) continue;
                    int dx=x(c)-x(a), dy=y(c)-y(a);
                    int sx=(dx>0)-(dx<0), sy=((dy>0)-(dy<0))*W;
                    int line=abs(dx)>abs(dy) ? sx : sy;
                    int nline=abs(abs(dx)-abs(dy));
                    int slant=sx+sy, nslant=min(abs(dx),abs(dy));
                    Cells replacement;
                    auto splice=[&](int first, int count, int mid, int n, int tail) {
                        Cells seg; seg.reserve(count+n+tail+1);
                        int pos=a;
                        auto follow=[&](int dir,int len) {
                            for (int k=0;k<len;k++) {
                                pos+=dir;
                                if (denied(net,pos) || rules[net.profile].used[pos]) return false;
                                seg.push_back(pos);
                            }
                            return true;
                        };
                        if (!follow(first,count) || !follow(mid,n) || !follow(first,tail) || pos!=c)
                            return;
                        Cells temp(w.begin(),w.begin()+i+1);
                        temp.insert(temp.end(),seg.begin(),seg.end());
                        temp.insert(temp.end(),w.begin()+j+1,w.end());
                        int trial=style(net,temp,path.drill);
                        if (trial<best) {
                            replacement=move(temp);
                            best=trial;
                            done=true;
                        }
                    };
                    splice(line,nline,slant,nslant,0);
                    if (nslant && nline) {
                        splice(slant,nslant,line,nline,0);
                        if (span>2) {
                            for (int k=1; k<nline; k++) splice(line,k,slant,nslant,nline-k);
                            for (int k=1; k<nslant; k++) splice(slant,k,line,nline,nslant-k);
                        }
                    }
                    if (done) w=move(replacement);
                }
            }
            if (!done) break;
        }
    }
    // The target is the entire existing tree. Guide the queue toward a
    // nearby part of it. With no hard congestion legal alternatives can
    // still be negotiated on the next pass.
    bool branch(Net& net, Pin pin, bool rail, int guide, int sweep) {
        const vector<uint8_t>* area=rail ? &planes.at(net.id) : nullptr;
        if (guide<0 && !rail) return false;
        int finish=-1, best=INF;
        bool landing=false;
        priority_queue<Task> q;
        ++mark;
        auto push=[&](int a,int prev,int d) {
            Node& v=search[a];
            if (v.visit==-mark || (v.visit==mark && v.dist<=d) || d>=best) return;
            v={d,prev,mark};
            // Lower the search weight in the cleanup sweep. Short and
            // unobstructed paths reach the goal before expensive vias.
            const int h=rail ? 0 : octile(a,guide);
            const int weight=hard ? (sweep==0 ? 117 : 104) : 140;
            q.push({d+weight*h/100,d,a});
        };
        for (int j=0; j<L; ++j) {
            int a=pin.index+j*N;
            if ((pin.layers & (1<<j)) && !denied(net,a)) push(a,-1,crowd(net,a));
        }
        while (!q.empty()) {
            auto [f,d,a]=q.top(); q.pop();
            if (f>=best) break;
            auto& at=search[a];
            if (at.visit==-mark || at.dist!=d) continue;
            at.visit=-mark;
            if (target[a]) {
                finish=a; landing=false; break;
            }
            const int i=a%N;
            int direction=at.parent<0 ? 0 : a-at.parent;
            const bool viaOK=abs(direction)<N && !denied(net,V+i) && !noVia[i];
            if (viaOK) {
                int snap=((x(i)%viaGrid)!=0)+((y(i)%viaGrid)!=0);
                int extra=cost(.11)*snap+crowd(net,V+i)*7;
                if (rail && (*area)[i]) {
                    int trial=d+min(net.viaCost,cost(2.2))+extra;
                    if (trial<best) {
                        finish=a; best=trial; landing=true;
                    }
                }
                if (!rail) {
                    for (int j=0; j<L; ++j) {
                        if (!(net.layers & (1<<j)) || j==z(a)) continue;
                        int b=i+j*N;
                        if (!denied(net,b))
                            push(b,a,d+net.viaCost+extra+crowd(net,b));
                    }
                }
            }
            for (int step : {1,-1,W,-W,W+1,W-1,-W+1,-W-1}) {
                int b=a+step;
                if (b<0 || b>=V || denied(net,b)) continue;
                int delta=(diag(step) ? 14 : 10)+net.bendCost*angle(direction,step);
                push(b,a,d+delta+crowd(net,b));
            }
        }
        if (finish<0) {
            if (!hard) cerr<<"blocked net "<<net.id<<" at "<<mmx(pin.index)<<","<<mmy(pin.index)
                           <<" mask "<<pin.layers<<" to "<<guide<<"\n";
            return false;
        }
        Path path{{},landing};
        for (int a=finish; a>=0; a=search[a].parent) path.wire.push_back(a);
        reverse(path.wire.begin(),path.wire.end());
        if (hard) polish(net,path);
        // Do not attach other layers before the path has been validated.
        int prev=-1;
        for (int a : path.wire) {
            aim(a);
            if (prev>=0 && z(a)!=z(prev)) {
                if (noVia[a%N]) return false;
                drill(net,a%N);
            }
            prev=a;
        }
        if (landing) {
            if (noVia[finish%N]) return false;
            drill(net,finish%N);
        }
        attach(net,pin.index,pin.layers);
        net.result.push_back(move(path));
        return true;
    }
    bool connect(Net& net, const Group& g, int sweep) {
        auto left=g.pins;
        resetTree();
        if (!g.rail) {
            int root=0;
            if (!g.ordered) {
                int nearest=INF;
                for (int i=0; i<(int)left.size(); ++i)
                    for (int j=i+1; j<(int)left.size(); ++j) {
                        int d=octile(left[i].index,left[j].index);
                        if (d<nearest) { nearest=d; root=(sweep%2==0 ? i : j); }
                    }
            }
            attach(net,left[root].index,left[root].layers);
            if (tree.empty()) {
                if (!hard) cerr<<"blocked root "<<net.id<<" at "<<mmx(left[root].index)<<","
                               <<mmy(left[root].index)<<"\n";
                return false;
            }
            left.erase(left.begin()+root);
        }
        while (!left.empty()) {
            int chosen=0, best=INF, guide=-1;
            if (!g.rail) {
                for (int j=0; j<(int)left.size(); j++) {
                    for (int a : tree) {
                        int d=octile(a,left[j].index);
                        if (!(left[j].layers & (1<<z(a)))) d+=net.viaCost/2;
                        if (d<best) {
                            chosen=j; guide=a; best=d;
                        }
                    }
                    if (g.ordered) break;
                }
            }
            if (!branch(net,left[chosen],g.rail,guide,sweep)) return false;
            left.erase(left.begin()+chosen);
        }
        return true;
    }
    bool route(Net& net, int sweep) {
        occupy(net,-1);
        const int before=hard ? style(net) : INF;
        vector<Path> old=move(net.result);
        net.result.clear();
        bool ok=true;
        for (auto& g : net.groups)
            if (!connect(net,g,sweep)) { ok=false; break; }
        resetTree();
        resetDrills();
        if (!ok || (hard && style(net)>=before)) net.result=move(old);
        occupy(net,1);
        return ok;
    }
    int conflicts(Net& net, bool train) {
        // Temporarily remove one net, including all of its same-net
        // overlaps. A positive remainder belongs to a different net.
        occupy(net,-1);
        int count=0;
        auto& rule=rules[net.profile];
        centres(net,[&](int a) {
            if (!rule.used[a]) return;
            count++;
            if (!train) return;
            auto learn=[&](int s,int d) {
                if (s>=0 && s<M && z(s)==z(a) && abs(x(s)-x(a))<W/2)
                    history[s]=uint16_t(min(30000,int(history[s])+d));
            };
            learn(a,22);
            for (auto k : rule.stencil[net.profile][0]) learn(a+k,3);
        });
        occupy(net,1);
        return count;
    }
    int totalStyle() const {
        int s=0;
        for (auto& net : nets) s+=style(net);
        return s;
    }
    void output() const {
        cout<<fixed<<setprecision(6);
        for (auto& net : nets) {
            const double width=rules[net.profile].width;
            auto segment=[&](int a, int b) {
                if (a==b) return;
                cout<<"T "<<net.id<<" "<<z(a)<<" "<<mmx(a)<<" "<<mmy(a)<<" "
                    <<mmx(b)<<" "<<mmy(b)<<" "<<width<<"\n";
            };
            auto hole=[&](int a) {
                cout<<"V "<<net.id<<" 0 "<<mmx(a)<<" "<<mmy(a)<<" 0 0 "<<via<<"\n";
            };
            for (auto& path : net.result) {
                const auto& w=path.wire;
                int head=w.front();
                for (size_t j=1; j<w.size(); ++j) {
                    int a=w[j-1], b=w[j];
                    if (z(a)!=z(b)) {
                        segment(head,a); hole(a); head=b;
                    } else if (j>1 && b-a!=a-w[j-2]) {
                        segment(head,a); head=a;
                    }
                }
                segment(head,w.back());
                if (path.drill) hole(w.back());
            }
        }
    }

public:
    void read() {
        string action;
        cin >> action >> width >> height >> p >> L >> via >> edge >> viaGrid >> viaGap;
        if (action!="R1" || !(p>0 && p<edge && L>=1 && L<=8))
            throw runtime_error("invalid header");
        W=int(ceil(width/p))+1; H=int(ceil(height/p))+1;
        N=W*H; V=L*N; M=V+N;
        bool ready=false;
        guard=.5*p*p/.4;
        while (cin >> action) {
            int id;
            cin >> id;
            if (id<0 || id>32766) throw runtime_error("net number out of range");
            if (action=="N") {
                if (ready) throw runtime_error("jobs must precede geometry");
                double w,c,vc,tc; int count;
                Net net{};
                net.id=id;
                cin>>w>>c>>net.layers>>vc>>tc>>count;
                net.viaCost=cost(vc); net.bendCost=cost(tc);
                net.profile=profile(w,c);
                while (count--) addGroup(net);
                nets.push_back(move(net)); continue;
            }
            if (!ready) {
                setup();
                ready=true;
            }
            if (action=="P") {
                bool cut; double inset;
                cin>>cut>>inset;
                auto& pmap=planes[id];
                pmap.resize(N);
                scan(polygon(),inset,[&](int i, double r) {
                    if (r <= (cut ? inset : -inset)) pmap[i]=!cut;
                });
                continue;
            }
            int mask; double gap;
            cin >> mask;
            if (action=="K") {
                bool vias;
                cin >> vias >> gap;
                scan(polygon(),gap+4,[&](int i,double r) {
                    obstacle(i,r,id,mask,gap,vias);
                });
            } else if (action=="B") {
                double halo,x,y,a,b,r;
                cin>>gap>>halo>>x>>y>>a>>b>>r;
                a/=2; b/=2;
                region(x-a,y-b,x+a,y+b,gap+4,[&](int i,double u,double v) {
                    double d=hypot(max(abs(u-x)-a+r,0.),max(abs(v-y)-b+r,0.))-r;
                    obstacle(i,d,id,mask,gap,true,halo);
                });
            } else if (action=="T") {
                double a,b,c,d,w;
                cin>>gap>>a>>b>>c>>d>>w;
                region(min(a,c),min(b,d),max(a,c),max(b,d),gap+w/2+4,
                       [&](int i,double u,double v) {
                    obstacle(i,distance(u,v,a,b,c,d)-w*.5,id,mask,gap,true);
                });
            } else throw runtime_error("unknown geometry");
            if (!cin) throw runtime_error("incomplete job");
        }
        if (!ready) setup();
        cerr<<W<<" x "<<H<<", "<<L<<" routing layers, "<<rules.size()
            <<" rules, "<<nets.size()<<" nets\n";
    }
    int solve(int rounds, int passes) {
        vector<int> todo;
        for (int i=0; i<(int)nets.size(); ++i) todo.push_back(i);
        for (int r=0; r<rounds; ++r) {
            level=24+r*7;
            bool fail=false;
            for (int i : todo) if (!route(nets[i],0)) fail=true;
            if (fail) return 2;
            todo.clear();
            int count=0;
            cerr<<"pass "<<r;
            for (int i=0; i<(int)nets.size(); ++i) {
                int n=conflicts(nets[i],true);
                if (n) {
                    todo.push_back(i);
                    count+=n;
                    if (r>2) cerr<<" "<<nets[i].id<<"="<<n;
                }
            }
            cerr<<" conflicts "<<count<<", style "<<totalStyle()<<"\n";
            if (!count) break;
            if (r%2==0) reverse(todo.begin(),todo.end());
        }
        if (!todo.empty()) {
            output();
            return 1;
        }
        hard=true;
        for (int s=0; s<passes; ++s) {
            int before=totalStyle();
            for (int i=0; i<(int)nets.size(); ++i) {
                int index=(s%2 ? i : int(nets.size())-1-i);
                route(nets[index],s);
            }
            cerr<<"polish "<<s<<" style "<<before<<" -> "<<totalStyle()<<"\n";
        }
        for (auto& net : nets) if (conflicts(net,false))
            throw runtime_error("internal conflict");
        output();
        return 0;
    }
};

int main(int argc,char** argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    try {
        Router path;
        path.read();
        return path.solve(argc>1 ? atoi(argv[1]) : 75,argc>2 ? atoi(argv[2]) : 1);
    } catch (const exception& e) {
        cerr<<e.what()<<"\n";
        return 3;
    }
}
