"""Vertical installation of the complete dressed assembly into an open U.

With the tray fixed, every point of every other installed part translates
downwards. An obstacle enclosing the fixed part and all projections towards
-Z is therefore a conservative *continuous* test. There is no sampled
distance or loft across wire corners. Cold nominal calculation only.
"""
import sys
from datums import STUDS, HERE, read
from boards import board_budget, critical, native, native_groups
from ledgers import checkfile
from solid import *
from structure import tray

STATIONARY=('Tray','Spreader','WallBond','FloorBond','HotFilm','FloorFilm',
            'Pad1Seat','Pad2Seat','Pad1Bar','Pad2Bar','Pad1Film','Pad2Film','Doubler')
LAST=tuple('Clamp'+s+str(y).replace('.','_') for s in 'LR' for y in STUDS)+(
      'AFrFloorBolt','AReFloorBolt','BFrFloorBolt','BReFloorBolt',
      'FrontLSide0','FrontLSide1','FrontRSide0','FrontRSide1',
      'BackLSide0','BackLSide1','BackRSide0','BackRSide1',
      'StopSide0','SupportFront0','SupportFront1','BootStrap0','BootStrap1',
      'CombBolt0','CombBolt1','SenseBolt0','SenseBolt1','CanSide0','CanSide1')


def covers(fixed):
    """Closed envelope of each footprint, conservative at all curved walls."""
    for side in ('Left','Right'):
        for i,(a,b,x,y,l,r,_,_) in enumerate(tray().segments):
            x0,x1,h=(1.,2.20,l) if side=='Left' else (123.80,125.,r)
            yield 'Tray',side+str(i),block(x0,a,-125.,x1,b,.60+h)
    yield 'Tray','Lower',block(1.,2.4,-125.,125.,201.6,1.80)
    yield 'Tray','LeftArc',block(1.,2.4,-125.,3.7,201.6,3.3)
    yield 'Tray','RightArc',block(122.3,2.4,-125.,125.,201.6,3.3)
    yield 'Spreader','Upright',block(122.50,66.,-125.,123.70,125.,51.40)
    yield 'Spreader','Angle',block(121.,66.,-125.,123.70,125.,4.60)
    yield 'Spreader','Base',block(39.,66.,-125.,123.70,125.,3.10)
    for key in STATIONARY[2:]:
        sh=fixed.items[key].shape
        x,y,z,a,b,c=bounds(sh)
        if key=='FloorFilm':
            # The insulating sheet has four holes for drop-through pillars.
            # Extend its *real* constant plane section through the lower mask.
            top,=[f for f in sh.Faces if abs(f.CenterOfMass.z-c)<1.e-6]
            yield key,key,top.extrude(-(c+125.)*Z)
        else:
            yield key,key,block(x,y,-125.,a,b,c)


def prove(fixed,screen):
    result=[]
    for key in STATIONARY:
        sh=fixed.items[key].shape
        # A changed web, emboss, screw or projecting shim cannot be silently
        # omitted. Use a single n-ary difference at each source shape.
        check=sh.cut([s for name,k,s in screen if name==key])
        assert abs(check.Volume)<.00001,(key,check.Volume)
        result.append([key,'fixed',1,len(sh.Solids),sum(name==key for name,k,s in screen),
                       0,'Outside movement screen',HOLD])
    return result


def check_sweep(group,src,screen):
    total=solids=tests=0
    maps=[(ref,bounds(s),s) for _,ref,s in screen]
    for key,part in src:
        upper=bounds(part)
        assert upper[2]>-125.
        total+=1
        solids+=len(part.Solids)
        for ref,box,barrier in maps:
            if not positive_overlap(box,upper):
                continue
            tests+=1
            v=abs(part.common(barrier).Volume)
            assert v<.00001,(group,key,ref,v)
    print('Vertical',group,total,solids,tests,'exact candidates',flush=True)
    return [group,'drop',total,solids,tests,0,'Continuous Z',HOLD]


