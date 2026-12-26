"""L3.2 compact use of Rev D H02–04. All dimensions in mm and provisional.

Nominal interface planes at X=0 and X=86. Profiles reserve mating space only.
The compact insert is a 90 x 64 fit assumption. Amphenol [31], pp. 6–8,
does not provide a panel drawing, a signed float range or controlled cavity views.
Do not derive a contact, tool, sealing, latch or cutout drawing from this proxy.
"""
from base import Assembly, Part, V
import syncfit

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
    syncfit.port(a,g,x,'J3801' if g=='Head' else 'J1802',-1,transit)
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
    syncfit.port(a,g,0,'J1803' if cap else 'J1801',1,transit)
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
