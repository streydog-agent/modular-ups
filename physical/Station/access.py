"""Dry field access exercise. No energized access or touch rating is implied.

Tool passages include conservative 360 degree handle envelopes. Rotating
screw slots turn with their bit. First check the actual bit against its
own slot, then exclude only this one rotating screw for the rotation test.
"""
from dataclasses import dataclass
import sys
import boot,field,keeper,rail,service,shields
from connectors import microfit
from ledgers import checkfile
from solid import *


class Fixture:
    """Install and cache located static shapes for many local tests."""
    def __init__(self):
        self.shapes={}
        self.box={}
    def put(self,k,shape):
        self.shapes[k]=shape
        self.box[k]=bounds(shape)
    def add(self,model,prefix='',dist=O,except_roles=()):
        for k,part in model.items.items():
            if part.role in except_roles:
                continue
            assert prefix+k not in self.shapes
            self.put(prefix+k,shift(part.shape,dist) if dist.Length else part.shape)
        return self
    def clear(self,name,shape,skip=()):
        a=bounds(shape)
        tested=0
        for key,b in self.box.items():
            if key in skip or not positive_overlap(a,b):
                continue
            v=abs(shape.common(self.shapes[key]).Volume)
            assert v<.00001,(name,key,v)
            tested+=1
        return tested


@dataclass
class Use:
    target:str
    point:object
    out:object
    across:object
    slot:float
    bite:float
    wide:bool=False


def rotate_screw(table,fixture,use,step=0.):
    k,p,d,u=use.target,use.point,use.out,use.across
    t=1.30 if use.wide else field.GAUGE
    w=6.2 if use.wide else field.FINE
    p+=step*d
    src=field.driver()
    base,v,a=(p+d*58.,-d.cross(u),-d) if use.wide else (p,d.cross(u),d)
    bit=orient(src.shape,base,u,v,a)
    target=shift(fixture.shapes[k],step*d)
    assert intersection(bit,target)<.00001,(k,'slot')
    assert target.distToShape(bit)[0]<.061,(k,'tip gap',target.distToShape(bit)[0])
    # The installed tip centred and in its slot. Check the limiting flank.
    assert intersection(shift(bit,.28*d.cross(u)),target)>.0001,(k,'no drive')
    assert use.slot-t>=.07 and use.bite>.40,(k,use.slot,t)
    # The M1.6 pocket refuses the full Ø3.20 shank. The first 1.50 is
    # ground to a 2.75 × .43 tang, including its full cylinder of rotation.
    spin=union(cyl(6.65 if use.wide else 2.85,p,1.50*d),
               cyl(6.65 if use.wide else 3.25,p+1.45*d,12.60*d),
               cyl(12.25,p+13.90*d,62.*d))
    if k=='CapScrew0' and step==0.:
        assert intersection(cyl(3.20,p,14.*d),fixture.shapes['PlugCover'])>.1
    assert abs(bit.cut(spin).Volume)<1.e-5,(k,bit.cut(spin).Volume)
    n=fixture.clear(k,spin,(k,))
    table.append([k,'wide' if use.wide else 'fine',round(step,4),
                  *[round(r,5) for r in (*p,*d)],w,t,use.slot,use.bite,n,HOLD])


