"""Regenerate realizable phase witnesses and cross-check the offline results."""
from dataclasses import replace
from itertools import product
from phases import *
from tracking import limits


def read(stem):
    with (OUT/(stem+".csv")).open() as f:
        return list(csv.DictReader(f))


def witness(p,bus,error):
    """Choose each phase to maximize current at one branch, replay that combination."""
    f,L,N = 90e3,54.4e-6,8192
    count = 2 if p.case=="C" else 1
    h,q,dc,tee,*_ = setup(replace(p,mean=p.mean+error),f,L,bus,count,N//2-1)
    b = wave(h["branch"],N)
    target = dc+b.max(axis=0).sum(axis=1)
    j = np.argmax(target)
    delay = (-b[:,j,:].argmax(axis=0)/N)%1
    rot = np.exp(-2j*np.pi*np.arange(1,N//2)[:,None]*delay)
    def playback(name):
        return wave(np.sum(h[name]*rot[:,None,:],axis=-1),N)
    bi = dc+playback("branch")
    bp = bi*(tee+playback("tee"))
    vb = bus+playback("bus")
    assert np.isclose(bi[0,j],max(target)) and np.min(bi)>0
    return dict(**p.info, bus_V=bus,error_A=error,layout="bypass" if count==1 else "buffer",
                target=p.ids[j],minimum_A=np.min(bi),maximum_A=bi[0,j],power_at_peak_W=bp[0,j],
                peak_power_W=bp[:,j].max(),time_above_5A_ns=np.mean(bi[:,j]>5)/f*1e9,
                time_above_240W_ns=np.mean(bp[:,j]>240)/f*1e9,
                min_bus_V=vb.min(),max_bus_V=vb.max(),active=" ".join(map(str,p.ids)),
                QL_start_deg=" ".join(f"{v:.6f}" for v in 360*((delay+q)%1)))


def check_tracking():
    """Enumerate all eight tracking-error vertices on A and compare the box calculation."""
    p = next(points("A"))
    f,L,N,bus = 90e3,54.4e-6,2048,48.
    results = {r["mode"]:r for r in limits(p,bus,1,N)}
    mins,maxs=[],[]
    for delta in product([-.1,.1],repeat=3):
        h,q,dc,*_ = setup(replace(p,mean=p.mean+np.array(delta)),f,L,bus,1,N//2-1)
        k = np.arange(1,N//2)
        rotation = np.exp(-2j*np.pi*k[:,None]*((p.ids-1)/3-q))
        b = wave((h["branch"]*rotation[:,None,:]).sum(axis=2),N)+dc
        mins.append(b.min())
        maxs.append(b.max())
        free = wave(h["branch"],N)
        assert max(dc+free.max(axis=0).sum(axis=1))<=results["free"]["branch_max_A"]+1e-9
        assert min(dc+free.min(axis=0).sum(axis=1))>=results["free"]["branch_min_A"]-1e-9
    assert abs(min(mins)-results["slots"]["branch_min_A"])<1e-9
    assert abs(max(maxs)-results["slots"]["branch_max_A"])<1e-9


def check_grid(rows,refined,keys):
    def key(r):
        return tuple(r[k] for k in keys)
    lookup = {key(r):r for r in rows}
    diff = [abs(float(r["bus_mVpp"])/float(lookup[key(r)]["bus_mVpp"])-1) for r in refined]
    print("Peak relative change in BUS48 p-p at finer sampling", max(diff))
    assert max(diff)<.01
    for r in refined:
        q = lookup[key(r)]
        assert r["OR_positive"]==q["OR_positive"]
        assert abs(float(r["branch_max_A"])-float(q["branch_max_A"]))<.001


def main():
    pts = [p for case in ROSTERS for p in points(case)]
    checks = [witness(p,bus,error) for p in pts if not p.lost or
              (p.case,p.lost,p.state) in [("B",4,"restored"),("B",5,"restored"),("C",1,"restored")]
              for bus in (46.,47.,47.52,48.,48.48) for error in (0.,.1)]
    save("Witness",checks)
    assert any(r["case"]=="C" and r["maximum_A"]>5 and r["error_A"]==0 for r in checks)
    check_tracking()
    sw,bt,tr=read("Switching"),read("Beats"),read("Tracking")
    assert (len(sw),len(bt),len(tr))==(1534,12,555)
    assert sum(r["OR_positive"]=="False" for r in sw)==53
    assert all((r["case"],r["layout"],r["mode"])==("C","bypass","free")
               for r in sw if r["OR_positive"]=="False")
    assert all(r["OR_positive"]=="True" for r in tr+bt)
    check_grid(sw,read("Refined"),("case","lost","state","bus_V","f_kHz","layout","mode"))
    check_grid(bt,read("BeatRefined"),("case","lost","state","scale"))
    for p in pts:
        cases = [r for r in sw if r["case"]==p.case and r["state"]==p.state and int(r["lost"])==p.lost]
        assert len(cases)==(32 if p.lost else 42)
        assert all((r["mode"]!="respaced" or p.lost) for r in cases)
    bounds = {(r["case"],r["lost"],r["state"],r["layout"]):r for r in sw
              if r["mode"]=="free" and r["bus_V"]=="48.0" and r["f_kHz"]=="90.0"}
    partial = read("Unlock")
    assert len(partial)==1292
    for r in partial:
        bound = bounds[tuple(r[k] for k in ("case","lost","state","layout"))]
        assert float(r["branch_max_A"])<=float(bound["branch_max_A"])+.001
        assert float(r["bus_mVpp_bound"])<=float(bound["bus_mVpp"])+.10
    baseline = [r for r in sw if r["case"]=="C" and r["lost"]=="0" and r["layout"]=="buffer"
                and r["bus_V"]=="48.0" and r["f_kHz"]=="90.0" and r["mode"]=="free"][0]
    # Prior L3.1 switching study, same load and layout, independent command implementation.
    for name,val in dict(branch_min_A=.5554595,branch_max_A=4.5102991,
                         bus_mVpp=15.3798921,head_AC_Arms=.3215491).items():
        assert abs(float(baseline[name])-val)<1e-6
    print("Phase witnesses, current box, omission coverage and previous 14-source comparison passed.")


if __name__=="__main__":
    main()
