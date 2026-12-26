// R1 adapted from consolidation/control/route.cpp. Four signal layers with correct rail regions. Grid 0.10 mm, 0.2 mm traces.
// vias 0.60/0.30 mm. Through and 3-layer blind spans. Planes are on In1 and In4.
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
constexpr int W=490,H=1070,N=W*H,L=4,V=L*N;
int xof(int a){return a%W;}
int yof(int a){return a%N/W;}
int block[V],via_block[3*N],plane[N],distances[V],parents[V];
bool target[V];
int visited[V]; int searchNo=0;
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
        if(layers==3&&hole&&d<3.01){for(int l=2;l<L;l++)mark(block[a+N*l],net);}
        if(d<3.01){
            if(layers&1)mark(block[a],net);
            if(layers&2)mark(block[a+N],net);
        }
        if(d<5.01){
            mark(via_block[a],hole?-1:net);
            if(layers&1)mark(via_block[a+N],hole?-1:net);
            if(layers&2)mark(via_block[a+2*N],hole?-1:net);
        }
    }
}
// Negotiate conflicts between signal paths with a cost for congested grid
// cells. Never remove the fixed copper and keepouts. Reject any final clash.
struct Net{
    string name;int id;bool supply;bool bypass=false;
    vector<int> pads,occupied,centers;
    vector<pair<int,int>> sections;
};

