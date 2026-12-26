"""Dimensioned dual-face board candidates, no-wire headroom and external station body budget."""
from pathlib import Path
import csv,math,collections,html,numpy as np,pcbnew as k
D=Path(__file__).resolve().parent;root=D.parents[1]
S=root/'consolidation/source-integration';I=root/'consolidation/interfaces';H=root/'housings/source'
def rows(p):
    with p.open() as f:return list(csv.DictReader(f))
def save(file,cols,data):
    with (D/(file+'.csv')).open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(cols.split());w.writerows(data)
Inventory=rows(H/'Inventory.csv')
items=rows(I/'Parts.csv')
external={p['ID']:p for p in rows(I/'Assemblies.csv') if p['Population'] in ('station','jaw')}
pins=collections.defaultdict(list)
for p in rows(I/'Pins.csv'):
    if p['Assembly'] in external:pins[p['Assembly'],p['Ref']].append(p['Pin']+'='+p['Net'])
partmap=[]
for r in items:
    a,ref=r['Assembly'],r['Ref']
    if a in external:
        partmap.append((a,ref,r['MPN'],r['Single_qty'],r['Kind'],' '.join(pins[a,ref]),r['Description'],'HOLD'))
save('Outside','group ref code single_review type pins function release',partmap)
for a,r in external.items():
    assert int(r['Single_units'])==sum(int(p[3]) for p in partmap if p[0]==a),a
# These are allocation envelopes, including pins only when stated. Quotes change validity.
limits={p['MPN']:p for p in items}
body={'UWS-12/4.5-Q12N-C':(33,22.9,9.14,4.60),'SCW03A-05':(31.8,20.3,12.2,3.81),
      'SCW03A-12':(31.8,20.3,12.2,3.81),'ECA1EHG472':(16,0,31.5,0),'ECA1EHG222':(12.5,0,25,0)}
reserve=next(float(i['volume_mm3']) for i in Inventory if i['label'].startswith('M04 and M08'))
cases=[];bodies=[]
for a,ref,code,n,t,pins_,role,_ in partmap:
    if code not in body or int(n)<=0:continue
    x,y,z,extra=body[code];area=x*y if y else math.pi*x*x/4
    bodies.append((a,ref,code,x,y or 'circle',z,extra,round(z*area,4),round((z+extra)*area,4),'HOLD'))
for assemblies in (('Tee',),('Tee','Disconnect'),('Tee','Disconnect','Cooling')):
    chosen=[i for i in bodies if i[0] in assemblies];unit=sum(i[7] for i in chosen)
    cases.append(('+'.join(assemblies),len(chosen),round(unit,4),round(sum(i[8] for i in chosen),4),
                 round(reserve,4),round(unit-reserve,4),round(unit/reserve,4),'HOLD'))
assert cases[0][5]>0 and len(bodies)==11
save('LargeParts','group ref code width_mm depth_mm height_mm pin_standoff_mm envelope_mm3 incl_pin_zone_mm3 release',bodies)
save('Budget','groups bodies body_mm3 incl_pin_zone_mm3 M04_M08_mm3 excess_mm3 ratio release',cases)
# Copper views use metric station frame, +X right and +Y down on every panel. Do not mirror rear faces.
out=['<svg xmlns="http://www.w3.org/2000/svg" width="1690" height="1120" viewBox="0 0 1690 1120">']
def rect(x,y,w,h,c,edge='none',alpha=1,title=''):
    out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{c}" stroke="{edge}" stroke-width="0.8" fill-opacity="{alpha}"><title>{html.escape(title)}</title></rect>')
def text(x,y,t,sz=16,col='#19354b',anc='start',bold=0):
    out.append(f'<text x="{x}" y="{y}" text-anchor="{anc}" style="font-family:DejaVu Sans,sans-serif;font-size:{sz}px;font-weight:{700 if bold else 400};fill:{col}">{html.escape(t)}</text>')
