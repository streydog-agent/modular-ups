"""Electrical sensitivity of each insulated sensor loop from the KiCad exports."""
from math import inf, isclose


def evaluate(docs,report):
    def value(project,ref):
        raw = docs[project].findtext(f"components/comp[@ref='{ref}']/value").split()[0].upper()
        unit = "K" if "K" in raw else "R"
        return float(raw.replace(unit,".")) * (1000 if unit=="K" else 1)

    def r(n):
        return value("Control","R"+str(n))

    # A disconnected development link cannot be treated as a healthy contact.
    assert docs["Control"].find("components/comp[@ref='R31319']/property[@name='dnp']") is not None
    lo=r(31221)/(r(31220)+r(31221))
    hi=r(31223)/(r(31222)+r(31223))
    assert (lo,hi)==(.4,.75)
    rows=[]
    for i,tag in enumerate("PN"):
        index=31000+100*i
        bead=value("Interconnect",f"RT{101+i}")
        a,b=(value("Interconnect",f"R{10106+10*i+k}") for k in (0,1))
        pull,ret=r(index+14),r(index+15)
        assert (bead,a,b,pull,ret)==(10000,4990,4990,20000,100)
        fixed=a+b+ret
        minimum=pull*lo/(1-lo)-fixed
        maximum=pull*hi/(1-hi)-fixed
        assert isclose(minimum,3253+1/3) and isclose(maximum,49920)

        def case(name,down,expected):
            fraction=1.0 if down==inf else down/(pull+down)
            accepted=lo<fraction<hi
            assert accepted==expected,(tag,name,fraction)
            rows.append([tag,name,round(minimum,3),round(maximum,3),lo,hi,
                         round(fraction,6),"inside" if accepted else "outside","HOLD"])

        case("Nominal 10k",fixed+bead,True)
        case("Open sensor or either lead",inf,False)
        case("Shorted sensor",fixed,False)
        case("Cable pair short ahead of bead protection",ret,False)
        case("Example 2k hot",fixed+2000,False)
        case("Example 60k cold",fixed+60000,False)
        case("Detached bead still at 10k",fixed+bead,True)
        case("One 4.99k bypassed at 10k",fixed+bead-a,True)

    report("Temperature","Clamp Case NTC_low_ohm NTC_high_ohm Low_VdivVcc High_VdivVcc Input_VdivVcc Window State",rows)
