"""B5 static, timing and fault sensitivities. No actual drive or qualification."""
from itertools import product
from math import log
from pathlib import Path
from runpy import run_path

HERE=Path(__file__).resolve().parent


def probe():
    # Two switched 75 ohm legs from local floating ISO5 to its isolated return.
    # Bound the aggregate imbalance as one unknown differential Norton source.
    # The assumption is conditional even when every transceiver is silent.
    # 10k shunted by 40k or 28k threshold branches, all 0.1%.
    def window(r):
        a=10000/r
        # Both independent dividers: at most 2*tolerance ratio error each.
        # Scale input-voltage errors to differential bus volts.
        error=2*a*(1.001/.999-1)+(1+a)*(.0055+2*20e-9*10010)/4.71
        return a-error,a+error

    low,high=window(40200),window(28000)
    print("Differential end windows / ISO5",low,high)
    for ends in (0,1,2,3):
        vv=[]
        for rail,rs,rt,lead,leg,load,leak in product(
            (4.71,5.29),(.99,1.01),(.99,1.01),(0,.4),(0,3),
            (0,5/30000),(-.0022,.0022)):
            r=150*rs+lead
            g=ends/(120*rt+leg)+load
            vv.append((1+r*leak/rail)/(1+r*g))
        print(f"{ends} ends, differential / ISO5 {min(vv):.5f}…{max(vv):.5f}")
        if ends<2:
            assert min(vv)>high[1]
        elif ends==2:
            assert min(vv)>low[1] and max(vv)<high[0]
        else:
            assert max(vv)<low[0]
    # An accidental resistor can stand in for a lost end. An open after test
    # invalidates its result. Positive observations never prove both contacts.
    equivalent=1/(1/120+1/120)
    assert low[1]<equivalent/(150+equivalent)<high[0]
    # Differential threshold failure if the assumed aggregate imbalance doubles.
    assert (1-151.9*.0044/4.71)/(1+151.9/59.4)<low[0]
    extra=5.29/(150*.99)+.0002+.0005+5.29/47000+(5.29-1.15)/(1300*.99)
    assert extra<.040
    print(f"Test allowance with return LED, short and active outcome overlaid {extra*1000:.3f} mA")
    # Revisit A3: break C4 immediately after leader. Its own dividers stay on
    # this side, all remote monitors and the 330 ohm end sit beyond 60 ohms.
    for n in (3,4):
        load=1/(1/330+(n-1)*(1/52500+1/72500))
        net=1/(1/(60+load)+(1/52500+1/72500))
        near=5*net/(330.25+net)
        far=near*load/(60+load)
        assert 2.126<far<near<2.799
        print(f"N={n} broken C4 + 60 ohm bypass passes at {near:.3f}/{far:.3f} V, "
              f"{near-far:.3f} V return shift")


def current(n):
    # N station LEDs plus one unpowered inverter LED. Stated VF range and
    # inactive emitter leakage are stress inputs. No compliance headroom claim.
    def loop(devices):
        return ((14.28-1.90*devices-.90-.10)/(1870*1.01),
                (15.72-1.15*devices-.30)/(1870*.99))
    low,high=loop(n+1)
    assert high<.006
    print(f"N={n} RUN loop current {low*1000:.4f}…{high*1000:.4f} mA, "
          f"one LED short high {loop(n)[1]*1000:.4f} mA")
    # Supply recovery challenge and dark follower leakage.
    droop=low-.06*15/(1870*1.01)-n*5e-6
    print(f"N={n} with 6% supply droop and {n} × 5 uA shunt {droop*1000:.3f} mA")
    assert (droop>=.002)==(n==3)
    for cap in (100,200):
        tau=1870*1.01*cap*1e-6  # pF × ohm, result in us
        rise=log(9)*tau
        threshold=-tau*log(1-.0016/low)
        print(f"N={n} {cap} pF RUN rise {rise:.3f} us, 1.6 mA at {threshold:.3f} us")
        assert (rise<.5)==(cap==100)
    # Common build for N=3 and extension. Keep stress and binned cases
    # separate. 60 mV total excursion beyond static, not 6% nominal.
    for vf_low,vf_high in ((1.15,1.90),(1.25,1.80)):
        lo=(14.22-(n+1)*vf_high-.90-.10)/(1820*1.002)-n*5e-6
        hi=(15.78-(n+1)*vf_low-.30)/(1820*.998)
        room=(lo-.002)*(1820*1.002)
        assert lo>=.002 and hi<.006
        print(f"N={n} VF {vf_low}…{vf_high} narrow RUN {lo*1000:.4f}…{hi*1000:.4f} mA, "
              f"additional low-side headroom {room*1000:.1f} mV")
        if n==4 and vf_high>1.8:
            assert lo-25e-6<.002
    charge=28e-6*.0065+200e-9
    assert charge/(47e-6*.8)<.011
    # Charge only. No inductor, ESR, control-loop, ringing or start-up credit.
    assert (15.72+.06*15-4*1.15-.30)/(1820*.998)>.006
    return low,high


