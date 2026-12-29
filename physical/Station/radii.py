"""Circular cable paths with analytically placed torus seams, in mm.

Bend(point, tangent, jacket_od, tag).line(mm) advances without changing slope.
toward(side, R, degrees) turns toward a unit normal vector. shift(side, R, d)
makes two equal tangent arcs. finish(model) validates, registers the one-solid
sweep and returns the segment table. This is an exclusion unless the harness
writer registers the resulting shape separately as populated wire.
"""
from math import degrees,acos,pi
from solid import *


class Bend:
    """C1 circular bends between true cylindrical tangents in 3D."""
    def __init__(self,p,t,d,ref):
        self.p=V(p)
        self.t=V(t).normalize()
        self.d=d
        self.tag=ref
        self.shapes=[]
        self.length=0.
        self.rows=[]
        self.row('Start',0.,0.)
    def row(self,op,r,a):
        self.rows.append((self.tag,op,r,round(a,6),
                          *[round(k,6) for k in (*self.p,*self.t)],round(self.length,5)))
    def line(self,length):
        assert length>1.e-6,length
        self.shapes.append(cyl(self.d,self.p,self.t*length))
        self.p=self.p+length*self.t
        self.length+=length
        self.row('Straight',0.,0.)
    def toward(self,side,r,angle):
        assert abs(side.Length-1.)<1.e-6 and r>self.d*.5 and 0.<angle<360.
        assert abs(self.t.dot(side))<1.e-5
        n=self.t.cross(side).normalize()
        axis=self.p+r*side
        # Build the inner and outer radii around a known torus seam.
        # Arbitrarily oriented revolved circles may create coincident
        # vertices at tangency and defeat the OCC common-volume test.
        arc=Part.makeTorus(r,self.d*.5,O,Z,0.,360.,angle)
        self.shapes.append(orient(arc,axis,-side,self.t,n))
        rotation=App.Rotation(n,angle)
        self.t=rotation.multVec(self.t)
        self.p=axis+rotation.multVec(self.p-axis)
        self.length+=r*radians(angle)
        self.row('Bend',r,angle)
    def shift(self,side,r,offset):
        initial=self.t
        a=degrees(acos(1.-offset/(2*r)))
        self.toward(side,r,a)
        self.toward((initial-self.t*cos(radians(a))).normalize(),r,a)
        assert (initial-self.t).Length<1.e-5
    def finish(self,m):
        shape=union(*self.shapes)
        assert len(shape.Solids)==1 and abs(shape.Volume-pi*(self.d/2)**2*self.length)<.001
        shape.check(True)
        m.add(self.tag,self.tag+' • Ø'+str(self.d)+' bend allowance',shape,AMBER,
              'air','reservation',role='exclusion')
        return self.rows


def regression():
    """S9400.22 adverse outward wire turn and right wall at X122.5."""
    t=radians(10.)
    v=V(0.,sin(t),-cos(t))
    path=Bend(V(114.30,74.98,43.50)+1.70*v,v,1.4,'Interference')
    path.toward(X,7.,90.)
    path.line(1.50)
    m=Model('Wall')
    path.finish(m)
    metal=block(122.5,66.,20.,123.7,125.,47.9)
    rod=m.items['Interference'].shape
    expected=pi*.7**2*.30
    common=intersection(rod,metal)
    assert abs(common-expected)<1.e-6,(common,expected)
    assert abs(rod.Volume-rod.cut(metal).Volume-expected)<1.e-6
    print('Wall incursion • rejected',round(common,7),'mm³')
    return common


if __name__=='__main__':
    regression()
