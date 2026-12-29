"""Finished free lead lengths, formation tolerance and cold rejection cases."""
from math import tan
from datum import *
from loom import FREE,packed,CORES
from reach import GAUGES,sweep
from breakout import therm,wire,LAP_START
from clamp import clip,stock as clip_frame,bead,blind
from lead import FLOAT,SLEEVE

LAP=1.25
DRIFT=.40


def schedule():
    cards=[r for r in rows(HERE/'Cuts.csv') if r['State']=='Packed']
    assert len(cards)==6
    for r in cards:
        exact=float(r['EachCut'])
        base=float(r['Fitted'])
        rough=float(r['Rough'])
        assert rough+1.50<650.
        assert float(r['FinalEndSlip'])==0.
        if r['Piece'].endswith('_F'):
            thermal=18.e-6*60.*(base+1.5)
            full=abs(base-exact)+1.50+2*.20+.25+thermal
            assert full<FLOAT
            print(r['Piece'],'neutral float needed at Δ60 K',round(full,4),flush=True)
        else:
            fit=abs(base-exact)+1.+.15
            thermal=(base+4.)*17.e-6*35.+.03
            assert fit<LAP and thermal<DRIFT
            assert rough-1.50>=base+FLOAT+1.
            print(r['Piece'],'trim float',round(fit,4),'differential bow required',round(thermal,4))
    for span in FREE:
        cut=span+6.2+SLEEVE
        travel=FLOAT+1.50+60.e-6*60.*(cut+1.50)
        for dl in (-travel,travel):
            strain=dl/(span-abs(dl))
            scale=sqrt(1.-strain*(2.+strain)/tan(radians(55.))**2)
            diameter=(6.65+.05)*scale
            bore=(5.40-.08)*scale
            assert diameter<6.80 and bore>5.20
            print('Sleeve cut, travel, OD and ID',cut,*[round(x,3) for x in (dl,diameter,bore)])
    assert 6.>FLOAT and 17.e-6*65.*610.>DRIFT


def trial():
    for i in (0,1):
        for lap,travel in ((LAP,FLOAT),(-LAP,-FLOAT)):
            path=packed(i,free=FREE[i]+travel)
            assert path.segments[-1][2]>=10.99
            assert abs(path.p.x-packed(i).p.x-travel)<1.e-6
            assert all(abs(path.developed(k)-packed(i).developed(k)-travel)<1.e-6 for k in CORES)
            probe=Model('Laps')
            bead.install(probe,i,lap=lap)
            assert not probe.strict()
            assert probe.check(verbose=False)==([],[])
            assert not list(probe.collisions(clip(i).merge(blind())))
            j=Model('Mount').merge(probe,basis=clip_frame(i).basis())
            for state in ('Packed','Deployed'):
                offset=DRIFT if travel>0 else -DRIFT
                m=Model('Form')
                for key in 'AB':
                    f,t=therm(i,state,key,offset,lap)
                    base=therm(i,state,key,0.,0.)[0].length
                    assert abs(f.length-base-offset-lap)<1.e-6
                    wire(m,f,key,i)
                    wire(m,t,key,i,bare=True)
                assert not list(m.collisions(j))
                assert m.check(verbose=False)==([],[])
                print('End',i,state,'joint start',LAP_START+lap,'bow shift',offset,flush=True)


if __name__=='__main__':
    schedule()
    for ds in [(d,d) for d in GAUGES]+[(19.5,17.5),(6.,20.),(20.,6.)]:
        print(ds,'independent ends ±3',*[round(v,3) for v in sweep(ds,FLOAT)],flush=True)
    trial()
