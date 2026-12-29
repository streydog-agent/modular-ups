"""Check the assembled adapter against the imported mating parts and faults."""
from carrier import board,POSTS
from dock import *
from interlocks import FRAMES, KEY_FACE, TIP, INSERTION

def slide(m,ref):
    # A conservative rectangular swept volume for the complete inserted
    # tongue. All other parts of each bracket stay ahead of the head plane.
    b=FRAMES[ref]
    fixed=m.items[ref+'_Head'].shape
    sweep=orient(block(-6.5,6.5,TIP,6.5,8.5,31.5),*b)
    def contact(delta):
        return intersection(fixed,shift(sweep,b[2]*delta))
    assert contact(0.)<1.e-6 and contact(1.4)>1.
    assert abs(INSERTION-45.25)<.001
    assert .5<=KEY_FACE-30.6<=3.
    assert TIP-2.5>1.4
    gap=sweep.distToShape(fixed)[0]
    print(ref,'tongue gap',mm(gap),'mm. Shift +1.4 ->',mm(contact(1.4)),'mm³')
    assert gap>1.1
    # Bounding prism of the installed rear shoulder and tool zone outside
    # the head. Reject even if a check at the fully seated position passes.
    if ref=='S90007':
        volume=block(b[0].x+32.25,69.9,2.,.7,81.5,32.)
    else:
        volume=block(-57.,69.9,67.6,-27.,76.,140.)
    for p in m.items.values():
        if p.role in ('transfer','lift','park'):
            continue
        assert intersection(volume,p.shape)<1e-6,(ref,p.ref)

def unloaded_board(m):
    a=board()
    for row in read(BOARD/'Terminals.csv'):
        if row['Side']!='B':
            continue
        y,z=(169.+float(row['Y_mm']),84.-float(row['X_mm']))
        assert y==172 and {'J9191':66.,'J9192':78.}[row['Ref']]==z
        probe=cyl(2.3,(0,y,z),2*X)
        target=cyl(2.3,(-.030,y,z),.029*X)
        assert any(intersection(target,s)>.12-1e-5 for s in a.Solids)
        assert intersection(m.items['Mask'].shape,probe)<1e-6
        assert m.items['Mask'].shape.distToShape(probe)[0]>.74
    # Ø6 at H1 cuts through the CLK_R_ISO trace at u6.8. This regression
    # catches a replacement support sized from the nominal courtyard.
    y,z=POSTS[0]
    shoulder=cyl(6.,(-2.5,y,z),.95*X)
    crossing=max(intersection(s,shoulder) for s in a.Solids)
    assert crossing>.010
    near=min(s.distToShape(m.items['Post1'].shape)[0] for s in a.Solids
             if bounds(s)[3]<-1.54 and bounds(s)[4]>176. and bounds(s)[5]>76.)
    print('H1 to front copper',mm(near),'mm. Ø6 ->',mm(crossing),'mm³')
    assert near>.59
    # A real counterexample to fitting keys by end position alone. The
    # abandoned Y190.5 rear bracket hits this board during actual withdrawal.
    blocked=block(-10.,184.,3.,4.,189.5,32.)
    crossing=max(intersection(s,blocked) for s in a.Solids)
    assert crossing>120
    print('Aft key shift +15 ->',mm(crossing),'mm³')

def verify(unit=None):
    unit=unit or populated()
    assert unit.check()==([],[])
    for pose in [True,False]:
        rail=station(pose)
        bad=list(unit.collisions(rail))
        if not pose:
            bad=[(a,b,v) for a,b,v in bad if unit.items[a].role!='park']
        assert not bad,bad
    for ref in FRAMES:
        slide(unit,ref)
    unloaded_board(unit)
    for p in unit.items.values():
        if p.group=='Fuse holders':
            continue
        clearance=cyl(24,FEC-102*Y,102*Y)
        assert intersection(clearance,p.shape)<1e-6,p.ref
    print('Adapter clear at nominal. All release gates remain on HOLD.')

if __name__=='__main__':
    verify()