int use[V+3*N],hist[V+3*N],seen[V+3*N],tick=0;
bool forbid[N];
vector<int> offsets[3]; // .4 mm, .6 mm and .8 mm separation
void register_net(Net &net) {
    ++tick;
    auto book=[&](int b){if(seen[b]!=tick){seen[b]=tick;net.occupied.push_back(b);use[b]++;}};
    for(int a:net.centers){
        if(a<V){
            for(int k:offsets[0])book(a+k);
            for(int k:offsets[1]){
                book(V+(a%N)+k);
                book(V+(a%N)+k+(1+(a/N)%2)*N);
            }
        }else{
            int c=(a-V)/N;
            for(int k:offsets[1])for(int i=0;i<L;i++)if(c==0||i%2+1==c)book(a%N+i*N+k);
            for(int k:offsets[2])for(int i=0;i<3;i++)book(V+a%N+i*N+k);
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
    int index=0;
    for(int start:net.pads){
        // Direct IC to bypass route and plane feed share a single reservation.
        bool supply=net.supply && (!net.bypass || index++>=2);
        if(net.bypass && supply){
            for(int a:tree)target[a]=false;
            tree.clear();left=W;right=0;up=H;down=0;
        }
        if(denied(block[start],id)){
            cerr<<"blocked pad "<<net.name<<" "<<xof(start)*.1<<","<<yof(start)*.1<<"\n";
            return false;
        }
        if(!supply&&tree.empty()){add(start);continue;}
        static vector<int> dirty;
        for(int a:dirty)distances[a]=1000000000;
        dirty.clear();
        using E=pair<int,int>;
        priority_queue<E,vector<E>,greater<E>> q;
        ++searchNo;
        auto push=[&](int a,int prev,int d){
            if(visited[a]==searchNo||d>=distances[a])return;
            if(distances[a]==1000000000)dirty.push_back(a);
            distances[a]=d;parents[a]=prev;
            int dx=max(0,max(left-xof(a),xof(a)-right));
            int dy=max(0,max(up-yof(a),yof(a)-down));
            int h=supply?0:20*max(dx,dy)+9*min(dx,dy);
            q.emplace(d+h,a);
        };
        push(start,-1,0);
        int best=1000000000,finish=-1;
        bool drill=false; int span=0;
        while(!q.empty()){
            auto [estimate,a]=q.top();q.pop();
            if(estimate>=best)break; if(visited[a]==searchNo)continue;visited[a]=searchNo;
            int d=distances[a];
            if(target[a]){finish=a;best=d;drill=false;break;}
            int i=a%N;
            bool via_ok=!denied(via_block[i],id)&&!forbid[i];
            if(supply&&(plane[i]==id||net.name=="PGND")){
                int c=(a/N==int(net.name!="PGND"))?a/N+1:0;
                if(!denied(via_block[i+c*N],id)&&!forbid[i]){
                    int score=d+110+cost(V+i+c*N)*12;
                    if(score<best){finish=a;drill=true;best=score;span=c;}
                }
            }
            for(int k:{1,-1,W,-W,W+1,W-1,-W+1,-W-1}){
                int b=a+k;if(denied(block[b],id))continue;
                int dl=abs(k)==1||abs(k)==W?10:14;
                int turn=a!=start&&a-parents[a]!=k?14:0;
                push(b,a,d+dl+turn+(b>=N)+cost(b));
            }
            if(!supply&&!forbid[i]&&(a==start||parents[a]/N==a/N)){
                for(int j=0;j<L;j++){
                    int b=i+j*N;
                    int c=((a/N)%2==j%2)?1+j%2:0;
                    if(a!=b&&!denied(via_block[i+c*N],id)&&!denied(block[b],id))push(b,a,d+(c?230:340)+cost(V+i+c*N)*7+cost(b));
                }
            }
        }
        if(finish<0){cerr<<"physical blockage "<<net.name<<" at "<<xof(start)*.10<<","<<yof(start)*.10<<"\n";ok=false;continue;}
        auto via=[&](int a,int c){
            int i=a%N;net.centers.push_back(V+i+c*N);drills.push_back(i);
            for(int k:offsets[2])forbid[i+k]=true;
            net.sections.emplace_back(c==2?i+N:i,i+(1+c)*N);
        };
        if(drill)via(finish,span);
        int head=finish;
        for(int a=finish;;a=parents[a]){
            add(a);net.centers.push_back(a);
            if(a==start)break;
            int b=parents[a];
            if(b/N!=a/N){via(a,(a/N)%2==(b/N)%2?1+(a/N)%2:0);head=b;continue;}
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
        if(x<8||x>476||(y<240&&(x>173||y<138))||y>1048||(x<162&&y>923))for(int l=0;l<L;l++)block[a+l*N]=-1;
        if(x<10||x>474||(y<246&&(x>169||y<145))||y>1046||(x<165&&y>920))via_block[a]=via_block[a+N]=via_block[a+2*N]=-1;
        plane[a]=(y>=256&&y<450&&x<285)||(x>271&&x<285&&y>=450&&y<934)?netid("V5"):
                 (x<255&&y>466)||(x<167&&y<228)||(x>302&&x<475)||(y>952&&x<474)?netid("V3V3"):-1;
    }
    string cmd,net,pin,to;
    vector<Net> nets;
    while(cin>>cmd>>net>>pin){
        if(cmd=="pad"){
            double x,y,sx,sy,r;int mask,solid;
            cin>>x>>y>>sx>>sy>>r>>mask>>solid;
            obstacle(x*10,y*10,sx*10,sy*10,r*10,mask,net=="-"?-1:netid(net),solid);
            if(pin!="-")pins[pin]=int(round(x*10))+W*int(round(y*10))+(mask==2?N:0);
        }else{
            cin>>to;
            if(cmd=="D"){
                nets.push_back({net,netid(net),true,true});
                nets.back().pads={pins.at(pin),pins.at(to),pins.at(to)}; continue;
            }
            if(nets.empty()||net!=nets.back().name||nets.back().bypass)nets.push_back({net,netid(net),cmd=="P"});
            nets.back().pads.push_back(pins.at(pin));
        }
    }
    for(int t=0;t<3;t++)for(int i=-16;i<=16;i++)for(int j=-16;j<=16;j++){
        int r=4+t*2;if(i*i+j*j<r*r)offsets[t].push_back(i*W+j);
    }
    fill(distances,distances+V,1000000000);
    for(int round=0;round<250;round++){
        int failures=0;
        for(auto &s:nets){
            bool needs=round==0||false;
            for(int a:s.centers)if(use[a]>1)needs=true;
            if(needs&&!route(s,30+round*7))failures++;
        }
        int clashes=0;
        cerr<<"pass "<<round;
        for(auto &s:nets){
            int count=0;
            for(int a:s.centers)if(use[a]>1){
                count++;
                for(int k:offsets[0])hist[a+k]+=5;
                hist[a]+=22;
            }
            if(count)cerr<<" "<<s.name<<"="<<count;
            clashes+=count;
        }
        cerr<<" total "<<clashes<<"\n";
        if(failures)return 2;
        if(!clashes||round==249){
            for(auto &s:nets)for(auto [a,b]:s.sections)
               cout<<s.name<<" "<<a/N<<" "<<xof(a)<<" "<<yof(a)<<" "<<b/N<<" "<<xof(b)<<" "<<yof(b)<<"\n";
            return clashes?1:0;
        }
    }
}