rect(0,0,1690,1120,'white')
rect(0,0,1690,84,'#15364c')
text(40,53,'Source R1    /    installed board projections',29,'white','start',1)
text(1650,50,'86 mm pitch    •    station mm    •    HOLD',21,'white','end')
color={'retained':'#c5d3df','new':'#46b2a6','land':'#e5ac40','open':'#deb6ba','board':'#f3f7fa'}
for j,(tag,t) in enumerate([('retained','Retained footprint'),('new','R1 component'),('land','Wire or fixture site'),('open','DNP • open')]):
    rect(45+j*250,111,18,16,color[tag],'#19354b');text(74+j*250,125,t)
text(1638,125,'+X right   /   +Y down   /   both faces in the same view',16,'#3e5b6a','end')
pop={r['reference']:r for r in rows(S/'Index.csv')}
bare={r['reference'] for r in rows(S/'Population.csv') if r['action']=='LAND'}
survey=[];spaces=[];detail=[]
for name,w,h,x0,y0 in [('Control',70,106,8,25),('Power',68,56,9,107)]:
    board=k.LoadBoard(str(S/name/(name+'.kicad_pcb')))
    cx,cy=((100,50) if name=='Control' else (0,0))
    def local(obj):
        bb=obj.GetBoundingBox(False,False) if obj.GetClass()=='FOOTPRINT' else obj.GetBoundingBox()
        u,v=k.ToMM(bb.GetPosition());u-=cx;v-=cy
        dx,dy=k.ToMM(bb.GetSize())
        return u,v,dx,dy
    for fidx,face in enumerate((k.F_Cu,k.B_Cu)):
        offset=46+fidx*527 if name=='Control' else 1100
        start=(202 if name=='Control' or not fidx else 665)
        scale=6.6 if name=='Control' else 6.5
        side=board.GetLayerName(face)
        title=f'{name}    {side}    /    {w} × {h}'
        text(offset,start-25,title,20,'#19354b','start',1)
        rect(offset,start,w*scale,h*scale,color['board'],'#244455')
        def project(u,v,dx,dy,c,alpha=1,label='',border='#7893a4'):
            pos=u if name=='Control' else w-u-dx
            rect(offset+pos*scale,start+v*scale,dx*scale,dy*scale,c,border,alpha,label)
        step=.25
        X,Y=np.meshgrid(np.arange(step/2,w,step),np.arange(step/2,h,step))
        used=(X<.5)|(Y<.5)|(X>w-.5)|(Y>h-.5)
        def mark(u,v,dx,dy):
            used[(X>=u-step/2)&(X<=u+dx+step/2)&(Y>=v-step/2)&(Y<=v+dy+step/2)]=True
        for f in sorted(board.GetFootprints(),key=lambda f:f.GetReference()):
            ref=f.GetReference();r=pop[ref]
            if f.GetLayer()!=face:
                for p in f.Pads():
                    if p.IsOnLayer(face):
                        u,v,dx,dy=local(p);mark(u,v,dx,dy);project(u,v,dx,dy,'#b5bfcb',.45)
                continue
            u,v,dx,dy=local(f)
            typ='open' if f.IsDNP() else 'land' if ref in bare else 'new' if r['prior_card']=='R1' else 'retained'
            mark(u,v,dx,dy)
            project(u,v,dx,dy,color[typ],1,ref+'   '+r['value'])
            gx=x0+u if name=='Control' else x0+w-u-dx
            survey.append((name,side,ref,typ,round(gx,4),round(y0+v,4),round(dx,4),round(dy,4),'HOLD'))
            if dx>=4.9 and dy>=2.6 and ref[0] in 'UQDJR' and dx*scale>len(ref)*5.9:
                text(offset+(gx-x0+dx/2)*scale,start+(v+dy/2)*scale+3,ref,10,'#143849','middle',1)
        # Box fits on a 0.25 mm anchor lattice. Compare raw footprint gaps with shadowed trials.
        for tag,a,b,height in [('RD780x',14,18,5),('ISOW area trial',12,14,3.5),('ADC area trial',6,7,2),('UWS',33,22.9,9.14),('SCW',31.8,20.3,12.2)]:
            base=used.copy()
            for mode in ['board only','installed trial']:
                if mode=='installed trial':
                    front=not fidx
                    lo,hi=(((14-height-.5,14) if front else (15.6,15.6+height+.5)) if name=='Control'
                        else ((90.5,90.5+height+.5) if front else (88.9-height-.5,88.9)))
                    # Always reserve housing and designated functional envelopes. Model cavity walls as slabs,
                    # since their own global AABB blankets the board. S05 roof inner plane is Z97.
                    for item in Inventory:
                        if item['group'] in ('Frame','Control','Power') or item['label'].startswith('S05 '):continue
                        if float(item['z1'])<=lo or float(item['z0'])>=hi:continue
                        x,y,u,v=[float(item[c]) for c in ('x0','y0','x1','y1')]
                        mark(x-x0-.5 if name=='Control' else 77-u-.5,y-y0-.5,u-x+1,v-y+1)
                    if hi>97 or lo<9:used[:]=True
                    if name=='Control':
                        mark(0,92.7,16,13.3) # CAN
                        mark(17.5,0,29,16) # clock
                        mark(49,23,20,82) # force copper and return
                    else:
                        mark(0,6,68,22) # SW / gate and high current crossover
                        mark(0,28,68,22) # capacitor clamp assembly and tab access
                integral=np.pad(used.astype(int),((1,0),(1,0))).cumsum(0).cumsum(1)
                for dx,dy in ((a,b),(b,a)):
                    i,j=math.ceil(dx/step),math.ceil(dy/step)
                    targets=integral[j:,i:]-integral[:-j,i:]-integral[j:,:-i]+integral[:-j,:-i]
                    coords=np.argwhere(targets==0)
                    pos=(coords[0]*step)[::-1] if len(coords) else ('-','-')
                    spaces.append((name,side,mode,round((~used).sum()*step**2,4),tag,dx,dy,height,len(coords),*pos,'HOLD'))
            used=base
        # Show relevant projections, including bodies above each shelf.
        for r in Inventory:
            tag=r['label']
            theme=None
            if name=='Power' and fidx==0 and tag.startswith('S26 '):theme='#dc7810'
            if name=='Control' and fidx==1 and tag.startswith(('M02','M04')):theme='#ba2d49'
            if name=='Control' and fidx==1 and r['group']=='Harness' and 'allowance' not in tag:theme='#8245a3'
            if name=='Power' and fidx==1 and tag.startswith(('S24 ','C502   /   APL')):theme='#276b91'
            if not theme:continue
            a,b,c,d=(float(r[p]) for p in ['x0','y0','x1','y1'])
            a=max(a,x0);b=max(b,y0);c=min(c,x0+w);d=min(d,y0+h)
            if c<=a or d<=b:continue
            rect(offset+(a-x0)*scale,start+(b-y0)*scale,(c-a)*scale,(d-b)*scale,theme,theme,.09,tag)
        text(offset,start+h*scale+21,f'X {x0}–{x0+w}     Y {y0}–{y0+h}',14)
text(46,973,'Red • electrical allocations at B.Cu     Purple • retained 13-wire loom projection',17)
text(46,1008,'Orange • S26 roof contacts     Blue • C502 body and S24 supports',17)
text(46,1042,'U701 faces the floor. U1802 faces inward. Power uses reversed X. Hover for a reference and value.',16)
text(46,1078,'Rectangles bound footprint graphics, including the local courtyard where present. New wire runs remain open.',16)
out.append('</svg>')
(D/'Layout.svg').write_text('\n'.join(out)+'\n')
assert len(survey)==len(pop)
save('Bounds','board face ref kind station_x station_y width depth release',survey)
save('Space','board face mode free_mm2 trial dx_mm dy_mm dz_mm grid_positions first_u first_v release',spaces)
print(cases)
