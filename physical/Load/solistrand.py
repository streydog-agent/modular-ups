"""Stranded copper terminals. Stock dimensions from TE 130191 A3 and 33457 G4.
The smooth barrel gauge does not model serrations, upset or tin displacement.
Local X goes from the stud towards the jacket. Local Z is out of the pad.
"""
from loadkit import *

OD=9.525
AXIS=2.870
END=14.605
BORE=3.277
STRIP=7.05
RELIEF=.10
CRIMP=6.76
CODES={'M5':('130191',5.258,.990,'A3'),'No10':('33457',5.004,.991,'G4')}
TOOL='TE 49935 · 12–10, one closure per barrel, 408-1542 U'

def spun(ref):
    code,hole,t,rev=CODES[ref]
    base=cyl(OD,O,t*Z)
    # The web terminates below the first axial serrations. Use the barrel
    # and ring at full radial occupancy in the attachment check.
    q=END-CRIMP
    strap=block(0,-2.66,0,q+.16,2.66,t)
    heel=block(q-.74,-1.65,0,q+.11,1.65,1.06)
    pipe=cyl(2*AXIS,(q,0,AXIS),CRIMP*X)
    foot=union(base,strap,heel,pipe)
    return bore(foot,cyl(hole,-.1*Z,(t+.2)*Z),
                cyl(BORE,(q-.2,0,AXIS),(CRIMP+.3)*X))

def terminal(m,key,kind,point,tangent,normal):
    code,hole,t,rev=CODES[kind]
    assert abs(tangent.dot(normal))<1e-8
    a=orient(spun(kind),point,tangent,normal.cross(tangent),normal)
    m.add(key,kind+' closed ring · 12–10 AWG stranded',a,TIN,'tin-plated Cu',
          PURCHASE,code,origin='TE C-'+code+' rev '+rev,
          note=TOOL+'. Confirm actual strand, tool, grip and pull.')
    return V(point)+AXIS*normal+(END+RELIEF)*tangent

if __name__=='__main__':
    for k in CODES:
        a=spun(k)
        print(k,vec(bounds(a)),a.Volume)
        assert len(a.Solids)==1
        a.check(True)
