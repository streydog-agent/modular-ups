"""L3.1 compact use of Rev D H02–04. All dimensions in mm and provisional.

Nominal interface planes at X=0 and X=86. Profiles reserve mating space only.
The compact insert is a 90 x 64 fit assumption. Amphenol [31], pp. 6–8,
does not provide a panel drawing, a signed float range or controlled cavity views.
Do not derive a contact, tool, sealing, latch or cutout drawing from this proxy.
"""
from base import Assembly, Part, V

PITCH=86
GUIDES=((23,79,4.2),(151,28,3.4))
X=V(1,0,0)

def _rounded(x,y,z,w,d,h,r,axis='x'):
    s=Part.makeBox(w,d,h,V(x,y,z))
    if not r:return s
    edges=[e for e in s.Edges if (e.BoundBox.XLength>=w-.001 if axis=='x'
                                 else e.BoundBox.ZLength>=h-.001)]
    return s.makeFillet(r,edges)

def _plate(a,g,n,c,x,y,z,w,d,h,r=2):
    return a.add(g,n,c,_rounded(x,y,z,w,d,h,r))

def _rim(a,g,n,c,x,w,d,h,t,r=5):
    outer=_rounded(x,87-d/2,54-h/2,w,d,h,r)
    inner=_rounded(x-1,87-d/2+t,54-h/2+t,w+2,d-2*t,h-2*t,max(.6,r-t))
    return a.add(g,n,c,outer.cut(inner))

def _stops(a,g,x):
    parts=[_rounded(x,y,z,4,7,7,1.4) for y in (11,156) for z in (16,85)]
    a.add(g,'Four insulating hard stops','trim',Part.Compound(parts))

def _downstream(a,g,x,tag,transit=False):
    # B, with projected guide tips. The fixed A sleeve receives these first.
    b=a.box
    _stops(a,g,x-4)
    _rim(a,g,tag+' | Seal carrier','case',x-4,3,104,78,5)
    _rim(a,g,tag+' | Replaceable seal / compressed 2','seal',x-1,2,102,76,3.5)
    if not transit:
        _plate(a,g,tag+' | Floating mount reserve','dark',x-4,42,22,2,90,64,5)
        _rim(a,g,tag+' | Insulating receiver shroud','ink',x-2,2,68,48,1.75,5)
        # Inert face, with a recessed field. No modeled pins or pin coordinates.
        _plate(a,g,tag+' | Mating envelope only','trim',x-2,56,34,.23,62,40,3)
        for y in (48,126):
            a.cyl(g,'Floating attachment zone / hold','metal',x-2,y,54,2.8,.8,'x')
    else:
        _plate(a,g,'Plain nonconducting blank','ink',x-4,42,22,1.5,90,64,5)
    for y,z,r in GUIDES:
        a.cyl(g,'Guide shoulder','metal',x-4,y,z,r+2,3.65,'x')
        # The straight pilot land constrains residual offset before the
        # insulating nose arrives. The tip can accept a larger initial offset.
        shank=Part.makeCylinder(r,2.1,V(x-.35,y,z),X)
        tip=Part.makeCone(r,r-1.8,1.5,V(x+1.75,y,z),X)
        a.add(g,'Asymmetric locating taper','metal',shank.fuse(tip))
    for rear in (False,True):
        # Low profile bar is shown clear of the receiver in the parked state.
        # Activation, cam, redundant contacts and key retention remain on hold.
        w=7 if transit else 15
        b(g,'Captive latch block','case',x-4-w,167 if rear else 2.5,53,w,4.5,14,1)
        b(g,'Drawbar / parked','metal',x-2-w,171.5 if rear else 1,56,w+9.5,1.5,8,.5)
        a.cyl(g,'Lock and dual feedback provision','orange',x-6 if transit else x-11,
              173 if rear else .25,60,2.55,.75,'y')

def right(a,g):
    """Supervisor J106. The caller provides the wall at X=-4 and a rear keepout."""
    _downstream(a,g,0,'J106')

