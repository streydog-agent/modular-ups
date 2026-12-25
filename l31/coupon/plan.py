"""Generate the dimensioned plan from the checked FreeCAD inventories."""
import csv
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

root=Path(__file__).resolve().parent
mpl.rcParams['svg.fonttype']='none'
ink='#132F42'; teal='#006D70'; pale='#CEE9E6';light='#EFF4F5';white='#FFFFFF'
orange='#E78830';gray='#9DB2B8';line='#57717C'
fig=plt.figure(figsize=(14.6,9.0),facecolor=white)
ax=fig.add_axes([0,0,1,1],aspect='equal',xlim=(0,600),ylim=(0,370))
ax.axis('off')
def text(x,y,s,size=10,c=ink,bold=False,align='left',rot=0):
    ax.text(x,y,s,fontsize=size,ha=align,va='center',fontweight='bold' if bold else 'normal',color=c,rotation=rot)
def box(x,y,w,h,col,edge=None,lw=.8):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=col,edgecolor=edge,linewidth=lw))
def dim(xa,ya,xb,yb,msg):
    ax.annotate('',xy=(xa,ya),xytext=(xb,yb),arrowprops=dict(arrowstyle='<->',lw=.8,color=ink,shrinkA=0,shrinkB=0))
    if xa==xb:text(xa-5,(ya+yb)/2,msg,9,align='center',rot=90)
    else:text((xa+xb)/2,ya+5,msg,9,align='center')
def read(name):
    with (root/(name+'_inventory.csv')).open() as fp:
        return [(g,n,*map(float,(x0,y0,x1,y1))) for g,n,x0,y0,z0,x1,y1,z1 in list(csv.reader(fp))[1:]]
def draw(rows,ox,oy,key,col,edge=None):
    hits=[(a,b,c,d) for g,n,a,b,c,d in rows if key in n]
    assert hits,key
    for a,b,c,d in hits:box(a+ox,b+oy,c-a,d-b,col,edge)
box(0,328,600,42,ink)
text(19,352,'L3.1   /   Inert dock inspection and contingency carrier',18,white,True)
text(20,337,'PLAN VIEWS     /     DIMENSIONS IN mm     /     ENVELOPES FROM FREECAD     /     NO FABRICATION RELEASE',9,pale,True)
rows=read('DockCoupon');ox=96;oy=105
text(40,312,'01    TWO-MODULE COUPON',11,teal,True)
dim(40,69,372,69,'332 overall')
dim(32,81,32,299,'218 overall')
draw(rows,ox,oy,'Datum bed',light,gray)
draw(rows,ox,oy,'Datum rule',ink)
for x in range(-45,261,5):box(ox+x-.2,oy-18,.4,10 if x%10==0 else 6,white)
draw(rows,ox,oy,'Seated datum',orange)
for name,col in [('A cover support',gray),('Parked B cradle',teal),('Cold transit guard',teal),('Finned top spreader',pale),('Keyed cap shell',gray),('Terminal stripe',orange),('Drawbar',ink),('Guarded force',teal)]:
    draw(rows,ox,oy,name,col,ink if name in ('Finned top spreader','Cold transit guard') else None)
for id,x in enumerate((ox,ox+86),1):
    for j in range(9):box(x+11+j*7.75,oy+68,2.4,92,line)
    box(x+13,oy+22,60,37,ink)
    text(x+43,oy+41,'J105   /   0'+str(id),10,white,True,'center')
    dim(x,oy+177,x+86,oy+177,'86 pitch')
    for x0 in [x,x+86]:ax.plot([x0,x0],[oy-6,oy+175],color=teal,lw=.6,ls='--')
for x,t in [(0,'0'),(86,'86'),(172,'172'),(254,'254')]:
    box(ox+x-7,oy-14,14,8,ink)
    text(ox+x,oy-10,'X'+t,7,orange,True,'center')
for x,label in [(66,'Cover A'),(304,'J107'),(339,'Cover B')]:text(x,194,label,10,teal,True,'center',90)
rows=read('Recovery');ox=430;oy=91
text(430,312,'02    RETURN CARRIER',11,teal,True)
dim(430,69,556,69,'126 overall')
dim(422,91,422,289,'198 overall')
box(430,91,126,198,ink);box(434,95,118,190,light)
draw(rows,ox,oy,'Cold transit guard',teal,ink)
draw(rows,ox,oy,'Finned top spreader',pale,teal)
draw(rows,ox,oy,'Guarded force',teal)
for key,col in [('Isolated foot pad',teal),('Foot end fence',ink),('Foot side fence',ink),('Shoulder pad',orange)]:
    draw(rows,ox,oy,key,col)
text(493,190,'ISOLATED',11,ink,True,'center')
text(493,181,'SOURCE',11,ink,True,'center')
text(40,53,'BED HEIGHT 8   /   MAX HEIGHT 120',10,ink,True)
text(40,39,'Orange marks show seated datums. The spare B cover sits at X254.',9)
text(40,28,'For the inspection pose, add 24 at each inspected seam.',9)
text(417,53,'CLOSED HEIGHT 130   /   3.243 L',10,ink,True)
text(417,39,'Hidden foot pads and fences shown through roof.',9)
text(417,28,'Orange shoulder pads keep lid loads off fins.',9)
fig.savefig(root/'Plan.svg')
fig.savefig(root/'build'/'Plan.png',dpi=95)
