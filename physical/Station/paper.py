"""Station drafting. Share low-level linework, text metrics and palette with Load."""
import csv,sys,json,gzip
from collections import defaultdict
from pathlib import Path

HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME.parent/'Load'))
from drawing import Book,INK,PETROL,DEEP,LINE,GREY,RED,RUST,MIST,SOFT,NOTE,WHITE,BLUE,length,val,mm,HexColor


def rows(name):
    with (HOME/(name+'.csv')).open(newline='') as f:return list(csv.DictReader(f))


def by(name,key):
    a=defaultdict(list)
    for q in rows(name):a[q[key]].append(q)
    return a


def getviews(path):
    with gzip.open(path,'rt',encoding='ascii') as f:
        data=json.load(f)
    assert set(data)=={q['Job'] for q in rows('Jobs')}|{q['ID'] for q in rows('Sheets')}
    return data


class Sheets(Book):
    def __init__(self,name,title,code,w=420,h=297):
        super().__init__(HOME/(name+'.pdf'),title,w=w,h=h,code=code,series=name)
    def heading(self,title,sub='',tag=''):
        assert not self.new,"Close prior sheet before drawing the next one"
        self.start()
        w,h=self.w,self.h
        self.text(14,h-12,'DISTRIBUTED  450     /     STATION     /     '+self.series.upper(),
                  8.5,'Bold',PETROL)
        self.text(14,h-22,title,19,'Bold',INK,limit=w-120)
        self.text(14,h-29,sub,9.5,'Plain',GREY,limit=w-30)
        self.text(w-14,h-12,self.code+'    /    '+str(self.num).zfill(2),9,'Mono',GREY,'right')
        self.text(w-14,h-22,tag,9,'Bold',RED,'right',limit=92)
        self.line(14,h-33,w-14,h-33,DEEP,.35)
        self.doc.bookmarkPage('p'+str(self.num))
        self.doc.addOutlineEntry(title,'p'+str(self.num),0,False)
    def wrap(self,x,y,w,s,size=9.2,gap=4.45,colour=INK,font='Plain',after=0):
        return self.paragraph(x,y,w,s,size,gap,font,colour)-after
    def note(self,x,y,s,colour=PETROL):
        self.text(x,y,s.upper(),8.4,'Bold',colour)
    def edge(self,g,x,y,scale,iso=False,thin=1.):
        for label in ([1,0] if iso else [3,2,1,0]):
            if not g[label]:continue
            width=([.225,.125,.115,.105][label])*(.82 if iso else thin)
            col=(DEEP if label==0 else PETROL) if iso else (INK,PETROL,LINE,LINE)[label]
            c=self.doc
            c.setDash([1.4,.72] if label>1 else [])
            p=c.beginPath()
            for line in g[label]:
                for i,(u,v) in enumerate(line):
                    (p.lineTo if i else p.moveTo)(x+u*scale,y+v*scale)
            c.drawPath(p,**self.paint(None,col,width))
        self.doc.setDash([])
    def view(self,g,x,y,w,h,iso=False):
        p,q=zip(*[r for edges in g[:2] for line in edges for r in line])
        scale=min(w/(max(p)-min(p)),h/(max(q)-min(q)))
        self.edge(g,x+.5*w-(max(p)+min(p))*.5*scale,
                  y+.5*h-(max(q)+min(q))*.5*scale,scale,iso)
        return scale
    def register(self,x,y,w,ref,name,qty):
        self.box(x,y,w,118,None,LINE,.21)
        self.box(x,y+106,w,12,SOFT)
        self.box(x,y+106,23,12,DEEP)
        self.text(x+11.5,y+110.6,ref,9.5,'Bold',WHITE,'center')
        self.text(x+27,y+110.3,name,11,'Bold',INK,limit=w-90)
        self.text(x+w-4,y+110.7,qty,8.2,'Bold',PETROL,'right',limit=63)
        self.doc.bookmarkHorizontalAbsolute(ref,(y+118)*mm)
        self.doc.addOutlineEntry(ref+'   '+name,ref,1,False)
    def photo(self,name,x,y,w,h):
        self.doc.drawImage(str(HOME/'Views'/(name+'.jpg')),x,y,w,h,
                           preserveAspectRatio=True,anchor='c')
