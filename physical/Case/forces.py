"""Cold lead sensitivity. No battery, current, force or protection approval."""
from math import expm1,tan
from decimal import Decimal
from lead import *


def retention():
    # Smooth rod and equivalent opposing tooth planes. A normal N on each
    # side needs N tan(beta) friction on EACH plane just to avoid expulsion.
    # Axial reserve assumes no simultaneous vertical or torsional load.
    print('dry d, jaw angle, minimum friction, pull N at mu=.30 and N=10')
    for d in GAUGES:
        beta=radians(angle(d)/2.)
        fraction=tan(beta)
        reserve=2.*10.*(.30*cos(beta)-sin(beta))
        print(d,*[round(v,4) for v in (2.*degrees(beta),fraction,reserve)])
    assert .20<fraction<.30 and 0.<reserve<1.
    # Wire force and contact pressure are independent of the ampere mark.
    assert .20*cos(beta)-sin(beta)<0.
    print('Illustrative normal force 10 N needs ideal squeeze at x30, N',
          round(10.*(TIP-PIVOT.x)/(PIVOT.x-30.),2))


def duty():
    # Typical at room temperature. 14 AWG copper at 2.08 mm² ideal area is
    # intentionally optimistic, omitting lay factor and factory internals.
    length=sum(float(r['CutFromOuterFace']) for r in rows(HERE/'TailCuts.csv'))/1000.
    legs=[r for r in rows(HERE/'Cuts.csv') if r['Piece'].endswith('_F') and r['State']=='Packed']
    main=sum(float(r['EachCut']) for r in legs)/1000.
    resist=(1.15*main/304.8,.01724*length/2.08,.00355)
    f25,h25=.75*20.,.60*20.
    print('External 10 pair, exposed 14 pair, nominal cold 314 mΩ',
          *[round(v*1000.,4) for v in resist])
    print('Duty A, conductor W, tails W, link W, known drop V, W per added milliohm')
    for i in (h25,f25,16.,20.,27.,40.):
        print(i,*[round(i*i*v,4) for v in resist],round(i*sum(resist),4),round(.001*i*i,4))
    # Reuse illustrative loaded low post, run-bias, and efficiency trials
    # only. Nothing in these equations programs the inverter or controller.
    p=25.9
    bias=14.62/.80
    def current(watts,eta):
        need=watts/eta+bias
        r=sum(resist)
        return 2.*need/(p+sqrt(p*p-4.*r*need))
    for share,eta in ((450./(3.*.91),.80),(240.,.80),(240.,.85)):
        print('Example station W, assumed stage efficiency, A',round(share,3),eta,round(current(share,eta),3))
    assert current(240.,.80)>h25>current(240.,.85)
    assert 16.>f25>h25
    print('240 W at holder recommendation needs efficiency ≥',
          round(240./((p-h25*sum(resist))*h25-bias),5),'before further contact losses')


def faults():
    # Short time constant current. Material assumptions for copper only.
    # The irreversible temperature/event history of insulation and joints,
    # contact hot spots, fuse clearing arc and BMS are not represented.
    def rise(i2t,area):
        alpha=.00393
        gain=1.724e-8/(8960.*385.*(area*1.e-6)**2)
        return expm1(gain*i2t*alpha)/alpha
    cases=[r for r in rows(EL/'Clearing.csv') if r['Fault']=='post to R9670']
    assert len(cases)==3
    for r in cases:
        i=float(r['V'])*1000./float(r['Loop_mohm'])
        assert abs(i-float(r['Prospective_A']))<.001
        assert float(r['V'])<=125. and i<10000.
        i2t=i*i*float(r['Time_s'])
        assert abs(i2t-float(r['Applied_A2s']))<.01
        print('Post A, applied A²s, ideal 14/10 copper adiabatic rise K',
              *[round(v,3) for v in (i,i2t,rise(i2t,2.08),rise(i2t,5.26))])
    for value in (631.,40.**2*30.):
        print('Reference A²s, ideal 14 rise K',value,round(rise(value,2.08),3))
    assert 27.**2*3600.>2.6e6  # long overload, no adiabatic extrapolation
    assert 26.8/.002>10000.   # counterexample beyond the 125 V DC interrupt entry
    assert float(cases[-1]['Applied_A2s'])<631.<float(cases[0]['Applied_A2s'])


def sourcing():
    quotes=rows(HERE/'LeadQuotes.csv')
    spec={CLIPS[0]:3,CLIPS[1]:3,HOLDER:3,SPLICE:3,LINK:3,'PTF564K9900BYEK':12,'NTCLE100E3103JB0':6}
    assert len(quotes)==len(spec)
    for r in quotes:
        qty=spec.pop(r['Item'])
        assert int(r['StockObserved'])>=qty==int(r['Qty'])>=int(r['BreakQty'])
        assert qty*Decimal(r['UnitUSD'])==Decimal(r['ExtUSD']) and r['State']=='HOLD'
    print('Seven selected line items, USD',sum(Decimal(r['ExtUSD']) for r in quotes))


if __name__=='__main__':
    retention()
    duty()
    faults()
    sourcing()
