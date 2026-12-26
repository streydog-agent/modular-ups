// Domain-bounded A* fanout and minimum-spanning-tree signal routing.
// All dimensions in mm. No Tees or vias on exposed solder lands by construction.
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <map>
#include <queue>
#include <string>
#include <tuple>
#include <vector>
using namespace std;
constexpr int S=10,W=601,H=1121,N=W*H,L=4;
int escapes[N],track[N*L],drill[N],domain[N],distances[N*L],back[N*L],seen[N*L],epoch;
struct Point{double x,y;};
struct Pad {string ref; int index;};
map<string,int> ids;
vector<string> keys(1);
map<int,vector<Pad>> pads;
map<int,int> plane;
int id(const string& n){
    if(!ids.count(n)){ids[n]=keys.size();keys.push_back(n);}
    return ids[n];
}
int xx(int i){return i%W;}
int yy(int i){return (i%N)/W;}
int layer(int i){return i/N;}
double sq(double a){return a*a;}
void tag(int& cell,int k){if(cell!=k)cell=cell?-1:k;}
// Every potential obstruction expands to both trace and via envelopes.
void block(double x,double y,double w,double h,int l,int k,double radius,bool nohole){
    int a=max(0,int((x-w-radius-.45)*S)),b=min(W-1,int((x+w+radius+.45)*S));
    int c=max(0,int((y-h-radius-.45)*S)),d=min(H-1,int((y+h+radius+.45)*S));
    for(int Y=c;Y<=d;++Y)for(int X=a;X<=b;++X){
        int i=X+W*Y;
        double r=sq(max(0.,fabs(X/double(S)-x)-w))+sq(max(0.,fabs(Y/double(S)-y)-h));
        if(r<sq(radius+.2001)){
            if(l<0){for(int z=0;z<L;++z)tag(track[i+z*N],k);}
            else tag(track[i+l*N],k);
        }
        if(r<sq(radius+.361))tag(drill[i],nohole?-1:k);
    }
}
int heuristic(int i,int goal){
    if(goal<0)return 0;
    int a=abs(xx(i)-xx(goal)),b=abs(yy(i)-yy(goal));
    return 11*max(a,b)+4*min(a,b)+(layer(i)?80:0);
}
void addvia(int i,int k){
    double x=xx(i)/double(S),y=yy(i)/double(S);
    cout<<keys[k]<<" v "<<x<<" "<<y<<"\n";
    block(x,y,0,0,-1,k,.225,true);
}
bool route(int k,int start,int goal){
    ++epoch;
    using Event=tuple<int,int,int>;
    priority_queue<Event,vector<Event>,greater<Event>> q;
    int d=domain[start%N];
    if(!d||(goal>0&&d!=domain[goal%N])||(plane.count(k)&&plane[k]!=d))throw runtime_error("island crossing "+keys[k]);
    auto push=[&](int i,int g,int parent){
        if(seen[i]==epoch&&distances[i]<=g)return;
        distances[i]=g;back[i]=parent;seen[i]=epoch;
        q.emplace(g+heuristic(i,goal),g,i);
    };
    push(start,0,-1);
    auto allowed=[&](int i){return !track[i]||track[i]==k;};
    while(!q.empty()){
        auto [f,g,i]=q.top();q.pop();
        if(g!=distances[i])continue;
        bool via=!drill[i%N]||drill[i%N]==k||escapes[i%N]==k;
        if(i==goal||(goal<0&&via)){
            if(goal<0)addvia(i,k);
            for(int a=i;back[a]>=0;){
                int b=back[a],delta=b-a;
                if(layer(a)!=layer(b)){if(!escapes[a%N])addvia(a,k);}
                else{
                    while(back[b]>=0&&back[b]-b==delta)b=back[b];
                    cout<<keys[k]<<" "<<layer(a)<<" "<<xx(a)/double(S)<<" "<<yy(a)/double(S)<<" "<<xx(b)/double(S)<<" "<<yy(b)/double(S)<<" 0.125\n";
                    for(int r=a;r!=b+delta;r+=delta)block(xx(r)/double(S),yy(r)/double(S),0,0,layer(r),k,.0625,false);
                }
                a=b;
            }
            return true;
        }
        for(int h:{1,-1,W,-W,W+1,W-1,-W-1,-W+1}){
            int z=i+h;
            if(domain[z%N]!=d||!allowed(z))continue;
            int bend=back[i]>=0&&i-back[i]!=h?16:0;
            push(z,g+(abs(h)==1||abs(h)==W?10:14)+bend,i);
        }
        if(via&&goal>=0)for(int j=0;j<L;++j){
            int z=i%N+j*N;
            if(z!=i&&allowed(z))push(z,g+(escapes[i%N]==k?1:105),i);
        }
    }
    return false;
}
struct Edge{int k;Pad a,b;double length;};
int main(int argc,char** argv){
    string type,key,ref;int dom=0,count=0;
    while(cin>>type>>key>>ref){
        double x,y,w,h;cin>>x>>y>>w>>h;
        if(type=="plane"){
            ++dom;plane[id(key)]=plane[id(ref)]=dom;
            for(int Y=ceil((y+.2)*S);Y<=(h-.2)*S;Y++)
                for(int X=ceil((x+.2)*S);X<=(w-.2)*S;X++)domain[X+Y*W]=dom;
        }else{
            int k=id(key);int i=lround(x*S)+W*lround(y*S);
            pads[k].push_back({ref,i});
            block(x,y,w/2,h/2,0,k,0,true);
        }
    }
    for(int x:{3,57})for(int y:{3,109})block(x,y,0,0,-1,-1,2.6,true);
    // Stagger through-vias on the inner toe of the LQFP. Even the dense
    // middle pins retain an escape to each signal layer before long routes.
    for(auto& [k,v]:pads)if(!plane.count(k)&&v.size()>1)for(auto& p:v)if(p.ref.find("U2202.")==0){
        int a=p.index,x=xx(a)-300,y=yy(a)-440;
        bool vertical=abs(y)>abs(x);
        int n=stoi(p.ref.substr(6))-1;
        int r=(n%2==0)?44:37;
        int b=vertical?xx(a)+(440+(y>0?r:-r))*W:300+(x>0?r:-r)+yy(a)*W;
        if(drill[b])throw runtime_error("escape "+p.ref);
        if(!route(k,a,b))throw runtime_error("fanout "+p.ref);
        addvia(b,k);escapes[b]=k;
        p.index=b+N;
    }
    vector<Edge> edges;
    for(auto& [k,v]:pads){
        if(plane.count(k)){
            for(auto& p:v)edges.push_back({k,p,{"via",-1},0});
            continue;
        }
        for(size_t i=1;i<v.size();i++){
            double best=1e12;int from=0,to=0;
            for(size_t a=0;a<i;a++)for(size_t b=i;b<v.size();b++){
                int A=v[a].index,B=v[b].index;
                double d=hypot(xx(A)-xx(B),yy(A)-yy(B));
                if(d<best){from=a;to=b;best=d;}
            }
            for(int j=1;j<argc;j++)if(argv[j]==keys[k]) best*=.01;
            edges.push_back({k,v[from],v[to],best});
            swap(v[i],v[to]);
        }
    }
    stable_sort(edges.begin(),edges.end(),[](auto a,auto b){return a.length<b.length;});
    for(auto& e:edges){
        if(!route(e.k,e.a.index,e.b.index)){
            cerr<<"Unrouted "<<keys[e.k]<<" "<<e.a.ref<<" "<<e.b.ref<<"\n";count++;
        }
    }
    cerr<<edges.size()<<" paths, "<<count<<" failures.\n";
    return count?1:0;
}
