"""Common A3 review drawing primitives. All views dimensioned in mm."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.colors import HexColor as colour
from reportlab.lib.pagesizes import A3,landscape
from reportlab.lib.utils import simpleSplit
for face,suffix in [('D',''),('B','-Bold')]:
    pdfmetrics.registerFont(TTFont(face,'/usr/share/fonts/truetype/dejavu/DejaVuSans'+suffix+'.ttf'))
W,H=landscape(A3)
ink='#173649';teal='#007873';orange='#BF542A';pale='#E6F1F1';grey='#536B78';white='#FFFFFF'
class Drawing:
    def __init__(self,path,series):
        self.c=Canvas(str(path),pagesize=(W,H),invariant=1)
        self.c.setTitle(series+' / offline review')
        self.series=series
    def text(self,x,y,msg,size=12,col=ink,font='D',align='left'):
        self.c.setFillColor(colour(col));self.c.setFont(font,size)
        {'left':self.c.drawString,'mid':self.c.drawCentredString,'right':self.c.drawRightString}[align](x,y,msg)
    def rect(self,x,y,w,h,fill=None,line=ink,lw=1):
        self.c.setLineWidth(lw)
        if fill:self.c.setFillColor(colour(fill))
        if line:self.c.setStrokeColor(colour(line))
        self.c.rect(x,y,w,h,stroke=int(bool(line)),fill=int(bool(fill)))
    def dot(self,x,y,r,fill=white,edge=ink):
        self.c.setStrokeColor(colour(edge));self.c.setLineWidth(1.2);self.c.setFillColor(colour(fill))
        self.c.circle(x,y,r,stroke=1,fill=1)
    def line(self,x,y,X,Y,col=ink,width=1):
        self.c.setStrokeColor(colour(col));self.c.setLineWidth(width);self.c.line(x,y,X,Y)
    def dim(self,x,y,length,label,v=False):
        self.c.saveState();self.c.translate(x,y)
        if v:self.c.rotate(90)
        self.line(0,0,length,0,grey,.8)
        for a in [0,length]:self.line(a,-4,a,5,grey)
        self.text(length/2,6,label,11,ink,'B','mid')
        self.c.restoreState()
    def frame(self,title,id,caption='Mechanical design review   /   Zero electrical energy'):
        self.rect(0,H-13,W,13,teal,None)
        self.text(44,794,self.series+'     /     '+caption,12,teal,'B')
        self.text(44,744,title,28,ink,'B')
        self.text(W-44,746,id,20,teal,'B','right')
        self.line(44,724,W-44,724,ink,1)
        self.line(44,55,W-44,55,ink,1)
        self.text(44,31,'HOLD     /     No physical work or acceptance authorized',11,orange,'B')
        self.text(W-44,31,'Offline proposal     /     All dimensions in mm     /     Do not scale',11,grey,'D','right')
    def note(self,x,y,title,body,width=330):
        self.text(x,y,title,13,teal,'B')
        for i,line in enumerate(simpleSplit(body,'D',12,width)):
            self.text(x,y-24-i*18,line,12,ink)
    def end(self):
        self.c.showPage()
    def finish(self):
        self.c.save()
