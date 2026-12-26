"""Generate scalable, searchable A3 review prints from the checked scenes."""
from pathlib import Path
from collections import Counter
import json
from math import hypot
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.pdfmetrics import registerFont, stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit

from boards import ATLAS, OUT, BOARDS, HERE, SRC, digest, table

for font,suffix in [('Body',''),('Bold','-Bold'),('Mono','Mono')]:
    registerFont(TTFont(font,'/usr/share/fonts/truetype/dejavu/DejaVuSans'+suffix+'.ttf'))
ink,soft,line,accent,red,gold = '#14273B','#486078','#C1D2D7','#006C66','#A63421','#BD6B08'
drills = {'PTH':accent,'NPTH':red,'1,3':'#3F6ABE','4,6':'#883FA5'}
instructions = {
'Power':[
 ('Metallization','70 µm on four layers. Validate final etched geometry and ≥25 µm barrel trial. Verify the 16 open EP vias below U501 are filled, planar and copper capped.'),
 ('Rear reservoir','C502.1 positive at (4,45.5) on CAP_P, pin 2 at (4,35.5) on PGND. Check sorted leads, formed length and the open vent before concealment. No C503.'),
 ('Tab isolation','D503 and D504 have anodes at 1 and 3, cathode tab 2. Q502 and Q503 have gate 1, drain tab 2, source 3. All four tabs need separate insulation. No through screws.'),
 ('Brake and sense','J7823/4 leave for the external brake. Do not bridge R580 or attach its two sense lands. Verify J579/580 as CSA1 / CSB1.')],
'Control':[
 ('Control laminate','195 L1–L3 and 157 L4–L6 blind hits. Qualify registration, filling and lamination by microsection. Preserve all spans. Cap four U1802 EP vias.'),
 ('Force and sense','Q561 and Q562 share sources 2–4. Gate 1, drain 5. R501 force pads 1/4, sense pads 2/3. Keep L501 external. The 1 W shunt fails the 2 W requirement.'),
 ('Source inhibit','No paste, jumper or probe across any of the five open links. JP602 isolates EN_PWM. Inspect the four thresholds on both faces.'),
 ('Sidecars','J1801 in and J1802 out use isolated 5 V, A, B, return. J7401–4 use AUX_R, CANL, CANH, CAN_5V. Verify rear support clearance.')],
'Supervisor':[
 ('Fine features','125 µm tracks and spacing. Validate 0.45 / 0.20 mm vias, finished rings, 20 µm wall trial, layer registration and mask web.'),
 ('Ten output breaks','No paste or part at R2627/8, R3120–3, R3220–3. Visually inspect all gaps. Check for a conductive bridge at each break.'),
 ('Orientation','J2201 is a top pogo site. J3111 and J3112 pins 2 and 3 are CUT and PERMIT, lanes A and B. J2120–2 pin 1 is negative. No force conductor here.'),
 ('Separation','Check the two 5 mm transverse keepouts and 2 mm longitudinal gaps on every layer. Preserve BUS_RET, HEAD_RET and isolated returns.')],
'ClockHead':[
 ('Stack discrepancy','Nominal thickness 1.60 mm. CAD sums to 1.62 mm with masks. Reconcile finished thickness and seating margin.'),
 ('Front ECO only','No rear wire exits. Nine front lands on J3804, J3805 and J3801 take no paste or inserted pins. Verify restraint and keep jacket transition clear.'),
 ('Power domains','J3804.1 is CLK3_H fed by HEAD_3V3. J3805 is isolated 5 V and return. Keep these domains separate at the sidecar.'),
 ('Phase path','J3801 contacts 1–4 carry isolated 5 V, A, B, return. Verify A/B direction and R3801 end termination with all three source stubs included.')],
'Carrier':[
 ('Build basis','Thickness and foil come from the I1 drawing intent. Native stack detail is absent. Reconcile the 1.58 mm STEP laminate with the 1.60 mm target.'),
 ('Manual fit','U2501 enters from the front. Pins 4 and 8 use larger holes. Pin 6 trim remains isolated. Check sense ties 4/5 and 7/8. Verify module enable polarity.'),
 ('Keep open','R2504 is a rear copper pair only. No part or solder. Preserve a 12 mm central copper exclusion and qualify the support web and film.'),
 ('Rear harness','Input positive/return J9001/2, output return/positive J9003/4. No unsupported load at the four rear lands. Check wire grips and bend path.')],
'Tail':[
 ('Fabrication basis','Only nominal 1.60 mm thickness defined. Stack below uses exporter defaults. Confirm final foil, dielectric, mask and hole fit before release.'),
 ('Codes','R1302 is 2.20 kΩ HEALTH. R1303 is 3.32 kΩ DOCK. Review forward A/B aliases B0236 and B0240 with the series openings.'),
 ('Terminations','R1301 and R1803 are separate 120 Ω ends. Keep all four circuits independent. J1806.1 / .2 accept A / B only. No supply or shared return.'),
 ('Wire holes','Do not infer a conductor gauge from Ø0.70. Check tinned diameter, insulation and strain conversion. TP1301 is a test pair only.')]}
