"""A3 sensitivities in SI unless a variable names the unit. These are not acceptance bands."""
from itertools import product
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from runpy import run_path

HERE=Path(__file__).resolve().parent


def window(top, bottom=10000):
    # Independent divider tolerances and comparator current trial. TI
    # SNVSAV2B §7.5 threshold extremes at the tabulated rail endpoints.
    def at(ref,sign):
        return ref*(1+top*(1+sign*.001)/(bottom*(1-sign*.001))) + sign*25e-9*top*(1+sign*.001)
    return at(.387,-1),at(.400,1),at(.396,-1),at(.404,1)


def power():
    bias = run_path(str(HERE.parent/"bias/check.py"))
    for leader in (False,True):
        extra = .020 if leader else .010
        amps=5.29/108.9+.0734+(.162 if leader else .0045)+extra
        stage=bias["stage"]("run",leader,witness=True)
        assert abs(amps-stage[4])<1e-8 and amps<.4
        assert abs(.36+5.29*amps/.70-stage[5])<1e-8
        print(f"ISO5 {'leader' if leader else 'follower'} {amps*1000:.3f} mA, "
              f"ISO input {stage[5]:.4f} W, 12 V total {stage[-1]:.4f} W")
    w=bias["stage"]("overlap",True,witness=True)[-1]
    v,aux,total,loss=bias["post"](11,w,9,.120,.8)
    assert v>9 and aux>4.185
    print(f"Reject overlap: {v:.4f} V, {aux:.4f} A aux, {total:.4f} A post, {loss:.4f} W path loss")
    assert 2*5.25**2/(3900*.99)<.020
    led=(5.29-1)/(470*.99)
    assert led+.0006<.010 and led+.0006+5.29/(660*.99)<.020
    iso_uv,iso_ov=window(107000),window(125000)
    print("ISO5 trial windows, fall min/max then rise min/max (V)",
          [[round(v,4) for v in limits] for limits in (iso_uv,iso_ov)])
    assert 4.5<iso_uv[0] and iso_ov[-1]<5.5
    assert iso_uv[-1]>4.71 and iso_ov[0]<5.29  # startup rejection at either extreme
    # Direct C4 return. The four stations' two sense dividers each load C1.
    c1=[]
    for n,source,top,bot,drive,wire in product((3,4),(4.71,5.29),(.99,1.01),(.99,1.01),(0,10),(0,10)):
        load=1/(1/(330*bot+wire)+n*(1/52500+1/72500)/.999)
        c1.append(source*load/(330*top+drive+load))
    assert min(c1)>window(42500)[-1] and max(c1)<window(62500)[0]
    print(f"C1 intact {min(c1):.3f}…{max(c1):.3f} V. Unknown common-mode paths excluded")
    assert 4.71-.06*5<4.5 and 5.29+.06*5>5.5
    for amps in (.088,.074,.0734,.162,.162+.0734):
        droop=amps*500e-6/240e-6
        print(f"500 us isolated load {amps*1000:.1f} mA uses {droop*1000:.1f} mV before ESR")


def line(n):
    # Reuse the lossless differential solver, but change its 7.46 mm
    # head-only launch to the actual trial TX and cap return path length.
    src=(HERE.parents[1]/"clock-interface/edge.c").read_text()
    changes={"launch = 7.4577":"launch = 250.",
             "120, launch/180":"z, launch/velocity"}
    for before,after in changes.items():
        assert src.count(before)==1
        src=src.replace(before,after)
    with TemporaryDirectory() as tmp:
        cmd=[shutil.which("cc"),"-O2","-std=c11","-x","c","-","-lm","-o","edge"]
        subprocess.run(cmd,input=src,text=True,cwd=tmp,check=True)
        sweeps=list(product((108,120,132),(4,12,24),(19,74),(120,0,60),(150,180),(4.7,6)))
        # mm: TX line to cap load 250, cap to first RX 100 then 170 per station,
        # last receiver to inverter 100. Each receiver stub 12.
        inp="".join(f"{n} 350 170 100 12 {z} {cap} {rs} {rt} {v} {rise} .005\n"
                    for z,cap,rs,rt,v,rise in sweeps)
        output=subprocess.check_output(["./edge"],input=inp,cwd=tmp,text=True).splitlines()
        results=list(zip(sweeps,output,strict=True))
    for load in (120,0,60):
        group=[list(map(float,r.split())) for params,r in results if params[3]==load]
        worst=max(r[3]-r[2] for r in group)
        crosses=sum(r[-1] for r in group)
        print(f"N={n} end {load} ohm ({len(group)} cases, zero=open) worst receiver span "
              f"{worst:.3f} ns, {crosses:.0f} recrossings")
        if load==120:
            span=worst
    return span


def budget(rows):
    power()
    for n in (3,4):
        span=line(n)
        # Clock and phase screens. Distortion comes from both transceivers.
        drift=2*53e-6/(1-53e-6)
        high=6+6+span+20+20+4000*drift
        period=20+20+10000*drift
        assert high<200 and period<50
        offsets=[(i*(1000 if n%2 else 500)+n//2)//n for i in range(n)]
        legs=sorted(offsets+[(x+500)%1000 for x in offsets])
        gap=10*min(y-x for x,y in zip(legs,legs[1:]+[1000]))
        # Conservative retained CH1 path uncertainty plus each adjacent
        # CH2 angle. No current or inverter phase claim.
        residual=gap-(242+span)-2*10000*5/360
        print(f"N={n} high/period drift screen {high:.2f}/{period:.2f} ns, "
              f"slots {offsets}, min gap {gap} ns, sensitivity {residual:.1f} ns")
        assert len(set(legs))==2*n and residual>0

        # CAN-FD example using the former wiring allowance. No grant.
        total=.250+n*(.160+.120)+.080
        transit=(.250+n*.160+.080+.120)/.15
        load=n*15+40*total+5*(n+1)
        minimum=1/(2/118.8+(n+1)/30000)
        nominal=800-2*(120+130+transit)-12.5-15-1000*10*206e-6
        uncertainty=12.5+200*10*206e-6+15
        setup=137.5-(200-(155-45))-uncertainty
        hold=(400-(210+15))-137.5-uncertainty
        assert load>100 and nominal>0 and min(setup,hold)>0
        print(f"N={n} CAN external {load:.1f} pF (outside fixture), {minimum:.2f} ohm, "
              f"nominal/setup/hold {nominal:.1f}/{setup:.1f}/{hold:.1f} ns")
        ins={r["fixture"]:int(r["instructions"]) for r in rows if int(r["stations"])==n}
        total=sum(ins[k] for k in ("prepare_trial","head_trial","edge_trial"))
        us=total*3/160+2*(32/2.5+2)
        print(f"N={n} MCU {total} instructions. At 3 cycles + 2 exchanges {us:.2f} us")
        assert us>350 and (total*3/160>350)==(n==4)
