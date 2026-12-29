"""ReportLab linework for the load production and review books. Paper mm."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from math import cos,sin,radians,atan2,degrees,hypot
from collections import defaultdict
import csv

HERE=Path(__file__).resolve().parent
for name,file in [('Plain','noto/NotoSans-Regular'),('Bold','noto/NotoSans-Bold'),
                  ('Mono','dejavu/DejaVuSansMono')]:
    pdfmetrics.registerFont(TTFont(name,'/usr/share/fonts/truetype/'+file+'.ttf'))
INK='#152D40'
PETROL='#006D6D'
DEEP='#113A4F'
LINE='#A8BBC4'
GREY='#4B6776'
RED='#A63324'
RUST='#AC562C'
MIST='#E9F1F3'
SOFT='#EEF7F6'
NOTE='#FCF0DE'
WHITE='#FFFFFF'
BLACK='#13272F'
BLUE='#255C89'

def rows(name):
    with (HERE/name).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))

def by(name,key='Part'):
    result=defaultdict(list)
    for p in rows(name):result[p[key]].append(p)
    return result

def val(q,d=3):
    return f'{float(q):.{d}f}'.rstrip('0').rstrip('.') or '0'

def length(s,size,font):
    return pdfmetrics.stringWidth(str(s),font,size)/mm

class Book:
    def __init__(self,path,title,w=420.,h=297.,code='LD',series='Review'):
        self.w,self.h,self.num,self.code,self.series=w,h,0,code,series
        self.doc=c=canvas.Canvas(str(HERE/path),pagesize=(w*mm,h*mm),pageCompression=1,invariant=1)
        c.setAuthor('Distributed 450  /  Mechanical design')
        c.setTitle(title)
        c.setSubject('Offline geometry review. HOLD.')
        self.title=title
        self.new=False
    def start(self):
        self.num+=1
        self.doc.scale(mm,mm)
        self.doc.setLineCap(1)
        self.doc.setLineJoin(1)
        self.new=True
    def heading(self,title,sub='',tag=''):
        self.start()
        w,h=self.w,self.h
        txt=self.text
        txt(14,h-12,'DISTRIBUTED  450     /     LOAD END     /     '+self.series.upper(),8.5,'Bold',PETROL)
        txt(14,h-22,title,19,'Bold',INK)
        if sub:txt(14,h-29,sub,9.5,'Plain',GREY,limit=w-30)
        txt(w-14,h-12,self.code+'    /    '+str(self.num).zfill(2),9,'Mono',GREY,'right')
        txt(w-14,h-22,tag,9,'Bold',RED,'right')
        self.line(14,h-33,w-14,h-33,DEEP,.35)
        self.doc.bookmarkPage('p'+str(self.num))
        self.doc.addOutlineEntry(title,'p'+str(self.num),0,False)
    def end(self,note='Dimensions in mm   /   Do not scale   /   Profile authority in DXF and STEP'):
        self.line(14,12,self.w-14,12,LINE,.22)
        self.text(14,7,'HOLD   /   UNPOWERED REVIEW ONLY',8,'Bold',RED)
        self.text(self.w-14,7,note,8,'Plain',GREY,'right',limit=self.w-94)
        self.doc.showPage()
        self.new=False
    def close(self):
        if self.new:self.end()
        self.doc.save()
        print('Saved',self.title,self.num,'sheets')
    def text(self,x,y,s,size=9,font='Plain',colour=INK,align='left',rotation=0,limit=None):
        if s is None:return
        s=str(s)
        unsupported=[q for q in s if ord(q) not in pdfmetrics.getFont(font).face.charWidths]
        assert not unsupported,(self.num,font,unsupported,s)
        if limit and length(s,size,font)>limit:
            raise ValueError('text overflow',self.num,round(length(s,size,font),1),limit,s)
        c=self.doc
        c.saveState()
        c.setFillColor(HexColor(colour))
        c.translate(x,y)
        c.rotate(rotation)
        c.setFont(font,size/mm)
        show={'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[align]
        show(0,0,s)
        c.restoreState()
    def paragraph(self,x,y,w,s,size=9.5,gap=4.65,font='Plain',colour=INK):
        line=''
        for word in s.split():
            test=(line+' '+word).strip()
            if length(test,size,font)>w:
                assert line,word
                self.text(x,y,line,size,font,colour)
                line=word
                y-=gap
            else:line=test
        self.text(x,y,line,size,font,colour)
        return y-gap
    def line(self,x,y,a,b,col=INK,width=.25,dash=None):
        c=self.doc
        c.setStrokeColor(HexColor(col))
        c.setLineWidth(width)
        if dash:c.setDash(dash)
        c.line(x,y,a,b)
        if dash:c.setDash()
    def paint(self,colour=None,line=None,pen=.18):
        c=self.doc
        if colour:c.setFillColor(HexColor(colour))
        if line:c.setStrokeColor(HexColor(line))
        c.setLineWidth(pen)
        return dict(stroke=bool(line),fill=bool(colour))
    def box(self,x,y,w,h,colour=None,line=None,pen=.18,r=0):
        kw=self.paint(colour,line,pen)
        if r:self.doc.roundRect(x,y,w,h,r,**kw)
        else:self.doc.rect(x,y,w,h,**kw)
    def circle(self,x,y,r,colour=None,line=None,pen=.18,dash=None):
        if dash:self.doc.setDash(dash)
        self.doc.circle(x,y,r,**self.paint(colour,line,pen))
        if dash:self.doc.setDash()
    def arrow(self,x,y,angle,d=1.9,colour=PETROL):
        c=self.doc
        c.saveState()
        c.translate(x,y)
        c.rotate(angle)
        p=c.beginPath()
        p.moveTo(0.,0.)
        p.lineTo(d,d*.20)
        p.lineTo(d,-d*.20)
        p.close()
        c.drawPath(p,**self.paint(colour))
        c.restoreState()
    def dim(self,x,y,x1,y1,t,datum,vertical=False,size=8.6,ink=PETROL):
        # x,y to x1,y1 at displacement datum. Only axis-aligned.
        if vertical:
            if y>y1:y,y1=y1,y
            a=.95 if datum>x else -.95
            for v in [y,y1]:self.line(x+a*.55,v,datum+a,v,ink,.13)
            self.line(datum,y,datum,y1,ink,.16)
            self.arrow(datum,y,90,min((y1-y)*.19,1.85),ink)
            self.arrow(datum,y1,270,min((y1-y)*.19,1.85),ink)
            self.text(datum-1.,(y+y1)*.5,t,size,'Mono',ink,'center',90)
        else:
            if x>x1:x,x1=x1,x
            a=.95 if datum>y else -.95
            for u in [x,x1]:self.line(u,y+a*.55,u,datum+a,ink,.13)
            self.line(x,datum,x1,datum,ink,.16)
            self.arrow(x,datum,0,min((x1-x)*.19,1.85),ink)
            self.arrow(x1,datum,180,min((x1-x)*.19,1.85),ink)
            self.text((x+x1)*.5,datum+1.,t,size,'Mono',ink,'center')
    def cross(self,x,y,r=1.8,col=PETROL):
        self.line(x-r,y,x+r,y,col,.12)
        self.line(x,y-r,x,y+r,col,.12)
    def tag(self,x,y,name,colour=PETROL,d=3.,size=8):
        self.circle(x,y,d,colour)
        self.text(x,y-size*.12,name,size,'Bold',WHITE,'center')
    def photo(self,name,x,y,w,h):
        self.doc.drawImage(str(HERE/'Views'/name),x,y,w,h,preserveAspectRatio=True,anchor='c')
