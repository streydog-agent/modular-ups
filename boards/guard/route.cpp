// Restricted router for the M12 and M13 review layouts. Grid 0.1 mm, tracks 0.16 mm,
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
constexpr int W=300,H=710,N=W*H;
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
    for(int i=max(0,int(x-sx-10));i<=min(W-1,int(x+sx+10));i++)
    for(int j=max(0,int(y-sy-10));j<=min(H-1,int(y+sy+10));j++){
        int a=i+j*W;
        double d=hypot(max(0.,abs(i-x)-sx),max(0.,abs(j-y)-sy))-r;
        if(d<2.55){
            if(layers&1)mark(block[a],net);
            if(layers&2)mark(block[a+N],net);
        }
        if(d<4.75)mark(via_block[a],hole?-1:net);
    }
}
void emit(int a,int b,string net){
    cout<<net<<" "<<a/N<<" "<<xof(a)<<" "<<yof(a)<<" "<<b/N<<" "<<xof(b)<<" "<<yof(b)<<"\n";
}
bool route(string mode,string net,string pin,string to){
    int id=netid(net),start=pins.at(pin);
    vector<int> &tree=trees[id];
    // P jobs end at plane vias. T grows a minimum-distance trace tree.
    // D joins an IC directly to its decoupler.
    bool power=mode=="P";
    if(mode=="T" && tree.empty()){tree.push_back(start);return true;}
    if(mode=="T")for(int a:tree)target[a]=true;
    if(mode=="D")target[pins.at(to)]=true;
    using Entry=pair<int,int>;
    priority_queue<Entry,vector<Entry>,greater<Entry>> q;
    fill(distances,distances+2*N,1000000000);
    distances[start]=0;parents[start]=start;q.emplace(0,start);
    int end=-1;
    while(!q.empty()){
        auto [d,a]=q.top();q.pop();
        if(distances[a]!=d)continue;
        bool via_ok=!denied(via_block[a%N],id);
        if(power ? via_ok && (!plane[a%N] || plane[a%N]==id || net=="PGND") : target[a]){
            end=a;break;
        }
        auto step=[&](int b,int cost){
            if(denied(block[b],id))return;
            // Keep U538 rail feedback under the package and leave outer exits open.
            if(net=="BR_RAIL_BAD" && xof(b)<170)return;
            if(d+cost<distances[b]){
                distances[b]=d+cost;parents[b]=a;q.emplace(d+cost,b);
            }
        };
        for(int k:{1,-1,W,-W,W+1,W-1,-W+1,-W-1}){
            int turn=(a!=start && k!=a-parents[a])?37:0;
            int len=abs(k)==1 || abs(k)==W ?10:14;
            step(a+k,len+turn+(a>=N));
        }
        if(!power && via_ok)step((a+N)%(2*N),425);
    }
    if(mode=="T")for(int a:tree)target[a]=false;
    if(mode=="D")target[pins.at(to)]=false;
    if(end<0){cerr<<"unrouted "<<net<<" "<<pin<<" "<<to<<"\n";return false;}
    if(power){
        emit(end,end+N,net);
        obstacle(xof(end),yof(end),0,0,3,3,id,true);
    }
    int head=end;
    for(int a=end;;a=parents[a]){
        if(mode=="T")tree.push_back(a);
        obstacle(xof(a),yof(a),0,0,.8,1<<(a/N),id,false);
        if(a==start)break;
        int b=parents[a],c=parents[b];
        if(a/N!=b/N)obstacle(xof(a),yof(a),0,0,3,3,id,true);
        if(b==start || a-b!=b-c){emit(head,b,net);head=b;}
    }
    return true;
}
int main(int argc,char** argv){
    bool interlock=argc==2 && string(argv[1])=="Interlock";
    int right=interlock?180:290, bottom=interlock?400:700;
    for(int a=0;a<N;a++){
        int x=xof(a),y=yof(a);
        if(x<7||x>right-7||y<7||y>bottom-7)block[a]=block[a+N]=-1;
        if(x<10||x>right-10||y<10||y>bottom-10)via_block[a]=-1;
        plane[a]=interlock?netid("V3V3"):(y<210||x>271)?netid("V5"):(y>225 && x<256)?netid("V3V3"):-1;
    }
    string cmd,net,pin,to;
    int errors=0;
    while(cin>>cmd>>net>>pin){
        if(cmd=="pad"){
            double x,y,w,h;int mask;
            cin>>x>>y>>w>>h>>mask;
            pins[pin]=int(round(x*10))+W*int(round(y*10));
            obstacle(x*10,y*10,w*5,h*5,0,mask,netid(net),true);
        }else{
            cin>>to;
            errors+=!route(cmd,net,pin,to);
        }
    }
    return errors?1:0;
}
