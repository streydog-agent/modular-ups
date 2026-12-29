"""Support and local-current screening. Hypothetical probes carry no release authority."""
from math import dist
import sys
from terminals import HERE, read, WIRE
from shop import record

# Volume allowance, g per cm3, for a gravity comparison. Solder and the
# copper-based details are counted as dense as copper. Tails are separate.
DENSITY = {'Support':1.8,'Shield':2.,'Copper':8.96,'Mould':1.8,'Bed':1.14,
           'Fillet':8.96,'Metal':8.96,'Jacket':8.96,'NTC':8.96}
GROUPS = {
    'BUS1Bed':'BUS1_Cover BUS1_Saddle BUS1_Spur BUS1_Trunk',
    'BUS2Bed':'BUS2_Cover BUS2_Saddle BUS2_Spur BUS2_Trunk',
    'RearBed':'RearBranch S1_Splice S2_Splice S3_Splice S4_Splice S8_Splice',
    'SideLow':'SideBranch S7_Splice',
    'WetLow':'WetBar WetCover '+' '.join('WET'+str(i)+'_JoinB' for i in range(1,8)),
    'PostBond':'PostBarrier',
    'InletBed':'InletLeft InletWeb InletRight',
    'SaddleBed':'FeedBottom FeedTop',
}
GROUPS['WetHigh']='WetCarrier WetLow '+GROUPS['WetLow']
GROUPS['SideHigh']='SideCarrier SideLow '+GROUPS['SideLow']
GROUPS['TieBed']='RearCarrier BUS1Bed BUS2Bed RearBed '+' '.join(
    GROUPS[k] for k in ('BUS1Bed','BUS2Bed','RearBed'))


def retained():
    parts=read(HERE/'Exchange'/'Parts.csv')
    bodies={r['Instance']:r for r in parts}
    patches={r['Anchor'] for r in read(HERE/'Transfer.csv')}
    assert set(GROUPS)=={r['Instance'] for r in parts if r['Family']=='Bed'}
    assert patches<=set(GROUPS)
    def xyz(r,n):
        return [float(r[c+str(n)+'_mm']) for c in 'XYZ']
    for bed, names in GROUPS.items():
        b=bodies[bed]
        a,e=xyz(b,0),xyz(b,1)
        t,w,l=sorted(round(v-u,4) for u,v in zip(a,e))
        area=w*l
        assert abs(t*area-float(b['Volume_mm3']))<.00001
        c=[(v+u)*.5 for u,v in zip(a,e)]
        mass=moment=0.
        for key in names.split():
            part=bodies[key]
            m=DENSITY[part['Family']]*float(part['Volume_mm3'])/1000.
            lever=dist([max(abs(u-o),abs(v-o)) for u,v,o in zip(xyz(part,0),xyz(part,1),c)],[0.,0.,0.])
            mass+=m
            moment+=m*lever
        force=mass*2.*9.80665/1000.
        torque=moment*2.*9.80665/1000.
        # Average shear and elastic rectangular-edge stress sensitivity for a
        # uniaxial bending moment about the weaker section. No peel allowable.
        section=area*w/6.
        yield [bed,'Host' if bed in patches else 'Intermediate',t,w,l,*[round(x,6) for x in (
            area,mass,force,torque,force/area,torque/section,1./area,10./section)],names,'HOLD']


def local():
    data=read(HERE.parent/'Power'/'Demand.csv')
    r={q['Piece']:q for q in read(HERE/'Cuts.csv')}
    def R(k):
        row=r[k]
        a=WIRE[int(row['AWG'])]
        assert a.sku==row['Stock']
        return float(row['Each_mm'])*a.resistance/1000.
    def pair(name,a,b,amps,trial):
        cold=R(a)+R(b)
        warm=cold*(1.+.00393*65.)
        return [name,r[a]['ID'],r[b]['ID'],trial,*[round(t,6) for t in (
            amps,cold,warm,warm*amps,warm*amps*amps)],'HOLD']
    for mode in sorted({r['Aux'] for r in data}):
        worst=max(float(r['Brick12_A']) for r in data if r['Aux']==mode)
        yield pair('V12_LOCAL','B19','B20',worst,mode+' peak of mean bias tests')
    for resistance,entry,volts in ((22.,'R414',26.8),(5.6,'R415',26.8),
                                  (82.,'R503',50.),(82.,'R504',50.)):
        a,b=['RH_'+entry+'_'+i for i in ('1','2')]
        # Entire voltage across one part even where actual drops are shared.
        i=volts/(resistance*.99)
        yield pair(entry,a,b,i,str(volts)+' V on one resistor at -1%')


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--write'])
    record('Bonds','Patch Target Depth_mm Width_mm Span_mm Area_mm2 Rigid_g Force2g_N '
           'Torque2g_Nmm Shear2g_MPa Bending2g_MPa Shear1N_MPa Bending10Nmm_MPa '
           'ChargedBodies State',retained(),bool(sys.argv[1:]))
    record('Locals','Pair First Second Trial Mean_A R20_mOhm R85_mOhm Drop85_mV Power85_mW State',
           local(),bool(sys.argv[1:]))
