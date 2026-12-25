"""One clock wanders through an unknown phase while all other stations stay locked."""
from phases import *


def single_loss(p,N=2048):
    f,L,bus = 90e3,54.4e-6,48.
    count = 2 if p.case=="C" else 1
    h,q,dc,tee,*_ = setup(p,f,L,bus,count,N//2-1)
    for mode,delay in schedules(p,q,f):
        if mode not in ("slots","stride","respaced"):
            continue
        rot = np.exp(-2j*np.pi*np.arange(1,N//2)[:,None]*delay)
        def sweep(name):
            w = wave(h[name]*rot[:,None,:],N)
            locked = w.sum(axis=2,keepdims=True)-w
            low = w.min(axis=0)+locked.min(axis=0)
            high = w.max(axis=0)+locked.max(axis=0)
            random = np.sqrt(np.mean(w*w+locked*locked,axis=0))
            return low,high,random
        il,ih,_ = sweep("branch")
        vl,vh,_ = sweep("bus")
        _,th,_ = sweep("tee")
        _,_,r = sweep("head")
        for j,station in enumerate(p.ids):
            lo,hi = dc+il[:,j],dc+ih[:,j]
            yield dict(**p.info, layout="bypass" if count==1 else "buffer",
                       mode=mode,unlocked=station,OR_positive=min(lo)>0,
                       branch_min_A=min(lo),branch_max_A=max(hi),max_pos=p.ids[hi.argmax()],
                       branch_W_bound=max(hi*(tee+th[:,j])),
                       head_AC_Arms=r[0,j],bus_mVpp_bound=1e3*(vh-vl)[0,j])


def main():
    rows = [r for case in ROSTERS for p in points(case) for r in single_loss(p)]
    save("Unlock",rows)
    assert len(rows)==44+6*(3*2+5*4+14*13)
    assert all(r["OR_positive"] for r in rows)
    print(len(rows),"single-clock phase losses")


if __name__=="__main__":
    main()