# Keep text ASCII hyphens in all printed range labels.
def label(x,y,s,size=10,font='Body',color=ink,align='left'):
    c.setFillColor(HexColor(color));c.setFont(font,size)
    fn = {'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[align]
    fn(x,y,str(s).replace('–','-'))


def box(x,y,w,h,fill,stroke=None,th=.6):
    c.setFillColor(HexColor(fill))
    if stroke:c.setStrokeColor(HexColor(stroke));c.setLineWidth(th)
    c.rect(x,y,w,h,stroke=int(bool(stroke)),fill=1)


def stroke(x,y,u,v,color=soft,th=.6):
    c.setStrokeColor(HexColor(color));c.setLineWidth(th);c.line(x,y,u,v)


def dot(x,y,r,color=ink):
    c.setFillColor(HexColor(color));c.circle(x,y,r,stroke=0,fill=1)


def paragraph(x,y,s,width,size=10):
    for t in simpleSplit(s,'Body',size,width):
        label(x,y,t,size)
        y-=size*1.42
    return y


def panel(scene,x,y,width,mode):
    n=scene['name']
    def title(text):
        nonlocal y
        stroke(x,y+12,x+width,y+12,line)
        label(x,y-5,text.upper(),10,'Bold',accent)
        y-=24
    if mode=='Drill':
        title('Drill register  /  mm')
        for d in table(OUT/n/'Drill.csv'):
            _,a,b,kind=d['span'].split(',')
            tint=drills[a+','+b if kind=='Blind' else kind]
            dot(x+5,y+3,3,tint)
            label(x+17,y,kind+'  '+a+'-'+b,10,'Bold',tint)
            label(x+120,y,'Ø '+d['tool_mm'],10,'Mono')
            label(x+width,y,d['count']+' hits',10,'Mono',ink,'right')
            y-=15
        y-=10
        title('Layer stack  /  nominal mm')
        record=[r for r in table(HERE/'Stack.csv') if r['board']==n]
        for v in record:
            name=v['layer']
            tint=gold if name.endswith('Cu') else accent if name.endswith('Mask') else soft
            box(x,y,26,8 if name.endswith('Cu') else 4,tint)
            label(x+35,y,name,10,'Body',tint)
            label(x+width,y,'%.3f'%float(v['thick_mm']),10,'Mono',ink,'right')
            y-=15
        y-=10
        title('Design limits  /  mm')
        rules={r['setting']:r['value'] for r in table(OUT/n/'Rules.csv')}
        for k,descr in [('min_clearance','Min copper gap'),('min_copper_edge_clearance','Copper to edge'),
                        ('min_track_width','Min trace'),('min_via_annular_width','Via annulus')]:
            label(x,y,descr);label(x+width,y,rules[k],10,'Mono',ink,'right')
            y-=15
        y-=8
        y=paragraph(x,y,'No internal cutouts. Follow outline centerline and NC coordinates. Finish, panel rails, tooling, impedance and tolerances require approval.',width)
        y-=20
    elif mode in ('Front','Rear'):
        title('Assembly locator')
        side='top' if mode=='Front' else 'bottom'
        counts=Counter(row['op'] for row in scene['items'].values() if row['side']==side)
        for tag,text,tint in [('SMT','Surface mount',ink),('HAND','Through / hand',ink),('INTEGRAL','Board features',accent),('OPEN','DNP - keep open',red)]:
            label(x,y,text,10,'Bold',tint)
            label(x+width,y,counts[tag],10,'Mono',tint,'right')
            y-=18
        y-=4
        y=paragraph(x,y,'Orange marks pad 1. Red marks omitted lands. Boxes bound pads and are not body outlines. Through pads appear on both views. Use Assembly.csv for anchor and rotation.',width)
        y-=23
        title('Orientation checks')
        for ref,a in scene['items'].items():
            if a['side']!=side or a['op']!='OPEN':continue
            label(x,y,ref,9,'Bold',red)
            label(x+width,y,'u %g   v %g'%(a['u'],a['v']),9,'Mono',ink,'right')
            y-=15
        y=paragraph(x,y,'Verify component markings and package drawing against Pads.csv. Native schematic and footprint review remains open.',width)
        y-=20
    else:
        title('Layer survey')
        nets=Counter()
        for net,layer,u,v,s,t,d in scene['tracks']:
            if layer==mode:nets[net]+=hypot(s-u,t-v)
        label(x,y,'Longest summed traces',10,'Bold')
        y-=19
        for name,length in nets.most_common(10):
            label(x,y,name[:26],9,'Body',soft)
            label(x+width,y,'%.2f mm'%length,9,'Mono',ink,'right')
            y-=15
        if not nets:
            y=paragraph(x,y,'No track segments. Review pads, fill and isolation on the X2 plot.',width)
        y-=18
        title('Routing key')
        y=paragraph(x,y,'Blue-green areas represent stored fills. Dark traces show routed centerlines at nominal width. Orange pads mark pin 1. Segment totals exclude planes, vias and joints.',width)
        y-=20
        y=paragraph(x,y,'All copper maps use a front projection, including B.Cu. Use the rear assembly page for a reflected view.',width)
        y-=22
    for title_s,desc in instructions[n][:1 if mode=='Drill' else 4 if mode in ('Front','Rear') else 2]:
        title(title_s)
        y=paragraph(x,y,desc,width,9.4)-21
    assert y>22,(n,mode,y)


def draw(scene,mode,idx,total):
    n=scene['name'];w=scene['width'];h=scene['height']
    back=mode=='Rear';fabrication=mode=='Drill';assembly=mode in ['Front','Rear']
    ly='B.Cu' if back else 'F.Cu' if assembly else mode
    desc='Profile and drill map' if fabrication else mode+' assembly' if assembly else 'Copper  /  '+mode
    c.bookmarkPage(str(idx));c.addOutlineEntry(desc,str(idx))
    box(0,H-10,W,10,accent)
    label(32,H-36,'MODULAR UPS     /     ROUTED ELECTRONICS     /     '+scene['rev'],10,'Bold',accent)
    label(32,H-72,n+'   ·   '+desc,25,'Bold')
    label(W-33,H-36,'ENGINEERING HOLD',12,'Bold',red,'right')
    label(W-33,H-57,'No fabrication, assembly or power',10,'Body',red,'right')
    stroke(32,H-90,W-32,H-90,line)
    stroke(32,47,W-32,47,line)
    label(32,26,n+'   /   PCB SHA-256   '+digest(SRC/BOARDS[n][1]/(n+'.kicad_pcb'))[:16]+'…    /    #69    /    mm    /    DO NOT SCALE',9,'Mono',soft)
    label(W-32,26,'%02d   /   %02d'%(idx,total),10,'Bold',ink,'right')
    width=W-380;height=H-250
    scale=min(width/w,height/h)
    x0=55+(width-w*scale)/2;y0=H-173-(height-h*scale)/2
    def pt(u,v):
        return x0+(w-u if back else u)*scale,y0-v*scale
    label(32,H-112,('REAR VIEW   /   MIRRORED LEFT TO RIGHT' if back else 'FRONT PROJECTION')+'    ·    DATUM  u=0, v=0  AT '+('UPPER RIGHT' if back else 'UPPER LEFT'),9,'Bold',soft)
    ax,ay=BOARDS[n][2:4]
    label(32,H-129,f'KiCad origin offset ({ax}, {ay}) mm   /   +u '+('left' if back else 'right')+'   /   +v down',10,'Body',soft)
    panel(scene,W-284,H-122,252,mode)
    box(x0,y0-h*scale,w*scale,h*scale,'#FBFCFD',ink,1.0)
    for a in range(0,w,5):
        x,y=pt(a,0)
        stroke(x,y+1,x,y+5)
        if a%10==0:label(x,y+9,a,7,'Mono',soft,'center')
    for b in range(0,h,5):
        x,y=pt(w if back else 0,b)
        stroke(x-5,y,x-1,y)
        if b%10==0:label(x-8,y-2,b,7,'Mono',soft,'right')
    for x,y,txt,ang,length in [(x0,y0-h*scale-22,str(w)+' mm',0,w*scale),(x0+w*scale+20,y0-h*scale,str(h)+' mm',90,h*scale)]:
        c.saveState();c.translate(x,y);c.rotate(ang)
        stroke(0,0,length,0);stroke(0,-4,0,5);stroke(length,-4,length,5)
        box(length/2-28,-6,56,14,'#FFFFFF')
        label(length/2,-3,txt,10,'Bold',ink,'center');c.restoreState()
    if not fabrication:
        if not assembly:
            for net,layer,polys in scene['zones']:
                if layer!=ly:continue
                path=c.beginPath()
                for points in polys:
                    path.moveTo(*pt(*points[0]))
                    for uv in points[1:]:path.lineTo(*pt(*uv))
                    path.close()
                c.setFillColor(HexColor('#B7DCD9'));c.drawPath(path,fill=1,stroke=0,fillMode=0)
            c.setLineCap(1)
            for net,layer,a,b,s,t,th in scene['tracks']:
                if layer==ly:stroke(*pt(a,b),*pt(s,t),accent,scale*th)
        depth=scene['layers'].index(ly)+1
    for net,u,v,d,hole,a,b in scene['vias']:
        if not fabrication and (assembly or not a<=depth<=b):continue
        x,y=pt(u,v)
        tint=drills['PTH' if b-a+1==len(scene['layers']) else f'{a},{b}']
        dot(x,y,scale*(hole if fabrication else d)/2,tint)
        dot(x,y,scale*hole*(.28 if fabrication else .5),'#FFFFFF')
    positions=[]
    for ref,g in scene['items'].items():
        pads=[]
        for pin,net,u,v,dx,dy,r,hole,faces,func in g['pads']:
            x,y=pt(u,v)
            if fabrication:
                if hole:
                    dot(x,y,hole*scale/2,drills['PTH' if pin else 'NPTH'])
                    dot(x,y,hole*scale*.36,'#FFFFFF')
                continue
            if not hole and ly[0] not in faces:continue
            tint=red if g['status']=='DNP' and assembly else '#F39024' if pin=='1' else '#9EB4C5' if assembly else '#304F67'
            c.setFillColor(HexColor(tint))
            c.roundRect(x-scale*dx/2,y-scale*dy/2,dx*scale,dy*scale,r*scale,fill=1,stroke=0)
            if hole:dot(x,y,hole*scale/2,'#FFFFFF')
            if pin or ref.startswith('H'):pads.append((x,y,dx*scale/2,dy*scale/2))
        if not assembly or not pads or (g['side']=='bottom')!=back:continue
        lo=min(x-a for x,y,a,b in pads);hi=max(x+a for x,y,a,b in pads)
        low=min(y-b for x,y,a,b in pads);high=max(y+b for x,y,a,b in pads)
        color=red if g['status']=='DNP' else accent if g['status']=='LAND' else ink
        c.setStrokeColor(HexColor(color));c.setLineWidth(.5)
        c.rect(lo-1,low-1,hi-lo+2,high-low+2,fill=0,stroke=1)
        if g['status']=='DNP':
            stroke(lo,low,hi,high,red,1.3)
        positions.append((0 if color==red else 1 if ref.startswith(('U','J','Q','D','X')) else 2,
                          ref,(lo+hi)/2,(low+high)/2,color))
    # Use horizontal and vertical baselines. Contract labels in congested rows.
    used=[]
    for rank,ref,x,y,color in sorted(positions):
        candidates=[]
        local=[(s,t,m,n) for s,t,m,n in used if abs(s-x)<80 and abs(t-y)<80]
        for sz in [8.3 if rank<2 else 7.4,6.5,5.6,4.8]:
            length=stringWidth(ref,'Bold',sz)+2
            for dx,dy in [(0,0),(0,-6),(0,6),(-9,0),(9,0),(0,-11),(0,11),(-16,0),(16,0),(-13,-11),(13,-11),(-13,11),(13,11),(0,18),(0,-18),(25,0),(-25,0),(0,26),(0,-26)]:
                for rot in [0,90]:
                    extent=(length/2,sz*.59)
                    a,b=extent[::-1] if rot else extent
                    u=max(x0+a,min(x0+w*scale-a,x+dx));v=max(y0-h*scale+b,min(y0-b,y+dy))
                    if any(abs(u-s)<a+m+.5 and abs(v-t)<b+n+.5 for s,t,m,n in local):continue
                    candidates.append((hypot(u-x,v-y)+rot/70-3*sz,u,v,sz,rot,a,b))
        assert candidates,(n,mode,ref)
        _,u,v,sz,rot,a,b=min(candidates)
        used.append((u,v,a,b))
        if hypot(u-x,v-y)>3:stroke(u,v,x,y,color,.7);dot(x,y,.9,color)
        box(u-a,v-b,a*2,b*2,color)
        c.saveState();c.translate(u,v);c.rotate(rot)
        label(0,-sz*.35,ref,sz,'Bold','#FFFFFF','center');c.restoreState()
    c.showPage()


def drawings(data):
    global c,W,H
    for n,scene in data.items():
        print(n,flush=True)
        W,H=landscape(A3) if scene['width']>scene['height'] else A3
        c=Canvas(str(OUT/n/'Drawing.pdf'),pagesize=(W,H),invariant=1,pageCompression=1)
        c.setTitle(f"{n} {scene['rev']} | Fabrication and assembly review | HOLD")
        modes=['Drill','Front','Rear']+scene['layers']
        for i,mode in enumerate(modes,1):draw(scene,mode,i,len(modes))
        c.save()


if __name__=='__main__':
    drawings(json.loads((ATLAS/'data.js').read_text().split('=',1)[1].rstrip(';\n')))