def power():
    study=run_path(str(HERE.parent/"bias/check.py"))
    # Two separate direct 12 V to 15 V converters replace the RUN5 loads.
    # Use the same rough 70% incremental + no-load debit as A2.
    per=.36+15.78*(15.78/990+.0018+.006+.0005)/.70
    assert 14.28/1010>.0134 and 15.72**2/990<.5
    print(f"Per operating RUN converter {per:.4f} W at 12 V")
    for leader in (True,False):
        base=study["stage"]("run",leader,witness=True)
        p5=base[1]-(1. if leader else 0)
        # 2 x TLP2361, 2 x UCC5350, cold detector receiver, logic reserve.
        p3=base[2]+.040
        direct=base[0]+2*(per if leader else .012)+(.20 if leader else 0)
        # Even in run count sense current and pull-up. One extra 5 V coil
        # plus ISO probe only in the separate cold challenge.
        comm=base[5]+.0005*5.29/.70
        revised=direct+comm+(p5+p3+base[3])/.80
        cold=5.25**2/(237*.90)/.80+.040*5.29/.70
        print(f"{'Leader' if leader else 'Follower'} RUN total {revised:.4f} W at 12 V, "
              f"increment {revised-base[-1]:+.4f} W, 5 V {p5:.4f} W + 3V3 {p3:.4f} W")
        print(f"Cold test stress overlay +{cold:.4f} W, ISO5 <{1000*(base[4]+.0405):.3f} mA")
        assert p3/3.34<2 and p5/5<2 and base[4]+.0405<.4
        v,aux,total,loss=study["post"](25.6,revised,10.647428,.080,.80)
        print(f"25.6 V trial {v:.3f} V module, {aux:.4f} A module, {total:.4f} A total, {loss:.3f} W path")


def can(n):
    # Route allocation, all stations are identical and the inverter has
    # the same isolated bus pins. Include stubs and both passive terminations.
    pitch=.120
    stub=.025
    ends=.080+.080
    wire=(n-1)*pitch+ends+(n+1)*stub
    longest=(n-1)*pitch+ends+2*stub
    transit=longest/.150
    load=wire*40+n*15+(n+1)*5
    dc=1/(2/118.8+(n+1)/30000)
    assert (load<100)==(n==3)
    nominal=800-2*(120+130+transit)-12.5-15-1000*10*206e-6
    uncertainty=12.5+200*10*206e-6+15
    setup=137.5-(200-(155-45))-uncertainty
    hold=(400-(210+15))-137.5-uncertainty
    assert nominal>0 and setup>0 and hold>0
    print(f"N={n} CAN {wire:.3f} m {load:.2f} pF {dc:.2f} ohm, "
          f"margin nominal/setup/hold {nominal:.3f}/{setup:.3f}/{hold:.3f} ns")
    print(f"Stub reflection round trip {2000*stub/150:.3f} ns, "
          f"longest path round trip {2*transit:.3f} ns")
    assert hold-10<0
    tight=wire*40+n*15+(n+1)*2.2
    assert tight<100
    # Endpoint SPI needs a 120 MHz host. Its 60 MHz CAN kernel uses
    # a different number of quanta per bit at the same nominal rates.
    endpoint_q=1000/60
    eu=uncertainty-12.5+endpoint_q
    se=8*endpoint_q-(200-(155-45))-eu
    he=(400-(210+15))-8*endpoint_q-eu
    assert min(se,he)>0 and min(se,he)<10
    print(f"N={n} restricted route {tight:.2f} pF, endpoint {se:.3f}/{he:.3f} ns")
    # 80 MHz FDCAN kernel in both phases, data 11 quanta to SSP offset.
    # M_CAN delay compensation samples a delayed transmitted bit. It does
    # not extend the remote receiver's eye or cancel unknown direction skew.
    assert 215/12.5+11<127


def run():
    probe()
    power()
    for n in (3,4):
        current(n)
        can(n)
