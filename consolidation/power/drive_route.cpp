// Escape router for U501 and its auxiliary circuits. Grid 0.05 mm, 0.2 mm traces.
// vias 0.60/0.30 mm. Through vias only. Planes are on In1 and In2.
// Input: geometries / route jobs from build.py, output: segments or vias.
// Footprint pads are conservatively treated as rectangles. KiCad is the
// independent authority on final clearance, connectivity and schematic parity.
#include <algorithm>
#include <cassert>
#include <cmath>
#include <iostream>
#include <vector>
#include <string>
#include <queue>
#include <map>
using namespace std;
constexpr int W=1360,H=480,N=W*H;
int xof(int a){return a%W;}
int yof(int a){return a%N/W;}
int block[2*N],via_block[N],plane[N],distances[2*N],parents[2*N];
bool target[2*N];
map<string,int> index_of;
map<string,int> pins;
map<int,vector<int>> trees;
int netid(string name) {
    if(!index_of.count(name))index_of[name]=int(index_of.size())+1;
    return index_of[name];
}
void mark(int &cell,int net) {if(cell!=net)cell=cell?-1:net;}
bool denied(int cell,int net){return cell && cell!=net;}
// A pad, trace sample, or via landing. Dimensions in grid pitches.
// Track samples are <=0.1415 mm apart, include margin at diagonals.
void obstacle(double x,double y,double sx,double sy,double r,int layers,int net,bool hole){
    for(int i=max(0,int(x-sx-r-12));i<=min(W-1,int(x+sx+r+12));i++)
    for(int j=max(0,int(y-sy-r-12));j<=min(H-1,int(y+sy+r+12));j++){
        int a=i+j*W;
        double d=hypot(max(0.,abs(i-x)-sx),max(0.,abs(j-y)-sy))-r;
        if(d<6.04){
            if(layers&1)mark(block[a],net);
            if(layers&2)mark(block[a+N],net);
        }
        if(d<10.04)mark(via_block[a],hole?-1:net);
    }
}
// Negotiate conflicts between signal paths with a cost for congested grid
// cells. Never remove the fixed copper and keepouts. Reject any final clash.
struct Net{
    string name;int id;bool supply;
    vector<int> pads,occupied,centers;
    vector<pair<int,int>> sections;
};
constexpr int V=2*N;
int use[3*N],hist[3*N],seen[3*N],tick=0;
bool forbid[N];
vector<int> offsets[3]; // .4 mm, .6 mm and .8 mm separation
void register_net(Net &net) {
    ++tick;
    auto book=[&](int b){if(seen[b]!=tick){seen[b]=tick;net.occupied.push_back(b);use[b]++;}};
    for(int a:net.centers){
        if(a<V){
            for(int k:offsets[0])book(a+k);
            for(int k:offsets[1])book(V+(a%N)+k);
        }else{
            for(int k:offsets[1]){book(a-V+k);book(a-N+k);}
            for(int k:offsets[2])book(a+k);
        }
    }
}
bool route(Net &net,int factor){
    auto id=net.id;
    for(int a:net.occupied)use[a]--;
    net.occupied.clear();net.centers.clear();net.sections.clear();
    vector<int> tree,drills;
    int left=W,right=0,up=H,down=0;
    auto add=[&](int a){
        if(target[a])return;
        tree.push_back(a);target[a]=true;
        left=min(left,xof(a));right=max(right,xof(a));up=min(up,yof(a));down=max(down,yof(a));
    };
    auto cost=[&](int a){return hist[a]+use[a]*factor;};
    bool ok=true;
    for(int start:net.pads){
        if(!net.supply&&tree.empty()){add(start);continue;}
        static vector<int> dirty;
        for(int a:dirty)distances[a]=1000000000;
        dirty.clear();
        using E=pair<int,int>;
        priority_queue<E,vector<E>,greater<E>> q;
        auto push=[&](int a,int prev,int d){
            if(d>=distances[a])return;
            if(distances[a]==1000000000)dirty.push_back(a);
            distances[a]=d;parents[a]=prev;
            int dx=max(0,max(left-xof(a),xof(a)-right));
            int dy=max(0,max(up-yof(a),yof(a)-down));
            int h=net.supply?0:10*max(dx,dy)+4*min(dx,dy);
            q.emplace(d+h,a);
        };
        push(start,-1,0);
        int best=1000000000,finish=-1;
        bool drill=false;
        while(!q.empty()){
            auto [estimate,a]=q.top();q.pop();
            if(estimate>=best)break;
            int d=distances[a];
            if(target[a]){finish=a;best=d;drill=false;break;}
            int i=a%N;
            bool via_ok=!denied(via_block[i],id)&&!forbid[i];
            if(net.supply&&via_ok&&(plane[i]==id||net.name=="PGND")){
                int score=d+125+cost(V+i)*12;
                if(score<best){finish=a;drill=true;best=score;}
            }
            for(int k:{1,-1,W,-W,W+1,W-1,-W+1,-W-1}){
                int b=a+k;if(denied(block[b],id))continue;
                int dl=abs(k)==1||abs(k)==W?10:14;
                int turn=a!=start&&a-parents[a]!=k?33:0;
                push(b,a,d+dl+turn+(b>=N)+cost(b));
            }
            if(!net.supply&&via_ok){
                int b=(a+N)%(2*N);
                if(!denied(block[b],id))push(b,a,d+535+cost(V+i)*12+cost(b));
            }
        }
        if(finish<0){cerr<<"physical blockage "<<net.name<<" at "<<xof(start)*.05<<","<<yof(start)*.05<<"\n";ok=false;continue;}
        auto via=[&](int a){
            int i=a%N;net.centers.push_back(V+i);drills.push_back(i);
            for(int k:offsets[2])forbid[i+k]=true;
            net.sections.emplace_back(i,i+N);
        };
        if(drill)via(finish);
        int head=finish;
        for(int a=finish;;a=parents[a]){
            add(a);net.centers.push_back(a);
            if(a==start)break;
            int b=parents[a];
            if(b/N!=a/N){via(a);head=b;continue;}
            if(b==start||a-b!=b-parents[b]){net.sections.emplace_back(head,b);head=b;}
        }
    }
    for(int a:tree)target[a]=false;
    for(int i:drills)for(int k:offsets[2])forbid[i+k]=false;
    register_net(net);
    return ok;
}
int main(){
    for(int a=0;a<N;a++){
        int x=xof(a), y=yof(a);
        if(x<300||x>1290||y<14||y>466)block[a]=block[a+N]=-1;
        if(x<307||x>1280||y<18||y>455)via_block[a]=-1;
        plane[a]=((x>=466&&x<=1120&&y>27&&y<353)||
                  (x>=466&&x<=752&&y>=353&&y<427))?netid("AGND"):-1;
    }
    string cmd,net,pin,to;
    vector<Net> nets;
    while(cin>>cmd>>net>>pin){
        if(cmd=="pad"){
            double x,y,sx,sy,r;int mask,solid;
            cin>>x>>y>>sx>>sy>>r>>mask>>solid;
            obstacle(x*20,y*20,sx*20,sy*20,r*20,mask,net=="-"?-1:netid(net),solid);
            if(pin!="-")pins[pin]=int(round(x*20))+W*int(round(y*20))+(mask==2?N:0);
        }else{
            cin>>to;
            if(nets.empty()||net!=nets.back().name)nets.push_back({net,netid(net),cmd=="P"});
            nets.back().pads.push_back(pins.at(pin));
        }
    }
    for(int t=0;t<3;t++)for(int i=-16;i<=16;i++)for(int j=-16;j<=16;j++){
        int r=8+t*4;if(i*i+j*j<r*r)offsets[t].push_back(i*W+j);
    }
    fill(distances,distances+V,1000000000);
    for(int round=0;round<88;round++){
        int failures=0;
        for(auto &s:nets){
            bool needs=round<2||round%12==11;
            for(int a:s.centers)if(use[a]>1)needs=true;
            if(needs&&!route(s,22+round*6))failures++;
        }
        int clashes=0;
        cerr<<"pass "<<round;
        for(auto &s:nets){
            int count=0;
            for(int a:s.centers)if(use[a]>1){
                count++;
                for(int k:offsets[0])hist[a+k]+=3;
                hist[a]+=22;
            }
            if(count)cerr<<" "<<s.name<<"="<<count;
            clashes+=count;
        }
        cerr<<" total "<<clashes<<"\n";
        if(failures)return 2;
        if(!clashes||round==87){
            for(auto &s:nets)for(auto [a,b]:s.sections)
               cout<<s.name<<" "<<a/N<<" "<<xof(a)<<" "<<yof(a)<<" "<<b/N<<" "<<xof(b)<<" "<<yof(b)<<"\n";
            return clashes?1:0;
        }
    }
}