def _upstream(a,g,tag,cap=False,transit=False):
    _stops(a,g,0)
    _rim(a,g,tag+' | Flat seal land','case',1,3,104,78,5)
    for y,z,r in GUIDES:
        sleeve=Part.makeCylinder(r+2.25,4,V(0,y,z),X)
        bore=Part.makeCylinder(r+.3,6,V(-1,y,z),X)
        a.add(g,'Dry guide socket','trim',sleeve.cut(bore))
    for rear in (False,True):
        # Set the latch block inboard, leaving 1.8 mm to each parked bar.
        # The receiver needs a separate clamp stroke after seating.
        a.box(g,'Opposed latch receiver','trim',4,167 if rear else 4.3,53,5,2.7,14,.6)
    if not transit:
        _plate(a,g,tag+' | Fixed flange study','case',2,42,22,2,90,64,5)
        _rim(a,g,tag+' | Insulating plug nose','dark',-1.5,3.5,61,41,2,3.2)
        _plate(a,g,tag+(' | Blind power wells' if cap else ' | Unmapped plug envelope'),
               'ink',-.7,59,36,2.7,56,36,1.2)
        for y in (48,126):a.cyl(g,'Fixed attachment zone / hold','metal',1,y,54,2.8,1,'x')
    else:
        _plate(a,g,'Transport cover / no end codes','dark',1.5,42,22,2.5,90,64,4)

def cover_a(a):
    """Plain transit cover on a free A face. Local x = −12 .. 0 plus mating features."""
    g='CoverA'
    _downstream(a,g,0,'Plain closure',True)
    _plate(a,g,'Cold transit guard / A','case',-12,7,10,8,160,88,6)
    _plate(a,g,'Storage stripe','orange',-12,28,98,8,118,1,.4)

def cover_b(a):
    """Insulating transit cover on B. No DOCK, HEALTH or CAN termination."""
    g='CoverB'
    _upstream(a,g,'Plain closure',transit=True)
    _plate(a,g,'Cold transit guard / B','case',4,7,10,8,160,88,6)
    _plate(a,g,'Storage stripe','orange',4,28,98,8,118,1,.4)

def tail(a):
    """H04 with a passive termination allowance. No bus takeoff."""
    g='Tail';b=a.box
    _upstream(a,g,'J107',cap=True)
    outer=_rounded(4,7,6,20,160,96,6)
    inner=_rounded(6,10,9,19,154,90,4)
    a.add(g,'H04 | Keyed cap shell','case',outer.cut(inner))
    _plate(a,g,'H04 | Insulated outer lid','trim',24,9,8,2,156,92,5)
    _plate(a,g,'H04 | Passive code carrier','pcb',6,60,36,1.6,54,36)
    for z,code in ((40,'CAN 120R'),(50,'HEALTH 2k20'),(60,'DOCK 3k32')):
        b(g,'Passive '+code+' / allocation','dark',7.6,70,z,5,34,5,.9)
    for y in (24,126):b(g,'Cap support skid','dark',7,y,0,14,24,6,1)
    b(g,'Terminal stripe','orange',8,18,102,11,138,.7,.25)

def _routing(a,g):
    # 90 × 64 rear reserves for both shells. The axial entry budget is a hold,
    # covering only the two local insert backs. Nominal through bay is 30 mm.
    _plate(a,g,'J105A | Termination keepout','dark',6,42,22,22,90,64,4)
    _plate(a,g,'J105B | Float and termination keepout','dark',58,42,22,22,90,64,4)
    for y,tag,col in [(56,'P1','red'),(71,'P2','dark'),(86,'P3','orange'),(101,'P4','blue')]:
        for x in (28,49):a.cyl(g,tag+' through lead reserve',col,x,y,54,5,9,'x')
        a.box(g,tag+' | H02 protected tee / hold','trim',37,y-6,46,12,12,16,.8)
        a.box(g,tag+(' | Protected branch' if tag in ('P1','P3') else ' | Return branch'),
              'gold' if tag in ('P1','P3') else 'case',38,y-5,33,10,10,13,.55)
        if tag in ('P1','P2'):
            for x,ref in ((28,1101),(54,1103)):
                rid='RT'+str(ref+(tag=='P2'))
                a.box(g,rid+' | '+tag+' insulated crimp sensor','seal',x,y-2,59,4,4,2,.4)
    a.cyl(g,'CAN, RUN, HEALTH and DOCK bundle','signal',28,117,54,5.5,30,'x')
    # Outline allowances only. The high-current through conductors are above
    # and physically separate from the board envelope.
    a.box(g,'M01 | Local board envelope','pcb',8,17,14,70,144,1.6,.4)
    a.box(g,'Metrology | Insulating card carrier','trim',9,18,15.6,32,22,3,.45)
    for name,y in (('M02P',20),('M02N',27.5),('M03',35)):
        # Separate PCB and component volumes. Isolation slots and package
        # clearances still require placement and a stack-up study.
        a.box(g,name+' | Daughtercard','pcb',9,y,18.6,32,1.2,62)
        a.box(g,name+' | Low profile keepout','dark',9,y-1.5,18.6,32,1.5,62)
        a.box(g,name+' | Component keepout','blue',9,y+1.2,18.6,32,3.5 if name=='M03' else 3.8,62)
    a.box(g,'M04 and M08 | cutout study','case',43,18,15.6,34,22,74,1)
    a.box(g,'M05 | stage to top spreader study','trim',9,134,15.6,68,27,81.4,1)
    a.box(g,'M06 and M07 | safety and logic study','pcb',9,44,88,68,86,6,.7)

