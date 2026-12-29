"""Compact and replay the negotiated signal routes in local KiCad coordinates."""
from collections import defaultdict
import csv
from pathlib import Path
from substrate import F,B,I,point,k


LAYERS={'F.Cu':F,'B.Cu':B,'In3.Cu':I}
HEADER=('Net','Layer','Width_mm','Drill_mm','Points_uv_mm')


def fmt(x):
    return f'{x:.6f}'.rstrip('0').rstrip('.')


def poly(points):
    return '|'.join(f'{fmt(x)} {fmt(y)}' for x,y in points)


def persist(folder,path):
    """Capture subsequent edits as ordinary vertices, independent of solver ids."""
    folder=Path(folder)
    names={}
    for entry in (folder/'route.nets').read_text().splitlines():
        n,net=entry.split()
        names[int(n)]=net
    rows=[]
    for entry in (folder/'route.out').read_text().splitlines():
        typ,n,lay,x,y,u,v,w=entry.split()
        label=names[int(n)]
        width=fmt(float(w))
        a,b=(float(x),float(y)),(float(u),float(v))
        if typ=='V':
            rows.append((label,'Via',width,'0.25',[a]))
            continue
        assert typ=='T'
        layer=tuple(LAYERS)[int(lay)]
        key=label,layer,width,''
        if rows and rows[-1][:4]==key and rows[-1][-1][-1]==a:
            rows[-1][-1].append(b)
        else:
            rows.append((*key,[a,b]))
    write(rows,path)


def write(rows,path):
    with Path(path).open('w',newline='') as stream:
        data=csv.writer(stream,lineterminator='\n')
        data.writerow(HEADER)
        for net,layer,width,hole,pts in rows:
            data.writerow([net,layer,width,hole,poly(pts)])


def load(path):
    rows=[]
    with Path(path).open(newline='') as stream:
        data=csv.reader(stream)
        assert tuple(next(data))==HEADER
        for label,layer,width,drill,text in data:
            pts=[tuple(map(float,s.split(' '))) for s in text.split('|')]
            rows.append((label,layer,width,drill,pts))
    return rows


def install(board,rows):
    for label,layer,width,drill,pts in rows:
        net=label.rsplit('/',1)[-1]
        assert board.name(net)==label
        d=float(width)
        if layer=='Via':
            assert len(pts)==1
            board.via(net,*pts[0],d,float(drill))
        else:
            assert not drill and len(pts)>1
            board.trace(net,LAYERS[layer],d,*pts)
