"""Proposed captive textile lift paths. Conservative rectangular reservations."""
from datum import *
from gauge import frame_box
from transit import check,solids
from pan import bowl,shelf
from tempfile import TemporaryDirectory


def envelopes():
    # Five bounding solids per loop. The web is 0.20 nominal with a
    # second 0.20 reserved at the transverse hand strips. Stitching and
    # corner guides are pending first articles of the housings.
    tests=(
      ('Stations',[(79.30,12.),(205.30,12.),(331.30,12.)],2.60,207.60,88.55,20.,167.,12.),
      ('Load',[(22.,12.),(102.,11.),(304.,7.),(363.,12.)],209.40,352.,88.85,212.,329.,8.),
    )
    for k,positions,y0,y1,z,fy,ry,w in tests:
        left,right=positions[0],positions[-1]
        for j,(centre,width) in enumerate(positions):
            a,b=centre-width/2.,centre+width/2.
            tag=k+str(j+1)
            yield tag,'Sole',(a,y0,1.70,b,y1+.20,1.90)
            yield tag,'Front',(a,y0,1.90,b,y0+.20,z)
            yield tag,'Rear',(a,y1,1.90,b,y1+.20,z)
            yield tag,'FrontFold',(a,y0,z,b,fy+w,z+.20)
            yield tag,'RearFold',(a,ry,z,b,y1+.20,z+.20)
        for label,y in (('FrontBar',fy),('RearBar',ry)):
            yield k,label,(left[0]-left[1]/2.,y,z+.20,right[0]+right[1]/2.,y+w,z+.40)


def screen(directory):
    body=bowl().merge(shelf(),prefix='T_')
    idx=solids(body)
    occupied=[(4.60,4.05,2.50,419.40,207.30,88.20),frame_box(LOAD,RESERVE)]
    model=Model('Trial')
    with (directory/'Lift.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['Service','Section','X0','Y0','Z0','X1','Y1','Z1','Status'])
        for tag,part,b in envelopes():
            assert not any(positive_overlap(b,r) for r in occupied),(tag,part)
            s=block(*b)
            assert not check(tag+part,s,body,idx)
            model.add(tag+part,part,s)
            writer.writerow([tag,part,*[round(v,4) for v in b],'RESERVED'])
    assert model.check()==([],[])
    print('Static clearance only. Actual folds, lifting path and tests pending.')


if __name__=='__main__':
    if '--write' in sys.argv:
        screen(HERE)
    else:
        with TemporaryDirectory() as d:
            screen(Path(d))
            assert (Path(d)/'Lift.csv').read_bytes()==(HERE/'Lift.csv').read_bytes()