def _master():
    a=Assembly();g='Master';b=a.box;c=a.cyl
    _upstream(a,g,'J105A')
    _downstream(a,g,PITCH,'J105B')
    a.add(g,'Isolated floor','case',_rounded(4,7,5,78,160,4,3,'z'))
    pads=[_rounded(x,y,0,18,24,5,3,'z') for x in (10,58) for y in (18,132)]
    a.add(g,'Four independent case feet','ink',Part.Compound(pads))
    for x in (4,80):
        wall=Part.makeBox(2,148,88,V(x,15,9))
        cutout=_rounded(x-1,41,21,4,92,66,5)
        a.add(g,'Sidewall / 92 x 66 service aperture','trim',wall.cut(cutout))
        # Extract this cassette and seal outboard before withdrawing the
        # terminated insert. The wall clears a 90 x 64 R4 section by 1 mm.
        plug=_rounded(x,41.25,21.25,2,91.5,65.5,4.75)
        a.add(g,'Detachable bulkhead reserve','dark',plug)
        seal=_rounded(x,41,21,2,92,66,5).cut(plug)
        a.add(g,'Service seal / compression open','seal',seal)
    b(g,'Rear shield','case',4,163,9,78,4,88,.9)
    a.add(g,'Finned top spreader','shell',_rounded(4,7,97,78,160,5,3,'z'))
    fins=[]
    for i in range(9):
        fin=Part.makeBox(2.4,92,10,V(11+7.75*i,68,102))
        fins.append(fin.makeFillet(.85,fin.Edges))
    a.add(g,'Passive ribs / thermal qualification open','trim',Part.Compound(fins))
    a.add(g,'Identification field','dark',_rounded(13,22,102,60,37,1,4,'z'))
    a.add(g,'Channel accent','blue',_rounded(15,25,103,4,30,.6,1.5,'z'))
    b(g,'Field face','shell',4,7,9,78,8,88,2.2)
    b(g,'Telemetry recess','dark',12,5,70,62,2,25,.85)
    for j,t in enumerate(['EMPTY','ON','WAIT','REMOVE','FAULT']):
        c(g,t+' | dark lens','seal' if j==0 else 'trim',22+j*10.5,4.3,76,1.5,.7,'y')
    b(g,'Port mounting escutcheon','case',19,3,30,48,4,39,1.6)
    b(g,'Guarded force and sense interface','ink',24,0,32,38,3,36,1.4)
    for j,x in enumerate((14,72)):
        c(g,'Access lock boss','trim',x,4,46,4.7,3,'y')
        c(g,'Arm key / local proof','orange' if not j else 'metal',x,2,46,3,2,'y')
    b(g,'Captive retainer','case',16,4,14,54,3,10,1.3)
    b(g,'Latch witness','orange',31,2,16,24,2,6,.8)
    _routing(a,g)
    return a.items

_template=None
def source(a,i):
    """One copy of the same solid definition, with independent placement."""
    global _template
    if _template is None:_template=_master()
    for _,n,c,s in _template:a.add('Source'+str(i),n,c,s.copy())
