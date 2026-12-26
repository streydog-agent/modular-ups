"""K01 workshop packet. Drawing views follow native OCC solids, all dimensions in mm."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R/'compact-kit'),str(R/'studies/dock-datums')]
from model import *
import prints as pr
from prints import W,H,frame,new,rect,line,section,txt,iso,ortho,DARK,FOG,TEAL,AMBER,SLATE,PALE,WHITE,number
pr.REV='K01'
def dxf(s,path,i,j,blank=False):
    a,b=bounds(s)[i+3],bounds(s)[j+3]
    curves=[[(0,0),(a,0),(a,b),(0,b)]] if blank else []
    if not blank:
        # Choose the support face normal to the produced profile.
        face=max((f for f in s.Faces if abs(f.normalAt(0,0)[3-i-j])>.9999),key=lambda f:f.Area)
        for w in face.Wires:
            pts=[(p[i],p[j]) for p in w.discretize(Deflection=.005)]
            if math.dist(pts[0],pts[-1])<1e-5:pts.pop()
            curves.append(pts)
    flat=[p for path_ in curves for p in path_]
    assert max(abs(max(x)-size) for x,size in zip(zip(*flat),(a,b)))<.03,(path,a,b)
    with open(path,'w') as f:
        f.write('0\nSECTION\n2\nHEADER\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n')
        for pts in curves:
            layer='STOCK' if blank else 'NET'
            f.write('0\nLWPOLYLINE\n8\n'+layer+'\n90\n%d\n70\n1\n'%len(pts))
            for x,y in pts:f.write('10\n%.5f\n20\n%.5f\n'%(x,y))
        f.write('0\nENDSEC\n0\nEOF\n')
def main():
    native=hardware([])
    bykey={p.key:p for p in native}
    job=rows(M/'Operations.csv');table=rows(M/'Parts.csv')
    out=M/'profiles';out.mkdir(exist_ok=True)
    requests=[];profiles=[];index=[]
    c=new(M/'Drawings.pdf','K01 • transport and interface hardware')
    for page,p in enumerate(table,1):
        ident=p['id'];make=p['type']=='MAKE'
        sp=spec.catalog[ident];recipe=sp.recipe
        parts=[q for q in native if q.part==ident]
        c.bookmarkPage(ident);c.addOutlineEntry(ident+'   '+sp.title,ident)
        frame(c,ident,sp.title,'Kit hardware    /    '+('component drawing' if make else 'supplier space request'),page)
        if make:s=Part.read(str(M/'parts'/(ident+'.step')))
        else:
            more={'T08':['Item001','Item002','Item003'],'T09':['Item%03d'%j for j in range(11,15)],
                  'A03':['K161'],'A06':['K20'+str(j) for j in (8,9)]+['K210','K211'],
                  'A08':['K'+str(j) for j in range(217,230)]}.get(ident,[])
            s=Part.makeCompound([parts[0].shape]+[bykey[k].shape for k in more])
            s.translate(-V(*bounds(s)[:3]))
            requests.append([ident,p['quantity'],sp.title,*bounds(s)[3:],sp.material,sp.requirement,'space only, request section and certified envelope','HOLD'])
        siz=bounds(s)[3:]
        i,j,k=sorted(range(3),key=lambda a:siz[a],reverse=True)
        index.append([ident,'K01',page,sp.title,sp.method,p['quantity'],*siz,'HOLD'])
        ortho(c,s,40,432,470,286,(i,j),'PLAN')
        ortho(c,s,535,432,340,286,(i,k),'EDGE')
        rect(c,895,438,263,286,FOG)
        iso(c,[(s,'548095')],915,489,220,206)
        txt(c,910,451,'REFERENCE   /   POSITIVE Z UP',9,SLATE,'Bold')
        txt(c,40,731,'QTY  '+p['quantity']+'     /     '+sp.material+'     /     '+sp.method,12,TEAL,'Bold')
        txt(c,1158,731,'CUSTOM PART' if make else 'ESTIMATE ONLY   /   INTERNALS OPEN',11,AMBER,'Bold','right')
        line(c,40,416,1158,416,PALE)
        txt(c,40,393,'FEATURE TABLE   /   ORIGIN AT PART MINIMA',11,TEAL,'Bold')
        txt(c,708,393,'INSTALLATION DATUM   /   MODULE SPACE',11,TEAL,'Bold')
        for irow,key in enumerate(['X','Y','Z']):
            x=55+irow*180
            txt(c,x,362,key+'   '+number(siz[irow]),15,DARK,'Bold')
        if make:
            txt(c,40,333,'    ACTION   FORM         X       Y       Z       W       D       H     AXIS    R',10,SLATE,'Mono')
            for q in [op for op in job if op['id']==ident]:
                num=lambda k:number(float(q[k])) if q[k] else '–'
                values=[num(k) for k in ['x','y','z','width','depth','height']]
                row='%2s  %-7s  %-8s %s     %-2s   %s'%(q['step'],q['action'],q['form'],''.join('%8s'%x for x in values),q['axis'],num('radius'))
                txt(c,40,333-int(q['step'])*18,row,10.2,DARK,'Mono')
            section(c,40,210,'Axis selects parallel edges for outside rounds. A means all edges. Cylinder coordinates are base centres. Cuts may extend beyond stock. Use STEP for contour and internal details.',575,10,SLATE)
            if recipe not in ('shell','cyl','tap','spine') and (recipe[0]=='A' or recipe in ('B','case','rim','ring','pocket') or recipe[0]=='XYZ'[k]):
                blank=recipe[0]=='A'
                dxf(s,out/(ident+'.dxf'),i,j,blank)
                profiles.append([ident,'XYZ'[i],'XYZ'[j],'rectangular stock only' if blank else 'net outline',.005,'HOLD'])
        else:
            section(c,40,314,'Provisional envelope only. Obtain vendor drawing, mounting details, locking and inspection evidence before any release. Quoted part must meet retained dimensions after tolerances, finishes and connector travel. Approval is pending.',555,11,SLATE)
        section(c,40,147,sp.requirement,575,12,DARK,18,'Bold')
        section(c,40,87,'After finish. Rigid ±0.10, soft profile ±0.15, stock thickness ±0.05, hole diameter ±0.05, hole axis within 0.05 radial. Verify exceptions and closure stacks before use.',590,10,SLATE)
        txt(c,708,365,'UNIT      FEATURE       X MIN      Y MIN      Z MIN',10,SLATE,'Mono')
        for q,part in enumerate(parts):
            origin=bounds(part.shape)[:3]
            txt(c,708,345-q*16,'%-10s%-12s%9s  %9s  %9s'%(part.unit,part.key,*map(number,origin)),10,DARK,'Mono')
        section(c,708,112,'See Instances.csv for every location before the pose transform. Hold for adhesive allowance, field hardware and inspection evidence. Apply ECN K01 to the host assembly.',426,10,SLATE)
        c.showPage()
    c.save()
    write(M/'DrawingIndex.csv','id rev sheet title process qty x y z status',index)
    write(M/'RFQ.csv','id qty title span_x span_y span_z material note requirement status',requests)
    write(M/'Profiles.csv','id U V contour chord_mm status',profiles)
if __name__=='__main__':main()