def tool_lines(body,variants):
    """All final screws approach in outside half spaces, normal to a skin.

    Include the entire swept buried shank and head near the driver end in
    the common test. At its seat, the same or larger head section occupies
    every interior depth of the counterbore as during approach.
    """
    outside=Model('Tools')
    out=[['At','Axis','x','y','z','Long_mm','BladeAF_mm','ApproachOD_mm','Height_mm','State']]
    for key in LAST:
        shape=body.items[key].shape
        x,y,z,a,b,c=bounds(shape)
        assert 'DIN 7991 M2' in body.items[key].part,(key,body.items[key].part)
        centre=V((x+a)*.5,(y+b)*.5,(z+c)*.5)
        if key.endswith('FloorBolt'):
            axis=-Z
            p=V(centre.x,centre.y,z)
            length=c-z
        elif centre.x>63.:
            axis=X
            p=V(a,centre.y,centre.z)
            length=a-x
        else:
            axis=-X
            p=V(x,centre.y,centre.z)
            length=a-x
        # Shank travel in free space needs the head envelope above the face.
        # Driver OD includes spin, radial runout and socket nose.
        witness=union(cyl(4.,p,18.*axis),cyl(10.,p+18.*axis,55.*axis))
        outside.add(key,key,witness)
        k=('-Z' if axis.z else '+X' if axis.x>0 else '-X')
        out.append([key,k,*[round(n,4) for n in p],round(length,3),1.3,4,18,HOLD])
    assert len(LAST)==31 and len(outside.items)==31
    # The tool shoulder never enters the exterior skin. For the first
    # .04 mm the screw head already occupies the entire approach cylinder.
    masks=[(k,bounds(s.shape),s.shape) for k,s in body.items.items()]
    for model in variants:
        masks.extend((k,bounds(s.shape),s.shape) for k,s in model.items.items())
    for name,tool in outside.items.items():
        a=bounds(tool.shape)
        for key,box,part in masks:
            if name==key or not positive_overlap(a,box):
                continue
            v=abs(part.common(tool.shape).Volume)
            assert v<.00001,(name,key,v)
    return out


def gaps(body):
    # The original positive clearance was smaller than a realistic stack.
    # Replay the released 77bcf27 dimensions, then enforce a 1 mm floor for
    # the installed clip and 5 mm to the upright during vertical insertion.
    def extent(ref,i):
        return bounds(body.items[ref].shape)[i]
    right=max(extent(k,3) for k in ('TS9414Band','C502Sleeve'))
    older=126.-8.93-right
    assert abs(older-.195)<.00001
    belt_to_lug=min(extent(k,0) for k in body.items if k.startswith('B_Boss'))-right
    side_clear=122.50-right
    assert belt_to_lug>1. and side_clear>5.
    # Rear comb relief at the full swept position of the seat doubler.
    beam=body.items['CombRail'].shape.common(block(1.,141.40,0.,3.80,148.60,50.))
    rear=bounds(beam)[2]-extent('Doubler',5)
    assert rear>.9
    return [('Former B boss to strap',older,'Reject − previous insertion'),
            ('Fixed B barrel to strap',belt_to_lug,'Same moving cassette'),
            ('Spreader to strap',side_clear,'Throughout drop'),
            ('Comb to seat backer',rear,'End of drop')]


def loading(parts,loom,save=False,full=True):
    body=parts['Station']
    table=[['Group','Stage','Entries','Solids','Tests','Positive_mm3','Scope','State']]
    fixed=Model('Fixed')
    sweep=Model('Cassette')
    for key,item in body.items.items():
        if key in STATIONARY:
            fixed.items[key]=item
        elif key not in LAST:
            sweep.items[key]=item
    assert set(LAST).issubset(body.items)
    assert len(fixed.items)+len(sweep.items)+len(LAST)==len(body.items)
    screen=list(covers(fixed))
    table+=prove(fixed,screen)
    budgets=Model('PCB maximum').merge(board_budget('Power')).merge(board_budget('Control')).merge(critical())
    for model in (sweep,loom,budgets):
        table.append(check_sweep(model.name,((k,p.shape) for k,p in model.items.items()),screen))
    # The cassette row covers the common body only. Test both mutually
    # exclusive positions of every selector separately against the same tray.
    variants=[]
    for name,n in (('Member',2),('Pilot',2),('VacantRole',6),('EndRole',6),
                   ('Engaged',2),('Disengaged',2)):
        model=parts[name]
        assert len(model.items)==n
        check_sweep(name,((k,p.shape) for k,p in model.items.items()),screen)
        variants.append(model)
    for ref,gap,detail in gaps(body):
        print(ref,round(gap,4),detail,flush=True)
    toolpaths=tool_lines(body,variants)
    if full:
        for board in ('Power','Control'):
            shape=native(board)
            row=check_sweep(board+' STEP',native_groups(shape,board),screen)
            assert row[3]==len(shape.Solids)
            table.append(row)
        checkfile('Insertion.csv',table,save)
        checkfile('Approaches.csv',toolpaths,save)


if __name__=='__main__':
    from station import inventory
    from wired import installed
    loading(inventory(),installed(),'--write' in sys.argv)