def drivers(parts,body,table):
    cold=Fixture().add(body).add(parts['InletGuard'],prefix='Cold_')
    for step in (0.,service.FREE):
        rotate_screw(table,cold,Use('Door_Screw',V(39.,2.60,80.25),-Y,X,.95,.85),step)
    for step in (0.,2.75):
        rotate_screw(table,cold,Use('ServiceKey',V(21.05,69.90,85.05),Z,X,.86,1.15),step)
    for group,target in (('Member','Blank'),('Pilot','PilotToken')):
        pilot=Fixture().add(body).add(parts[group])
        for step in (0.,4.50):
            rotate_screw(table,pilot,Use(target,V(74.,63.,85.30),Z,X,.70,.80),step)
        pilot.clear(target,cyl(8.55,V(74.,63.,84.65),21.*Z),(target,))
    for i,y in enumerate(keeper.EDGE):
        for step in (0.,2.65):
            rotate_screw(table,cold,Use('Cold_Seat'+str(i),V(40.5,y,85.40),Z,X,.64,.60),step)
    opened=Fixture().add(body,except_roles=('door','captive'))
    opened.add(service.cover(service.OPEN_ANGLE,service.FREE),prefix='Swing_')
    for x,ref in zip(service.FUSE_X,('501','1101')):
        for step in (0.,6.,102.):
            rotate_screw(table,opened,Use('FH'+ref+'_carrier',V(x,7.20,service.MATE_Z),
                                        -Y,X,1.8,1.70,True),step)
    detached=Fixture().add(parts['Plug']).add(parts['LeadGuard'])
    for i,(y,z) in enumerate(shields.PATTERN):
        for step in (0.,3.75):
            rotate_screw(table,detached,Use('CapScrew'+str(i),V(5.78,y,z),X,Y,.51,.52),step)
    installed=Model('Plug')
    boot.deploy(installed,parts['Plug'])
    held=Fixture().add(body).add(installed)
    for i,y in enumerate(keeper.EDGE,1):
        for step in (0.,keeper.RETRACTION):
            rotate_screw(table,held,Use('Plug_BootLock'+str(i)+'Screw',
                         V(40.5,y,88.25),Z,X,.70,.65),step)
    print('Slotted drive',len(table)-1,'positions. Old .55 grind would exceed the .51 slot',flush=True)
    assert .55>.51>field.GAUGE


def release_tool(angle=10.):
    """Wedge flipped end-for-end, round nib perpendicular to latch pad."""
    tip=V(5.30,158.,110.20)
    ref=V(10.35,89.10,6.15-boot.release_travel(angle))
    local=orient(shift(field.wedge(),-tip),ref,X,-Y,-Z)
    return orient(local,*boot.BASIS)


def inlet(parts,body,table):
    state=Fixture().add(body)
    moving=Model('Moving')
    boot.deploy(moving,shields.plug(keeper.RETRACTION))
    state.add(moving)
    for angle in (0.,2.,4.,6.,8.,10.):
        case=boot.fixed(angle)
        for key in ('J102_103_body','Release'):
            state.put('Boot_'+key,orient(case.items[key].shape,*boot.BASIS))
        probe=release_tool(angle)
        n=state.clear('Nib',probe)
        seat=state.shapes['Boot_Release']
        gap=probe.distToShape(seat)[0]
        assert gap<.00001
        p=boot.BASIS[0]+10.35*boot.U+89.1*Y+(6.15-boot.release_travel(angle))*boot.W
        table.append(['Boot_Release','nib',angle,*[round(r,5) for r in (*p,*boot.W)],
                      2.5,'','',round(boot.release_travel(angle),6),n,HOLD])
    print('Boot release. Round nib reaches the full pad stroke independently of the lock screws.')


def cam(parts,body,table):
    seam=Fixture().add(body)
    other=Fixture().add(parts['Cap'])
    left=Fixture().add(body,dist=-126.*X)
    mate=Fixture().add(rail.Rail('INV').build())
    tool=field.wedge()
    for angle in (0.,2.,4.,6.,8.,10.,10.):
        if angle==10. and table[-1][0]=='J9107_body' and table[-1][2]==10.:
            z=0.
        else:
            z=field.distance(angle)
        current=shift(tool,z*Z)
        for m,k in ((seam,'A_JA9105_body'),(other,'J9107_body')):
            m.put(k,shift(microfit(6,False,angle),V(0,147.5,71.5)))
            n=m.clear(k,current)
            gap=m.shapes[k].distToShape(current)[0]
            assert gap<.005,(k,angle,z,gap)
            p=field.PILOT+z*Z
            table.append([k,'wedge',angle,*[round(r,5) for r in (*p,*Z)],
                          field.WIDTH,'','',round(z,6),n,HOLD])
        for m in (left,mate):
            m.clear('Opposed wing',current)
    print('Release ramp clears both stations, INV tongue and end frame',flush=True)


def access(parts,save=False):
    field.table()
    out=[['Interface','ToolEnd','Lift_mm_or_deg','X','Y','Z','OutX','OutY','OutZ',
          'BitWidth','BitThickness','SlotWidth','Bite_or_lift','Tests','State']]
    body=parts['Station']
    drivers(parts,body,out)
    inlet(parts,body,out)
    cam(parts,body,out)
    checkfile('Access.csv',out,save)


if __name__=='__main__':
    from station import inventory
    access(inventory(),'--write' in sys.argv)
