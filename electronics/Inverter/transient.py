"""Replay B6 with C4 electrical loads. Analog feasibility trial, no request authority."""
from dataclasses import replace
from tempfile import TemporaryDirectory
from pathlib import Path
from kit import load
from screens import D,table


def adapt(model,temp,demand):
    # Keep all temporary translated inputs next to the trial library. The baseline is immutable.
    parent=D/"stability"
    model.HERE=temp
    def change(name,terms):
        source=(parent/name).read_text()
        for a,b in terms.items():
            assert a in source,(name,a)
            source=source.replace(a,b)
        source=source.replace('"../../outer-loop/',f'"{D.parent}/outer-loop/')
        (temp/name).write_text(source)
    change("launch.c",{})
    change("local.cpp",{})
    change("plant.hpp",{"extra=.065":"extra=.07318908",
          "23.71679516463335:19.50397373606192":"25.315600:22.915300",
          "p.fold*(14.2+.60*m.current)":"p.fold*(14.2+.60*m.current)+.15"})
    # Epoch numbers in the B6 fixture are relative to transfer 1500, external transfer 2000.
    # Actual spin after V5, 180 ms at the 3x nameplate trial. Earlier low-bias start retained in B6.
    # Allow 116 ms before FEED. Hold overlap through 40 ms before dropping temporary branch.
    # Drain A during the loaded proof adds 1/910 S. The old epochs are hypotheses only.
    change("replay.cpp",{
        "elapsed<110000.?6.232256:elapsed<180000.?16.627891:12.04632":
            f'elapsed<180000.?{demand["spin"]:.9f}:{demand["ready"]:.9f}',
        "12.04632":f'{demand["ready"]:.9f}',
        "epoch>3084":"epoch>3033",
        "epoch>5266":"epoch>5270",
        "15.68847":f'{demand["poles"]:.9f}',
        "23.898507":f'{demand["feed"]:.9f}',
        "25.727381":f'{demand["pre"]:.9f}',
        "27.557555":f'{demand["overlap"]:.9f}',
        "26.82533":f'{demand["remote"]:.9f}',
        "if (epoch>5457)":"""if (epoch>5270&&epoch<=5559) demand+=y.v*y.v/910.;
            if (epoch>5600)""",
        "double current=(y.v-pre)/42.;":"double current=(y.v-pre)/(p.bad==10.?42.:40.);",
        # The usage proof below always assumes K2402 needs a further 20 ms after command.
        "current-.0015":"current-(p.bad==11.?.0025:.0015)"})
    return model.Engine(temp)


def run(demand):
    model=load("c4_model","stability/model.py")
    with TemporaryDirectory() as scratch:
        trial=adapt(model,Path(scratch),demand)
        base=replace(model.BUILT,vstart=26.73-.75,pilot=1,event=1999*1500,bias=demand["AC"],
                     duration=11900*1500)
        records=[]
        checks=[]
        for name,c in [("C4 nominal",base),
                       ("42 ohm",replace(base,bad=10,duration=5743*1500)),
                       ("2.5 mA off",replace(base,bad=11,duration=5743*1500)),
                       ("86.4 mF",replace(base,cap=model.UPPER.cap,rb=model.UPPER.rb,duration=2013*1500))]:
            d=trial.run(c,150)
            assert len(d["us"])==c.duration//1500,(name,len(d["us"]),d["v"][-1],d["pin"][-1],d["latch"][-1])
            assert not d["q"][:2000,::2].any()
            assert (d["q"][1986:2000]==d["q"][1999]).all()
            assert (d["integral"][1986:2000]==d["integral"][1999]).all()
            for ep in (1,100,500,1000,1500,1987,*range(1992,2002),2226,2951,
                       3534,3612,3645,5642,5742,5743,5771,6060,6101,11498,11499,11520,11900):
                if ep>len(d["us"]):
                    continue
                k=ep-1
                records.append([name,ep,*map(float,d["q"][k]),float(d["vl"][k]),float(d["vb"][k]),
                     float(d["isum"][k]),float(d["io"][k]),int(d["pair"][k]),float(d["v"][k]),
                     float(d["pre"][k]) if 3645<=ep<=5742 else "",float(d["pin"][k]) if ep>=5743 else ""])
            if len(d["us"])>5741:
                # Epoch 5743 is the assumed bypass. Proof must finish 40 ms before that.
                gap=1000*(d["v"]-d["pre"])
                finish=5742-27
                for error_mv,dwell in [(0.,180),(0.,300),(10.,420)]:
                    span=int(dwell/1.5)+1
                    a,z=min(gap[finish-span:finish]),max(gap[finish-span:finish])
                    count=0
                    for g in gap[3644:finish][::-1]:
                        if g<11.113+error_mv or g>105.209-error_mv:
                            break
                        count+=1
                    checks.append([name,error_mv,dwell,float(a),float(z),float(gap[5741]),
                                   max(0.,(count-1)*1.5),int(count>=span)])
        assert [r[-1] for r in checks]==[1,1,0,0,0,0,0,0,0]
        assert all(row[9]==8 for row in records if row[1]==2000)
        return {"Transition.csv":table("Trial,Epoch,S01,S02,S03,Pilot_V,Bank_V,SUM_A,LOAD_A,Paired,Bus_V,Precharge_V,Input_V",records),
                "Dwell.csv":table("Trial,Receiver_error_mV,Dwell_ms,Min_mV,Max_mV,At_bypass_mV,Continuous_sampled_ms,Possible_at_5743",checks)}
