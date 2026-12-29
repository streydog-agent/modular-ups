"""Two removable loading slings. Millimetres, neutral formed paths.

Two folded volume equivalents sit in the stationary return pan.
These strips do not restrain the assembly when the lid is fitted.
"""
from datum import *
from tempfile import TemporaryDirectory

T=.20
R=.25
BED=1.70
CLOTH='coated insulating polyester web'
# Coordinates in the pan frame. Upper handles are transverse bars. Each
# tab can unfold to meet a hand as tension comes onto the lower legs.
WEB_1=tuple((x+126.*j,w) for j in range(3) for x,w in ((56.30,10.),(93.80,4.)))
WEB_2=((116.,10.),(304.,7.),(355.,8.),(377.,8.))
SETS=(('Stations',WEB_1,2.60,207.60,88.55,20.,167.,12.),
      ('Load',WEB_2,209.40,352.,88.85,235.,332.,8.))
ROW_GAUGE=(4.60,4.05,2.50,419.40,207.30,88.20)


def quarter(x,w,y,z,dy,dz):
    slug=ring(2.*(R+T),2.*R,V(x,y,z),w*X)
    return slug.common(block(x-.1,y,z,x+w+.1,y+dy,z+dz)).removeSplitter()


def loop(x,w,y0,y1,z,lo,hi):
    # Four true R.25 folds. Web dimension at mid-thickness, with no
    # separate overlap allowance at the ends under the two handle bars.
    x-=w/2.
    a,b=y0+R+T,y1-R
    c,d=BED+T+R,z-R
    bodies=[block(x,a,BED,x+w,b,BED+T),block(x,y0,c,x+w,y0+T,d),
            block(x,y1,c,x+w,y1+T,d),block(x,a,z,x+w,lo,z+T),
            block(x,hi,z,x+w,b,z+T)]
    for y,t in ((a,-1.),(b,1.)):
        bodies.extend([quarter(x,w,y,c,t,-1.),quarter(x,w,y,d,t,1.)])
    length=b-a+2.*(d-c)+lo-a+b-hi+2.*pi*(R+T/2.)
    s=union(*bodies)
    assert len(s.Solids)==1 and abs(s.Volume-w*T*length)<.0001
    return s,length


def articles():
    for k,positions,y0,y1,z,fy,ry,w in SETS:
        left,right=positions[0],positions[-1]
        for j,(centre,width) in enumerate(positions):
            s,length=loop(centre,width,y0,y1,z,fy+w,ry)
            yield k,str(j+1),s,width,length
        a,b=left[0]-left[1]/2.,right[0]+right[1]/2.
        for label,y in (('Front',fy),('Rear',ry)):
            yield k,label,block(a,y,z+T,b,y+w,z+2*T),w,b-a


@lru_cache(None)
def slings():
    m=Model('Slings','Loading • removable webbing')
    for owner,name,s,width,length in articles():
        sku='CK-Web-%g-%.2f'%(width,length)
        m.add('Lift'+owner+name,owner+' • loading web '+name,s,'538A94',
              CLOTH,'cut + bond',sku,note='Gauge only. Flat lap bond to handles. No rated lift.')
    return m


@lru_cache(None)
def folded():
    """Two compact roll gauges in the stationary return pan.

    Preserve the textile volume of each independent set. The outer
    racetrack is the checking limit, not an elastic folding simulation.
    """
    m=Model('Folded','Return • folded lift textiles')
    for j,tag in enumerate(('Stations','Load')):
        v=sum(p.shape.Volume for p in slings().items.values() if tag in p.ref)
        outer=roundrect(0.,0.,0.,56.,18.,12.,7.)
        perimeter=2.*(56.+18.-28.)+14.*pi
        t=(perimeter-sqrt(perimeter**2-4.*pi*v/12.))/(2.*pi)
        assert 0.<t<7.
        ring=bore(outer,roundrect(t,t,-1.,56.-2.*t,18.-2.*t,14.,7.-t))
        assert abs(ring.Volume-v)<.001
        pose=Frame(V(13.,323.+18.*j,BED),X,Z,-Y)
        m.add('Folded'+tag,'Empty • '+tag+' webbing',pose.apply(ring),'538A94',
              CLOTH,'stow','INCLUDED',note='Volume equivalent. Part of Slings. Do not order twice.')
    return m


def screen(directory):
    from gauge import frame_box,stations,contained
    from transit import check,solids
    from pan import bowl,shelf
    body=bowl().merge(shelf(),prefix='T_')
    idx=solids(body)
    assert contained(stations(),ROW_GAUGE)
    occupied=(block(*ROW_GAUGE),block(*frame_box(LOAD,RESERVE)))
    assert folded().check()==([],[]) and not folded().strict()
    assert not list(folded().collisions(body))
    m=slings()
    assert m.check()==([],[]) and not m.strict()
    with (directory/'Lift.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['Service','Piece','Width_mm','Thickness_mm','Cut_mm',
                         'X0','Y0','Z0','X1','Y1','Z1','Status'])
        for tag,part,s,width,length in articles():
            assert not check(tag+part,s,body,idx)
            assert not any(intersection(s,v)>.0001 for v in occupied),(tag,part)
            writer.writerow([tag,part,width,T,round(length,4),*dim(s),'HOLD'])
    # Worst of one U taking the whole group in vertical lift with no
    # sharing. Use 2 g only as a sensitivity. Hot seams and fold proof open.
    for load,w,bar in ((1.90,4.,12.),(5.70,4.,12.),(4.25,7.,8.)):
        force=2.*9.81*load/2.
        print('Single web leg N, strip MPa, bonded lap mean MPa',round(force,3),
              round(force/(w*T),3),round(force/(bar*w),3))
    print('Formed webs clear both reserved payloads, retainer lands, tools and tray.')


if __name__=='__main__':
    if '--write' in sys.argv:
        screen(HERE)
    else:
        with TemporaryDirectory() as d:
            screen(Path(d))
            assert (Path(d)/'Lift.csv').read_bytes()==(HERE/'Lift.csv').read_bytes()
