"""Draw the DP2 mounting key from verifier readbacks. Dimensions in mm."""
from pathlib import Path
import csv
import fitz

ROOT=Path(__file__).resolve().parent
mounts=list(csv.DictReader((ROOT/'Mounts.csv').open()))
parts={r['reference']:r for r in csv.DictReader((ROOT/'Parts.csv').open()) if r['board']=='Power'}
pdf=fitz.open()
p=pdf.new_page(width=1000,height=730)
navy=(.07,.18,.25)
slate=(.26,.35,.40)
teal=(.02,.42,.41)
amber=(.78,.36,.07)
pale=(.87,.93,.93)
edge=(.65,.74,.77)
white=(1,1,1)
def note(x,y,t,size=11,c=navy,bold=False,center=False):
    font='hebo' if bold else 'helv'
    if center:x-=fitz.get_text_length(t,fontname=font,fontsize=size)/2
    p.insert_text((x,y),t,fontname=font,fontsize=size,color=c)
def bar(y):
    p.draw_line((525,y),(959,y),width=.7,color=edge)
def xyz(x,y):
    return (50+x*6.27,290+y*6.27)
def rect(x,y,w,h):
    return fitz.Rect(*xyz(x-w/2,y-h/2),*xyz(x+w/2,y+h/2))
def box(x,y,w,h,color,fill):
    p.draw_rect(rect(x,y,w,h),color=color,fill=fill,width=.8)
def slot(x,y,w,h,c):
    a=xyz(x,y-(h-w)/2)
    b=xyz(x,y+(h-w)/2)
    p.draw_line(a,b,color=c,width=6.27*w,lineCap=1)
def label(x,y,t,c=navy,size=10):
    note(*xyz(x,y),t,size,c,True,True)
p.draw_rect((0,0,1000,65),color=None,fill=navy)
note(36,40,'DP2    /    Power mounting and drill review',22,white,True)
note(760,39,'HOLD    /    NO FABRICATION',13,(1,.8,.58),True)
note(50,92,'FRONT PROJECTION     /     REAR COMPONENTS SHOWN THROUGH BOARD',10,teal,True)
outline=[(0,-29),(17,-29),(17,-.8),(17.06,-.49),(17.23,-.23),(17.49,-.06),(17.8,0),
         (50.2,0),(50.51,-.06),(50.77,-.23),(50.94,-.49),(51,-.8),(51,-29),(68,-29),(68,56),(0,56)]
p.draw_polyline([xyz(x,y) for x,y in outline],color=navy,fill=(.96,.97,.98),width=1.4,closePath=True)
for x,text in [(8.5,'OVP B'),(59.5,'OVP A')]:
    box(x,-15.5,12.5,23,edge,white)
    label(x,-15,text)
    label(x,-12,'F.Cu',slate,9)
label(34,-22,'68 × 85 MAXIMUM',navy,15)
label(34,-18,'17 × 29 per extension',teal,12)
label(34,-13,'R0.8 inside corners',navy,11)
label(34,-9,'u increases right',slate,10)
label(34,-6.5,'v increases down',slate,10)
label(34,-3,'Control side of notch',slate,9)
def center(ref):
    r=parts[ref]
    return float(r['u_mm']),float(r['v_mm'])
for name in ['H551','H552']:
    p.draw_circle(xyz(*center(name)),1.35*6.27,color=slate,fill=white,width=1)
for name,w,h in [('J589',5,8),('U501',8.4,8.4),('R591',10.2,6.6),('R592',10.2,6.6),
                 ('Q503',6.15,5.15),('Q502',6.15,5.15),('Q603',6.15,5.15),('Q602',6.15,5.15)]:
    x,y=center(name)
    box(x,y,w,h,edge,white)
    label(x,y+.55,name,slate,8)
for name in ('C502','L501','L502'):
    x,y=center(name)
    if name=='C502':
        box(x,y,8.5,24.5,teal,pale)
        label(x,y+.55,'C502')
        label(x+3,y+5.5,'+',amber,12)
    else:
        box(x,y,16.97,26.92,teal,pale)
        label(x,y-.5,name,teal,14)
        label(x,y+1.8,'10 µH',slate,11)
        label(x+.8,33.9,'2',amber,10)
        label(x-.8,50.5,'1',amber,10)
for m in mounts:
    x,y=float(m['u_mm']),float(m['v_mm'])
    if m['bore']=='PTH slot':
        slot(x,y,2.74,6.03,amber)
        slot(x,y,1.54,4.83,white)
    elif m['bore']=='NPTH':
        p.draw_circle(xyz(x,y),1.12*6.27,color=teal,fill=white,width=1.3)
    else:
        if m['pin']=='1':box(x,y,2.8,2.8,amber,amber)
        else:p.draw_circle(xyz(x,y),1.4*6.27,color=amber,fill=amber)
        p.draw_circle(xyz(x,y),.70*6.27,color=white,fill=white)
note(50,662,'Amber     Plated slot or bore',11,amber,True)
note(242,662,'Teal     Isolated supports and bodies',11,teal,True)
note(525,101,'Board datum and station axes',17,navy,True)
note(525,125,'The shoulder at the front notch sets v = 0. The left edge sets u = 0.')
note(525,141,'Station X = 77 - u and Y = 107 + v. The rear face is at Z = 88.9.')
note(525,157,'This view shows selected features. Use the native board for all others.')
bar(173)
note(525,200,'Electrical terminations',17,navy,True)
for x,t in [(525,'Reference'),(620,'Pin'),(674,'Net'),(782,'u'),(861,'v')]:note(x,223,t,11,teal,True)
for j,m in enumerate(sorted([m for m in mounts if m['net']],key=lambda r:(r['part']=='C502',r['part'],r['pin']))):
    y=246+19*j
    for x,t in [(525,m['part']),(620,m['pin']),(674,m['net'].lstrip('/')),(782,'%0.3f'%float(m['u_mm'])),(861,'%0.3f'%float(m['v_mm']))]:
        note(x,y,t,11,navy, x==525)
bar(356)
note(525,385,'Coilcraft AGP2923-103KL    /    2 sites',16,navy,True)
for j,t in enumerate(['Rear centres are at (39, 41.75) and (58, 41.75). The two windings',
                      'use the same orientation. Pin 2 faces the half bridges.',
                      'Use the nominal 1.54 × 4.83 plated slot in a 2.74 × 6.03 land.',
                      'Four Ø2.24 unplated bores per body take the Ø1.22 supports.',
                      'Support offsets from each centre are (±5.69, ±7.95).',
                      'Check registration, shoulder seating and solder fill on a coupon.']):
    note(525,409+17*j,t,11)
bar(516)
note(525,544,'KEMET APL90A821LH080    /    C502',16,navy,True)
for j,t in enumerate(['The polymer capacitor stands below the board on straight leads.',
                      'Pin 1 is positive. The drawing assumes 10 pitch and two Ø1.40',
                      'plated bores. Confirm lead spread and vent clearance.',
                      'Mechanical support, shock loads, dielectric isolation and thermal',
                      'cycling remain open. See Mounts.csv for measured CAD gaps.']):
    note(525,568+17*j,t,11)
p.draw_line((36,682),(964,682),color=edge,width=.7)
note(36,705,'ENGINEERING REVIEW     /     All dimensions in mm     /     Not to scale',11,slate,True)
note(825,705,'DP2     /     POWER',11,navy,True)
pdf.save(ROOT/'drawings/archive/Power-Mounting.pdf',garbage=4,deflate=True)
