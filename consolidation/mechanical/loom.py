"""Exact cable proximity checks and illustrative fabrication budgets, all in mm."""
import csv
from itertools import combinations
from math import pi, sqrt
import screen

RADIUS=.30
# Trial dimensional targets, not tested assembly or supplier capabilities.
JACKET=.025     # max .65 diameter
COMB=.05        # local lateral wander per wire in a restrained section
ROUTE=.15       # installed loom position relative to housing
FEATURE=.15     # external component or restraint edge
MOTION=.125     # residual movement beyond the two location allowances

def box(s):
    b=s.optimalBoundingBox(False,False)
    return (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax)

def separation(a,b):
    return sqrt(sum(max(a[j]-b[j+3],b[j]-a[j+3],0.)**2 for j in range(3)))

def nearest(shape,others):
    a=box(shape)
    if shape.ShapeType=='Wire':
        moving=[(e,box(e)) for e in shape.Edges]
    else:
        moving=[(shape,a)]
    order=sorted((separation(c,b),j,i) for j,(n,s,b) in enumerate(others)
                 for i,(e,c) in enumerate(moving))
    best=float('inf')
    for lower,j,i in order:
        if lower>=best:break
        n,s,b=others[j]
        d=moving[i][0].distToShape(s)[0]
        if d<best:
            best=d
            name=n
    return name,best

def read(name):
    with (screen.D/name).open() as stream:return list(csv.DictReader(stream))

def test(paths,pieces,bounds=box):
    records=[]
    def check(name,kind,other,gap,budget):
        result='POSITIVE' if gap>budget+1e-6 else 'REVIEW'
        records.append([name,kind,other,*[round(t,5) for t in (gap,budget,gap-budget,gap-.5)],result,'HOLD'])
        assert gap>=-1e-5,(name,kind,other,gap)

    for a,b in combinations(sorted(paths),2):
        d=paths[a].distToShape(paths[b])[0]
        check(a,'Wire pair',b,d-2*RADIUS,2*(JACKET+COMB))

    fixed=[];parts=[];straps={};joints={}
    for group,ref,color,shape,kind in pieces:
        item=(group+' / '+ref,shape,bounds(shape))
        if group=='Harness':
            if kind=='restraint':straps[ref.split()[0]]=shape
            elif kind=='bond':joints[ref.split()[0]]=shape
        elif group in ('Control','Power'):
            if kind not in ('laminate','lands'):parts.append(item)
        else:fixed.append(item)
    assert len(straps)==7 and len(joints)==26
    # Disregard intended contact with stakes, joints, own copper and laminate.
    # Approaching the board face at a joint is tested as a separate condition.
    for ref,curve in paths.items():
        for family,obstacles in [('Fixture',fixed),('Component',parts)]:
            name,d=nearest(curve,obstacles)
            check(ref,family,name,d-RADIUS,JACKET+ROUTE+FEATURE+MOTION)
    for ref,s in straps.items():
        for family,obstacles in [('Fixture',fixed),('Component',parts)]:
            name,d=nearest(s,obstacles)
            check(ref,family,name,d,2*FEATURE+MOTION)
    anchors=[(k,t,bounds(t)) for k,t in straps.items()]
    for ref,s in joints.items():
        name,d=nearest(s,anchors)
        check(ref,'Stake to joint',name,d,.10+.10)
    screen.rows('HarnessClearance.csv','item,check,nearest,nominal_mm,assumed_stack_mm,residual_mm,after_0.5_mm,status,release',records)
    print('Harness gaps',len(records),'at or below trial allowance',sum(r[-2]=='REVIEW' for r in records),flush=True)

    lengths=[]
    cable_mass=0.
    for r in read('SignalPaths.csv'):
        ref=r['power_land']
        # Allow 1.3 mm inside each joint, 1.15 mm at the shunt and 1%
        # forming allowance for the electrical and inertial estimates.
        developed=float(r['swept_length_mm'])
        assert abs(developed-paths[ref].Length)<1e-5
        length=(developed+1.3+(1.15 if r['destination'] in ('J566','J567') else 1.30))*1.01
        copper=.0507
        mass=length*(8.96*copper+2.2*(pi*(RADIUS+JACKET)**2-copper))
        cable_mass+=mass
        r20=length*.01724/copper
        r100=r20*(1+.00393*80)
        lengths.append([ref,r['destination'],r['net'],*[round(x,5) for x in
            (developed,length,r20,r100,mass)],'HOLD'])
    screen.rows('WireStudy.csv','from,to,net,axis_mm,budget_mm,R20_mOhm,R100_mOhm,mass_mg,release',lengths)

    load=[]
    stakes=read('StrainRelief.csv')
    mass=cable_mass+1.5*sum(float(s['net_volume_mm3']) for s in stakes)
    force=mass*1e-6*30*9.80665
    for r in stakes:
        area=float(r['footprint_mm2'])
        if not area:continue
        load.append([r['reference'],round(mass,5),30,round(force,6),round(area*.5,6),
                     round(force/(area*.5),6),'HOLD'])
    screen.rows('AnchorLoads.csv','anchor,whole_loom_mg,acceleration_g,load_N,half_area_mm2,required_mean_shear_MPa,release',load)

    # The rectangular joint allowance must sit inside the land on both faces.
    # Radius margin is checked at all four corners, as well as axial inset.
    fit=[]
    for r in read('Lands.csv'):
        ref=r['reference']
        if ref not in joints:continue
        s=joints[ref]
        xmin,ymin,zmin,xmax,ymax,zmax=box(s)
        x,y,z,w,d=(float(r[k]) for k in ('x_mm','y_mm','z_mm','width_mm','depth_mm'))
        xmargin=w*.5-max(abs(x-xmin),abs(xmax-x))
        ymargin=d*.5-max(abs(y-ymin),abs(ymax-y))
        assert sorted([w,d])==[1.,2.]
        radius=.25
        margin=min(xmargin,ymargin,radius-sqrt(max(0,radius-xmargin)**2+max(0,radius-ymargin)**2))
        seating=min(abs(zmin-z),abs(zmax-z))
        assert abs(seating-.05)<1e-6 and margin>=.19,(ref,margin,seating)
        fit.append([r['board'],ref,r['net'].lstrip('/'),*[round(t,5) for t in (xmargin,ymargin,margin,margin-.15,seating)],'HOLD'])
    assert len(fit)==26
    screen.rows('JointFit.csv','board,ref,net,x_inset_mm,y_inset_mm,min_inset_mm,after_0.15_mm,copper_height_mm,release',fit)
