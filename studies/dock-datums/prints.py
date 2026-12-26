"""Dimensioned component sheets and visually indexed operation cards from M01 solids."""
from core import *
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A3,landscape
from reportlab.lib.colors import HexColor, Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
for alias,name in [('Sans','DejaVuSans'),('Bold','DejaVuSans-Bold'),('Mono','DejaVuSansMono')]:
    pdfmetrics.registerFont(TTFont(alias,'/usr/share/fonts/truetype/dejavu/'+name+'.ttf'))
W,H=landscape(A3)
DARK='173346'; FOG='ECF3F4'; TEAL='00786F'; AMBER='A94316'; SLATE='496271'; PALE='B6CBD0'; WHITE='FFFFFF'
def txt(c,x,y,value,size=10,col=DARK,font='Sans',align='left'):
    c.setFillColor(HexColor('#'+col));c.setFont(font,size)
    {'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[align](x,y,str(value))
def section(c,x,y,text,w=510,size=10,col=SLATE,lead=15,font='Sans'):
    for s in simpleSplit(text,font,size,w):
        txt(c,x,y,s,size,col,font)
        y-=lead
    return y
def line(c,x,y,x1,y1,col=SLATE,stroke=.7):
    c.setLineWidth(stroke);c.setStrokeColor(HexColor('#'+col));c.line(x,y,x1,y1)
def rect(c,x,y,w,h,col):
    c.setFillColor(HexColor('#'+col));c.rect(x,y,w,h,fill=1,stroke=0)
def new(path,title):
    c=Canvas(str(path),pagesize=(W,H),pageCompression=1,invariant=1)
    c.setTitle(title);c.setAuthor('Modular UPS   /   Mechanical review')
    return c
def frame(c,no,title,head,folio=1):
    rect(c,0,H-77,W,77,DARK);rect(c,0,H-81,W,4,TEAL)
    txt(c,34,H-29,'MODULAR UPS     /     COMPACT KIT      •      '+head.upper(),10,'B8DCDA','Bold')
    txt(c,34,H-59,title,20,WHITE,'Bold')
    txt(c,W-34,H-51,no+'   /   '+REV,21,WHITE,'Bold','right')
    line(c,34,48,W-34,48,PALE,1.3)
    txt(c,34,27,'ENGINEERING HOLD     •     NO ORDER, FABRICATION OR ENERGIZATION',10,AMBER,'Bold')
    txt(c,W-34,27,'MILLIMETRES     /     DO NOT SCALE     /     SHEET '+str(folio),10,SLATE,'Bold','right')
def number(f):return f'{f:.4f}'.rstrip('0').rstrip('.') if abs(f)>1e-6 else '0'
def display(v):return '  '.join(number(x) for x in v)
def dimension(c,x,y,xx,yy,value):
    c.saveState();c.translate(x,y)
    if yy!=y:c.rotate(90)
    L=abs(xx-x)+abs(yy-y)
    line(c,0,0,L,0,TEAL)
    for pos in (0,L):line(c,pos-3,-3,pos+3,3,TEAL,1.1)
    w=pdfmetrics.stringWidth(str(value),'Bold',10)+10
    xo=L/2 if L>w+10 else L+30
    rect(c,xo-w/2,-6,w,13,WHITE)
    txt(c,xo,-3.5,value,10,TEAL,'Bold','center')
    c.restoreState()
def ortho(c,s,x,y,w,h,axes,caption=''):
    i,j=axes
    b=bounds(s)
    U,VV=b[i+3]-b[i],b[j+3]-b[j]
    k=min((w-82)/U,(h-80)/VV)
    left=x+(w-U*k)/2+8;bottom=y+(h-VV*k)/2
    txt(c,x,y+h-12,caption+'  /  '+'XYZ'[i]+' RIGHT    '+'XYZ'[j]+' UP',9,SLATE,'Bold')
    c.setLineWidth(.78);c.setStrokeColor(HexColor('#'+DARK))
    p=c.beginPath()
    for e in s.Edges:
        nodes=e.discretize(Deflection=.025)
        for m,pt in enumerate(nodes):
            px=left+(pt[i]-b[i])*k
            py=bottom+(pt[j]-b[j])*k
            (p.moveTo if m==0 else p.lineTo)(px,py)
    c.drawPath(p)
    for u in [left,left+U*k]:line(c,u,bottom-4,u,bottom-24,PALE,.65)
    for v in [bottom,bottom+VV*k]:line(c,left-4,v,left-24,v,PALE,.65)
    dimension(c,left,bottom-19,left+U*k,bottom-19,number(U))
    dimension(c,left-19,bottom,left-19,bottom+VV*k,number(VV))
    return left,bottom,k
def iso(c,items,x,y,w,h):
    # Triangulate installed OCC solids. Painter's projection for identification only.
    tris=[]
    direction=V(1,-1.3,.9)
    def project(pt):return (pt.x+.77*pt.y,pt.z+.44*pt.y-.34*pt.x,pt.dot(direction))
    sx0=sy0=1e9;sx1=sy1=-1e9
    for shape,col in items:
        verts,indices=shape.tessellate(.3)
        pts=[project(v) for v in verts]
        for px,py,_ in pts:
            sx0=min(sx0,px);sx1=max(sx1,px);sy0=min(sy0,py);sy1=max(sy1,py)
        base=HexColor('#'+col)
        for a,b,d in indices:
            n=(verts[b]-verts[a]).cross(verts[d]-verts[a])
            if n.Length<1e-8 or n.dot(direction)<-1e-7:continue
            n.normalize()
            br=.82+.16*n.z-.08*n.x
            color=Color(.07+br*base.red*.91,.07+br*base.green*.91,.07+br*base.blue*.91)
            q=(pts[a],pts[b],pts[d])
            tris.append((sum(z[2] for z in q),q,color))
    scale=min(w/(sx1-sx0),h/(sy1-sy0))
    def mapxy(X,Y):return x+w/2+(X-(sx0+sx1)/2)*scale,y+h/2+(Y-(sy0+sy1)/2)*scale
    c.setLineWidth(.25)
    for _,q,col in sorted(tris,key=lambda v:v[0]):
        c.setFillColor(col);c.setStrokeColor(col)
        p=c.beginPath()
        for i,(X,Y,Z) in enumerate(q):(p.moveTo if i==0 else p.lineTo)(*mapxy(X,Y))
        p.close();c.drawPath(p,fill=1,stroke=1)
    return lambda pt:mapxy(*project(pt)[:2])

def part(a,l):
    path=a.shop/'drawings'/(l.code+'.pdf')
    c=new(path,l.code+' '+l.title)
    s=l.shapes[0]
    b=bounds(s)
    i,j,k=sorted(range(3),key=lambda a:b[a+3]-b[a],reverse=True)
    chunk=20
    for page in range(math.ceil(len(l.ops)/chunk)):
        frame(c,l.code,l.title,a.name+'    /    component drawing',page+1)
        ortho(c,s,34,410,570,327,(i,j),'01   PRIMARY')
        ortho(c,s,34,196,325,199,(i,k),'02   EDGE')
        txt(c,376,382,'03   IDENTIFICATION',9,SLATE,'Bold')
        iso(c,[(s,'39868B')],365,210,226,154)
        line(c,619,195,619,730,PALE)
        txt(c,640,720,'FEATURE REGISTER    /    AS INSTALLED',11,TEAL,'Bold')
        txt(c,640,697,'First instance. Positions relative to the assembly origin. Values below in mm.',9)
        txt(c,640,678,'X / Y / Z minimum     '+display(b[:3])+'       •       maximum     '+display(b[3:]),9,SLATE,'Mono')
        rect(c,640,641,W-674,22,DARK)
        for X,hdr in [(648,'#'),(676,'SOLID'),(747,'ORIGIN    X   Y   Z'),(899,'SIZE    /    AXIS    /    R')]:txt(c,X,648,hdr,9,WHITE,'Bold')
        yp=625
        for t,op in enumerate(l.ops[page*chunk:(page+1)*chunk],1):
            num=page*chunk+t
            if t%2:rect(c,640,yp-5,W-674,17,FOG)
            form={'Cylinder':'CYL','Block':'BOX','Cone':'CONE'}[op.kind]
            txt(c,648,yp,str(num).zfill(2),8.8,SLATE,'Mono')
            txt(c,676,yp,('- ' if op.subtract else '+ ')+form,8.8,AMBER if op.subtract else TEAL,'Bold')
            txt(c,747,yp,display(op.xyz),9,DARK,'Mono')
            if form=='BOX':
                dims=display(op.dims)+(('    R'+number(op.radius)+' || '+op.axis) if op.radius else '')
            else:dims=display([v*2 for v in op.dims[:-1]]+[op.dims[-1]])+'    +'+op.axis
            txt(c,899,yp,dims,8.8,DARK,'Mono')
            yp-=17
        yp=min(yp-6,372)
        line(c,640,yp,W-34,yp,PALE)
        yp=section(c,640,yp-18,'BOX uses XYZ extents and rounds only edges parallel to the named axis. CYL gives diameter and length. CONE gives start and end diameters and length along the positive axis. Add (+) or remove (-) in sequence. Cutter overrun is intentional.',508,9,SLATE,13)
        callouts={}
        for n,op in enumerate(l.ops,1):
            if op.note:callouts.setdefault(op.note,[]).append(str(n))
        if callouts:
            section(c,640,yp-5,'    /    '.join(','.join(nums)+'   '+key for key,nums in callouts.items()),503,8.7,DARK,12,'Bold')
        rect(c,34,64,W-68,119,FOG)
        txt(c,48,161,'MATERIAL    /    '+l.material,11,DARK,'Bold')
        txt(c,48,141,'QTY     '+str(len(l.shapes))+' per '+a.name,10,TEAL,'Bold')
        section(c,48,120,'Finish per P01. Use installed XYZ axes. Datum A = support plane, B = mating side, C = front. Transfer to indicated part minima. Verify against STEP.',342,9.4,SLATE,13)
        txt(c,414,161,'PROCESS AND INSPECTION',10,TEAL,'Bold')
        section(c,414,141,l.note or 'Break exposed edges 0.10 to 0.20. Preserve interface seats. Verify dimensions after surface treatment.',353,9.7,DARK,14)
        txt(c,792,161,'GENERAL LIMITS     /     P01',10,TEAL,'Bold')
        section(c,792,141,'Metal and rigid polymer ±0.10 unless stated. Hole centres ±0.05. Inspect seals at free and seated thickness. Thread bores use nominal major diameter. Verify using GO / NO GO gauges. Inspect first article against Features.csv.',343,9.4,DARK,13)
        c.showPage()
    c.save()

def explode(a):
    c=new(a.shop/'Assembly.pdf',a.name.title()+' assembly sequence')
    head=a.name=='controller'
    operations=[
      ('01','Prepare the frame',['H01','H02','H03','H04','H08','H10','H11','H12','H13','M01V'] if head else ['S01','S02','S03','S07','S08','S09','M01V'],
       'Inspect the service and panel apertures before bonding. Verify the dry joints in a square jig. Trial the guarded vent and keep its exhaust clear.'),
      ('02','Fit the mating hardware',[k for k in a.lines if k.startswith('D')]+(['H18','H19'] if head else ['S18','S19']),
       'Inspect the two pilot sizes and four stops per face. Set the hook return behind its keeper after seating. Verify two independent feedback paths. The blank cassette is an inspection gauge only.'),
      ('03','Support the electronics',['H05','H07','H16','H17','H21','H22','H14','H15','F06'] if head else ['S04','S06','S21','S22','S27','S28','S29','S30','SH-LF-02'],
       'Inspect the S18 pocket and both return domains. Check the six vent paths. Fit the supervisor only after inspecting lower joints and bank supports.' if head else 'Check both shunt IDs, separate the Kelvin pairs and record loading at each tab. Verify the L501 shoe and the edge seats with the actual boards.'),
    ]
    if not head:operations.append(('04','Restrain the reservoir and cool the switches',['S23','S24','S25','S26','S10','S11','S12','S13','S14','S15'],
                         'Fit the open jacket before forming leads. Keep the vent clear. Record all tab-to-roof pad imprints before accepting the fan supports or closing the plenum.'))
    operations.append(('04' if head else '05','Inspect and close',['H06','H09','H20','F08'] if head else ['S05','S20','F08'],
                       'Before closure inspect the hidden joints and verify the unpowered service record. Gauge both seal loops. Cross-tightening is held until signed torque and retention data exist.'))
    covered=[]
    for no,title,ids,note in operations:
        frame(c,('HD' if head else 'SM')+'-'+no,title,a.name+'    /    assembly operations',int(no))
        covered+=ids
        txt(c,34,722,'EXPLODED IDENTIFICATION    /    SELECTED HARDWARE',10,TEAL,'Bold')
        # Explode a stage about its centre. One representative item is ballooned.
        entries=[]
        target=[]
        cx,cy=(-40,130) if head else (43,87)
        for index,k in enumerate(ids):
            l=a.lines[k]
            for j,s in enumerate(l.shapes):
                b=bounds(s);pt=V(*[(b[i+3]+b[i])/2 for i in range(3)])
                disp=V((pt.x-cx)*1.25,(pt.y-cy)*.35,(pt.z-55)*.65)
                if k in ('S05','H06','S13'):disp.z+=45
                if k in ('S20','H20') and pt.z>55:disp.z+=6
                if k in ('D19','D20'):disp.z+=37
                if k=='D17':disp.x+=40
                t=s.copy();t.translate(disp)
                entries.append((t,palette[l.color]))
                if not j:target.append((k,pt+disp))
        proj=iso(c,entries,110,197,518,465)
        positions=sorted([(proj(pt),k) for k,pt in target],key=lambda q:q[0][1])
        for side in (0,1):
            subset=[r for r in positions if (r[0][0]>=360)==bool(side)]
            for j,((u,v),k) in enumerate(subset):
                X=670 if side else 66
                Y=217+(j+.5)*427/len(subset)
                line(c,u,v,X,Y,AMBER,.7)
                c.setFillColor(HexColor('#'+AMBER));c.circle(u,v,2.2,fill=1,stroke=0)
                c.setFillColor(HexColor('#'+DARK));c.roundRect(X-26,Y-10,52,20,10,fill=1,stroke=0)
                txt(c,X,Y-3.2,k,8.5,WHITE,'Bold','center')
        rect(c,716,691,W-750,25,DARK)
        txt(c,730,699,'ITEM',9,WHITE,'Bold');txt(c,814,699,'DESCRIPTION',9,WHITE,'Bold');txt(c,W-51,699,'QTY',9,WHITE,'Bold','right')
        Y=668
        for j,k in enumerate(ids):
            l=a.lines[k]
            if j%2==0:rect(c,716,Y-7,W-750,23,FOG)
            txt(c,730,Y,k,9.7,TEAL,'Bold')
            txt(c,814,Y,l.title,9.4)
            txt(c,W-53,Y,len(l.shapes),10,DARK,'Bold','right')
            Y-=25
        txt(c,716,Y-13,'WITNESS BEFORE CONCEALMENT',10,AMBER,'Bold')
        section(c,716,Y-35,note,430,11,DARK,17)
        rect(c,34,71,W-68,83,FOG)
        txt(c,50,131,'BENCH RECORD    /    ENGINEERING SAMPLE ONLY',10,TEAL,'Bold')
        txt(c,50,110,'Serial _____________________       Drawing revision ___________       Inspector ____________________       Date ______________       Evidence link _________________________',10)
        txt(c,50,88,'Use the matching traveler. Balloons identify one instance of each line. Repeated items share an ID. See Instances.csv for installed coordinates. Reference electronics are outside the hardware count.',9,SLATE)
        c.showPage()
    assert sorted(covered)==sorted(a.lines),(set(a.lines)-set(covered))
    c.save()

def issue(a):
    for l in a.lines.values():
        if l.category=='MAKE':part(a,l)
    explode(a)
