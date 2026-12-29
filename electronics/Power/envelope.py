"""Installed signal and power challenges for C1. All limits are conditional.
Inputs come from the exported BOM and native net names. See Limits.md for source
conditions, historical boundaries and omissions. Nothing here grants operation.
"""
from timing import charge
from math import exp, isclose, log
import re


def magnitude(text):
    raw = text.split()[0]
    a, mark, b = re.fullmatch(r"([0-9]+)([pnuRkM])([0-9]*)", raw).groups()
    return float(a + "." + b)*dict(p=1e-12, n=1e-9, u=1e-6, R=1., k=1e3, M=1e6)[mark]


def residual(bom):
    """Worst opposing divider corners and illustrative precharge trajectories."""
    def value(ref):
        return magnitude(bom[ref]["Value"])
    high=sum(value(f"C{i}") for i in [502,504,505,506,507,508,509,524,554,555])
    low=sum(value(f"C{i}") for i in [551,552,553])
    assert isclose(high,945.21e-6) and isclose(low,114.2e-6)
    for i in range(4):
        n=312+i*3
        assert all("0.1%" in bom[f"R{r}"]["Value"] for r in range(n,n+3))
        assert [value(f"R{r}") for r in range(n,n+3)]==[158000,158000,10000]
    upper,lower=316000,10000
    gain=(upper+lower)/lower
    corners=[gain*lower*(1+s*.001)/(upper*(1-s*.001)+lower*(1+s*.001)) for s in (-1,1)]
    for v in [26.8,48.]:
        err=v*(corners[1]-corners[0])
        yield f"{v:g} V false gap", -err,err,"V","Opposite 0.1% divider corners alone. No offsets, ADC or pickup delay."
        yield f"{v:g} V bleeder",v/(upper+lower)*1e6,v/(upper+lower)*1e6,"uA","Each divider at nominal input. Additional leakage unknown."
    yield "ADC step",3.3*gain/4096,3.3*gain/4096,"V","One input-referred code at 12 bits, no gain or reference error"
    r=value("R503")+value("R504")
    assert r==164
    for v,delta in [(48,24),(48,48)]:
        label=f"Join {delta} V difference"
        yield label+" current",delta/r,delta/r,"A","Initial, inward to local capacitors"
        yield label+" pulse",.5*high*delta**2,.5*high*delta**2,"J","Nominal capacitors, zero load, two series resistors"
        yield label+" stuck",delta**2/r,delta**2/r,"W","Only if a sink sustains this difference indefinitely"
    for load in [0.,48/(upper+lower),.001,.005]:
        target=.25
        t=charge(24.,48.,r,high,target,load)
        if load==.005:
            assert t is None
        yield f"Join {load*1e3:.3f} mA floor", r*load,r*load,"V","Constant-current sensitivity. Reject if final difference cannot converge"
        if t is not None:
            yield f"Join {load*1e3:.3f} mA time",t,t,"s","24 to 48 V, illustrative 250 mV difference only"
    for trial in (0., .020, .080):
        prefix=f"Input plus {trial*1e3:g} mF"
        yield prefix+" energy",.5*(high+low+trial)*26.8**2,.5*(high+low+trial)*26.8**2,"J","Lossless body path except R414. Illustrative inverter only"
        yield prefix+" RC",value("R414")*(high+low+trial),value("R414")*(high+low+trial),"s","26.8 V with PWM off and ideal diodes"
    load=26.8**2/value("R414")
    yield "Input short",load,load,"W","R414 at 26.8 V sustained drop only"
    energy=.5*high*(54**2-48**2)
    yield "Storage rise",energy,energy,"J","48 to 54 V on nominal local capacitors only"
    yield "Storage time",energy/180*1e3,energy/180*1e3,"ms","180 W net surplus. No DC protection claim"


def power(bom, nets):
    """Count actual direct bypass. Illustrative concurrent loads, not peak guarantees."""
    def at(name, rail):
        return [r for r,pins in nets.items() if r in bom and
                rail in pins.values() and bom[r]["MPN"].startswith(name)]

    def chips(name, rail, count, stimulus):
        landed = at(name, rail)
        assert len(landed) == count, (name,rail,landed)
        return stimulus*count

    def par(rail, volts, gnd="PGND"):
        bypass = [r for r,pins in nets.items() if r in bom and r.startswith("C")
                  and set(pins.values())=={rail,gnd}]
        uf = sum(magnitude(bom[r]["Value"]) for r in bypass)*1e6
        if rail == "SYS5":
            assert isclose(uf,1.5), "Update the direct SYS5 decay case in guard.py"
        if rail in ("V10_AUX","BG_IN"):
            assert isclose(uf, {"V10_AUX":7.1,"BG_IN":22}[rail]), "Update guard.py for new gate bypass"
        yield rail+" direct capacitors",uf,uf,"uF","Nameplate only. Excludes boot, switched nodes and remote loads"
        yield rail+" direct charge",uf*volts/10,uf*volts,"mA","Linear ramp in 10 ms vs 1 ms, excludes DC"
    for rail,volts in [("SYS5",5.),("V3V3",3.3),("V10_AUX",1.24*(1+18/2.55)),("BG_IN",12.),("V12_LOCAL",12.),("BRICK_IN",48.)]:
        yield from par(rail,volts)
    sys=(chips("INA241","SYS5",2,3.2)+chips("TLV9024","SYS5",1,.14)+chips("REF50","SYS5",1,1.2)
         + .05+5.25*(1+1/3.3+1/11)+2.5*(1/12.05+1/22.7))
    yield "J7801 SYS5 tally",sys,sys,"mA","Trial leg amps, reference, pulls, dividers and veto. Not a guarantee."
    v3=chips("TLV9061","V3V3",4,.8)+3.6/(10*.99)
    on=v3+chips("TPSI3052","V3V3",2,26.)
    yield "J7809 V3V3 tally",v3,on,"mA","Four buffers and BIAS_OK low at 3.6 V. High adds 2 x 26 mA driver fault overlap"
    yield "V10_AUX local stimulus",99,99,"mA","Trial including gates, R7806 and divider. Add to the 12 V demand once"
    yield "V12_LOCAL LDO ground",0,1,"mA","Trial only. TI lists 15 uA typical at 1 mA load. Verify at full bias"
    yield "V12_LOCAL test driver",0.,chips("UCC27511A","V12_LOCAL",1,5.),"mA","C2 trial allowance including gate pull-down. Excludes switching transient"
    for temp in (-25,23,85):
        total=12.51**2*(1/275+1/120)/.90/(1+.00393*(temp-23))
        yield f"V12_LOCAL coils {temp} C",total,total,"W","Both relays at 12.51 V, -10% resistance and linear copper adjustment. Excludes C2"


def pulse(bom):
    """R415 perturbation. Examples, no operating grant."""
    def value(ref):
        return magnitude(bom[ref]["Value"])
    resistance=value("R415")
    assert resistance == 5.6 and "1%" in bom["R415"]["Value"]
    rmin,rmax=resistance*.99,resistance*1.01
    duration=38*2**18/100e6
    yield "Pulse command",duration,duration,"s","C2 U1802 D1, 38 coarse ticks at nominal 100 MHz before phase and delays"
    for v in (12.,24.,26.8):
        desc=f"{v:g} V"
        lo,hi=v/rmax,v/rmin
        yield desc+" current",lo,hi,"A","At L_IN, R415 tolerance only. Excludes sag, source and switch impedance and auxiliary"
        step=3.3*32.6/4096
        yield desc+" PC1 code",1e3*step/hi,1e3*step/lo,"mΩ","One ideal 12-bit code divided by the step. Excludes baseline and dynamic errors"
        yield desc+" continuous",v*lo,v*hi,"W","Stuck Q415 or D415. Fuse clearing and thermal interruption unverified"
        yield desc+" nominal energy",v*v*duration/resistance,v*v*duration/resistance,"J","R415 nameplate, nominal pulse only"
        yield desc+" pulse energy",v*lo*37*2**18/100e6,v*hi*.110,"J","37 full coarse ticks to illustrative 110 ms, excludes fault extension"
        yield desc+" Q415 on",lo**2*.0035,hi**2*.007,"W","3.5 and 7 mΩ sensitivity only, check hot, gate drive and transition SOA"
        yield desc+" stuck precharge",v*rmin/(value("R414")+rmin),v*rmax/(value("R414")+rmax),"V","Stuck load during input precharge, no other load. K402 must stay open"
    # Theoretical signal at IN+ from C2, when the physical inhibit is removed.
    # This is a sensitivity, not a measured high/low threshold margin.
    pull=1/(1/10000+1/value("R419"))
    ratio=pull/(330+pull)
    yield "TEST_IN divider",ratio,ratio,"V/V","R1962=330 ohms and R1963=10k on Control, R419 here. Ignore bias and harness"
    yield "TEST_IN high",3.*ratio,3.3*ratio,"V","Driver output 3.0 and 3.3 V examples. Check VOH, VIH, leakage and ground bounce"
