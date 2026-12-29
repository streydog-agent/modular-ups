"""Flat patterns, forming and finished bore coordinates from registered geometry."""
from paper import *
from hashlib import sha256
from math import radians,hypot,sin,cos
import ezdxf


STOCK=by('SmallStock','ID')
FOLD=by('Folds','ID')
ZONES=by('Sections','ID')
HOLES=by('Features','ID')
BANDS=by('Segments','ID')
PARTS={(r['Assembly'],r['Instance']):r for r in rows('Exchange/StationParts')}
SMALL={q['ID']:q for q in rows('Cutouts')}
NOTES={
 'ST-01':'Form both walls to the section schedule. Join the doubler before tapping H03 and H04. Check the web between H19 and H20 after countersinking. Support both sides and gauge full-height drop.',
 'ST-02':'Keep both interrupted edges in register. Bend each pair of aligned runs together. Leave larger gaps free. Machine both cam shoulders Ø4.74 from the rear to 0.89. Protect the 0.31 lands.',
 'ST-03':'Keep all 16 vent slots open. Protect the ligaments with a relieved backup. Gauge the resistor straps before the FEC frame obstructs the front. Deburr towards a supported edge.',
 'ST-04':'Support seven exhaust slots. Check the 32 square fan pitch, grille, and the 0.26 nominal material below each fan head. Measure the special reduced head and inspect its entire bearing.',
 'ST-05':'Seat the heat spreader against both measured shell planes. Match the six straight-through bores to the tray. Keep the bonded face free of finish build-up and countersinks.',
 'ST-06':'Preserve the reliefs at both ends of the interrupted return. Gauge the Ø22.50 aperture after the bend. Confirm S9400 collar key, tab, shoulder and seal on actual stock.',
 'ST-07':'Finish hinge attachments in a fixture before reaming. Bond the Ø5.15 threaded insert in the Ø5.18 seat. Protect both barrel apertures. Verify the locked cover against the two cartridge axes.',
 'ST-08':'Match the two Ø1.64 holes to the supported leaf and rivet plates. Install the captive screw, washer and collar as a unit. Confirm swing, bearing and axial release before closing.',
 'ST-09':'Use the end-cap frame. Keep both 9.00 returns square, clear of wires and solder joints. Check closure at all five M2 seats before installing either timing cam.',
 'ST-10':'Make the short returns first in opposed tools. Restrain them in a split die during both long bends. Withdraw the mandrel axially. Grade the liner and cushions to the actual C502 case.',
 'ST-11':'Place behind ST-01 at the seat pair. Match only after joining and finishing. Tap M3 × 0.50 continuously through the two skins. Check projection, thread strength and board separation.',
}
TRIM=[
 'Check flat bearing behind the A switch. Confirm both Ø2.20 passages and the projected bolt heads through plug withdrawal.',
 'B switch only. Keep the 0.40 stock separate from SF-01. Check the short slotted heads against the pressure vent.',
 'After capturing the bridge screw neck, join inside its recess with three qualified pulse welds. Verify axial freedom.',
 'Stake in the retained boot screw recess. Preserve the reduced neck and full 6.10 release.',
 'Trap on the door screw under the collar. Check withdrawal, bearing and spring recovery under load.',
 'Fit the lead cover after inserting its M1.6 screws. Stake at the outer edge without binding the reduced shank.',
 'Insert after fitting both short inlet locks. Stake and gauge 2.65 withdrawal without loss of retention.',
 'Align the floor liner to the installed bearings. Keep every isolating edge intact. Inspect by transmitted light.',
 'Fit to the trunk region without trapping wires. Confirm contact to the spreader and no adhesive squeeze at the edges.',
 'Seat the axial stop ring to the measured collar key. Check orientation before exposing adhesive.',
 'Centre the dielectric on the FEC flange. Check bore alignment before torque. Reject torn or exposed edges.',
 'Measure free and closed seal thickness. Gauge both heads without assuming an enclosure or water rating.',
 'Form the liner to the inside of ST-10. Keep a 0.10 edge projection on both faces. Inspect every wrapped corner.',
 'Select to actual body dimensions and pressure. Keep the left end of C502 clear of case markings and sharp edges.',
 'Select to actual body dimensions and pressure. The opposite end has its own free and installed thicknesses.',
 'Use four measured side pads on each C502 support. Verify bearing, friction and lead strain independently.',
 'Match each shutter. Check drag at operating temperature and full travel. The dock allocation is included separately.',
 'Grade and clamp the full thermal land. Verify the installed pressure, film thickness and dielectric separation.',
 'Grade the TS9413 reaction shim. Do not bypass the shoe. Recheck pressure after temperature cycling.',
 'P2 upper bed. Verify contact along the insulation rib and its opposing support. Never load an adjacent ledge.',
 'Gauge both FEC thermal seats under their separate bands. Keep the aperture and tab bed free from trapped air.',
 'Confirm full bearing of each matching shoe and dielectric overlap. Grade to the occupied step before closing the loop.',
 'Match the formed spreader and verified switch tab. Inspect thermal continuity under the complete clamping stack.',
 'Match the loaded C502 sleeve. Maintain full contact below the clear vent corridor. Keep the pressure path insulated.',
]


def geometry(q):
    path=HOME/q['Path']
    assert sha256(path.read_bytes()).hexdigest()==q['SHA256']
    doc=ezdxf.readfile(path)
    audit=doc.audit()
    assert doc.units==4 and not audit.errors and not audit.fixes,path
    count=0
    for e in doc.modelspace():
        d=e.dxf
        assert d.layer=='CUT'
        count+=1
        name=e.dxftype()
        if name=='LINE':yield name,d.start.x,d.start.y,d.end.x,d.end.y
        elif name=='CIRCLE':yield name,d.center.x,d.center.y,d.radius
        elif name=='ARC':yield name,d.center.x,d.center.y,d.radius,d.start_angle,d.end_angle
        else:raise ValueError(name)
    assert count==int(q['Curves'])


def marks(b,features,X,Y,s,limits,edges):
    def at_edge(p,t):
        for a,c,k,l in edges:
            vx,vy=k-a,l-c
            u=min(1.,max(0.,((p-a)*vx+(t-c)*vy)/max(vx*vx+vy*vy,.00001)))
            if hypot(a+u*vx-p,c+u*vy-t)<2.62:return True
        return False
    rings=[(X(float(r['U'])),Y(float(r['V'])),max(float(r['D_mm']),float(r['SinkD_mm']))*s/2)
           for r in features]
    tags=[]
    for r,(x,y,a) in zip(features,rings,strict=True):
        laser=r['Operation']=='laser'
        if not laser:
            b.circle(x,y,float(r['D_mm'])*s/2,None,BLUE,.22)
            if float(r['SinkD_mm']):b.circle(x,y,a,None,BLUE,.13,[.9,.5])
        b.cross(x,y,min(a+.9,3.1),BLUE)
    x0,y0,x1,y1=limits
    for r,(x,y,a) in zip(features,rings,strict=True):
        pool=[]
        for angle in (38,142,-38,-142,65,115,-65,-115,0,180,90,-90):
            for add in (4.7,6.5,8.3,10.2,12.5):
                u,v=cos(radians(angle)),sin(radians(angle))
                p,t=x+(a+add)*u,y+(a+add)*v
                if not(x0<p<x1 and y0<t<y1):continue
                score=add+(40 if at_edge(p,t) else 0)
                for k,l,radius in rings+tags:
                    if hypot(k-p,l-t)<radius+2.55:score+=160
                    if k==x and l==y:continue
                    dot=(k-x)*u+(l-y)*v
                    if 0.<dot<a+add and abs((k-x)*v-(l-y)*u)<radius+.3:score+=28
                pool.append((score,p,t,u,v))
        score,p,t,u,v=min(pool)
        assert score<160,(r,score)
        b.line(x+a*u,y+a*v,p,t,BLUE,.15)
        b.circle(p,t,2.26,WHITE,BLUE,.16)
        b.text(p,t-.88,r['Hole'][1:],7.25,'Bold',BLUE,'center')
        tags.append((p,t,2.26))


def pattern(b,q,x,y,w,h,index=False):
    ref=q['ID']
    du,dv=float(q['WidthU_mm']),float(q['HeightV_mm'])
    s=min((w-20)/du,(h-20)/dv)
    x0=x+(w-du*s)*.5+2.
    y0=y+(h-dv*s)*.5+1.
    X=lambda a:x0+a*s
    Y=lambda a:y0+a*s
    for f in FOLD[ref]:
        a=X(float(f['U_mm']))
        v,t=Y(float(f['V0_mm'])),Y(float(f['V1_mm']))
        half=.5*float(f['BA_mm'])*s
        b.box(a-half,v,2*half,t-v,NOTE)
        b.line(a,v,a,t,RUST,.24,[2.,.95])
        label=f['Bend']
        b.text(a,t+1.2,label,7.4,'Bold',RUST,'center')
    edges=[]
    for k,a,c,d,*rest in geometry(q):
        if k=='LINE':
            edge=X(a),Y(c),X(d),Y(rest[0])
            edges.append(edge)
            b.line(*edge,INK,.28)
        elif k=='CIRCLE':b.circle(X(a),Y(c),d*s,None,INK,.28)
        else:
            lo,hi=rest
            b.paint(None,INK,.28)
            b.doc.arc(X(a-d),Y(c-d),X(a+d),Y(c+d),lo,(hi-lo)%360.)
    for f in BANDS[ref]:
        a=X(float(f['Mid_mm']))
        b.line(a,y0-.6,a,Y(dv)+.6,RUST,.22)
    b.dim(x0,y0,X(du),y0,val(du,4),y0-6.2)
    b.dim(x0,y0,x0,Y(dv),val(dv,4),x0-6.,True)
    if index:marks(b,HOLES[ref],X,Y,s,(x0-2,y0-1,X(du)+3,Y(dv)+4),edges)


def table(b,x,y,columns,data,gap=4.68,size=8.1):
    w=sum(d for _,d in columns)
    for n,row in enumerate([[t for t,_ in columns]]+data):
        a=x
        if not n or n%2==0:b.box(x,y-gap+.6,w,gap,DEEP if not n else MIST)
        for (_,d),v in zip(columns,row,strict=True):
            b.text(a+d*.5,y-gap*.61,v,size,'Mono' if n else 'Bold',
                   INK if n else WHITE,'center',limit=d-.6)
            a+=d
        y-=gap
    return y


def feature(f):
    v=lambda k:val(f[k],3)
    axis=next(('+' if float(f['D'+k])>0 else '−')+k for k in 'XYZ' if float(f['D'+k]))
    face=f['Finish']
    finish={'Through':'THRU','Match drill':'MATCH','Ream and bond':'REAM',
            'Rear Ø4.74 x 0.89':'R4.74','Tap M3 x 0.5 through backer':'M3'}
    return [f['Hole'][1:]+('*' if f['Operation']=='laser' else ''),
            *[v(k) for k in 'UVXYZ'],axis,v('D_mm'),finish.get(face,v('SinkD_mm')),
            v('Depth_mm'),v('Edge_mm'),v('ToBend_mm') if f['ToBend_mm'] else '–']


def main_panel(b,r,g):
    k=r['ID']
    count=len(HOLES[k])
    formed=PARTS[r['Assembly'],r['Component']]
    b.heading(k+'     /     '+r['Component'].replace('_',' '),
              f"{r['Stock']}    /    {val(r['t_mm'])} thick    /    {r['QtyKit']} per kit    /    {r['Path']}    /    {r['Loops']} loops    /    net flat {val(r['Area_mm2'],2)} mm²    /    trim {val(r['Cut_mm'],2)} mm",
              'FORM AND FINISH     /     REVIEW ONLY')
    b.line(209,17,209,259,LINE,.19)
    b.note(14,255,'01   /   Flat pattern')
    b.text(204,255,'U right   /   V up   /   lower left zero',8.6,'Plain',GREY,'right')
    pattern(b,r,15,91,188,158,True)
    b.line(14,88,204,88,LINE,.19)
    b.note(14,81,'02   /   Finished part')
    span=' × '.join(val(float(formed[c+'1_mm'])-float(formed[c+'0_mm'])) for c in 'XYZ')
    b.text(204,81,'X × Y × Z    '+span,8.6,'Bold',BLUE,'right')
    for j,(name,title) in enumerate((('Plan','Plan  X / Y'),('Front','Front  X / Z'),
                                      ('Side','Right  Y / Z'),('Axon','Pictorial'))):
        b.view(g[name],15+48*j,29,43,44,j==3)
        b.text(36.5+48*j,21,title,8.3,'Bold',GREY,'center')
    x,y=215,255
    b.note(x,y,'03   /   Entry coordinates after forming')
    b.text(406,y,f"{r['HolesPost']} finish    /    {r['HolesLaser']} in CUT",8.4,'Bold',BLUE,'right')
    y-=6.2
    if count:
        columns=[('H',9),('U',17),('V',17),('X',17),('Y',17),('Z',17),('IN',11),
                 ('Ø',14),('Seat',15),('Depth',15),('Edge',19),('Fold',19)]
        y=table(b,x,y,columns,[feature(f) for f in HOLES[k]])-4.8
        y=b.wrap(x,y,189,'* in CUT. Blue rings are post operations. IN points into the work. Seat gives 90° mouth Ø or operation. R means rear counterbore. Edge and Fold are net margins.',8.45,3.95,GREY)-1.5
    else:y=b.wrap(x,y,184,'Keep the profile solid at the cutter. Use the forming or matching instructions below.',9.4)-5.
    y-=1.5
    b.note(x,y,'04   /   Forming order')
    y-=6.
    if FOLD[k]:
        t=FOLD[k][0]
        columns=[('Set',10),('Bend',14),('Sense',16),('U axis',20),('V start',20),('V end',20),
                 ('Outside',20),('Ri',13),('K',12),('BA',16),('BD',16),('V die',13)]
        y=table(b,x,y,columns,[[f['Setup'],f['Bend'],f['Sense'],*[val(f[a],4) for a in
                ('U_mm','V0_mm','V1_mm','Outside_mm','Ri_mm','K','BA_mm','BD_mm','ToolV_mm')]]
                for f in FOLD[k]])-4.5
        y=b.wrap(x,y,187,'All turns 90°. Amber shows developed allowance. Bend on the dashed axis, with UP towards the viewer. Use Sections.csv for each flange run.',8.5,4.05,GREY)
    else:
        y=b.wrap(x,y,184,'No bends. Keep flat and support the entry face throughout finishing.',9.5,4.75,GREY)
    y-=4
    b.note(x,y,'05   /   Inspection')
    y=b.wrap(x,y-5.7,187,NOTES[k],9.55,4.5)-1.5
    assert y>14,(k,y)
    if y>57:
        b.line(x,y-1,405,y-1,LINE,.2)
        b.note(x,y-8,'Assembly coordinates     /     '+r['Assembly'])
        b.text(x,y-14,'Lower XYZ     '+'    '.join(val(formed[t+'0_mm'],4) for t in 'XYZ'),9.3,'Mono',BLUE)
        b.text(x,y-20,'Upper XYZ     '+'    '.join(val(formed[t+'1_mm'],4) for t in 'XYZ'),9.3,'Mono',BLUE)
        y=b.wrap(x,y-28,178,'Use the named STEP child for final shape. Verify cutter compensation, material and finished dimensions on a sample. No automatic drill programme is implied.',9.05,4.4,GREY)
    if y>86 and ZONES[k]:
        b.note(x,y-7,'Flange schedule     /     local outside heights')
        table(b,x,y-13,[('Section',18),('V start',20),('V end',20),('Left',20),('Right',20),
                        ('Lip L',20),('Lip R',20)],[[val(z[c]) for c in ('Section','V0_mm','V1_mm','LeftH','RightH','LeftLip','RightLip')] for z in ZONES[k]])
    b.end('Millimetres   /   Do not scale   /   Use the DXF CUT layer only   /   See Features.csv for exact locations, Folds.csv for setup and Sections.csv for local returns')


def small(b,i,r):
    k=r['ID']
    item=STOCK[k][0]
    x,y=14+200*(i%2),140-123*(i//2)
    b.register(x,y,192,k,r['Component'],
               item['Method'].upper()+'     /     KIT '+item['QtyStationKit']+'     DOCK '+item['QtyLoadDock'])
    pattern(b,r,x+4,y+4,87,93)
    b.line(x+94,y+6,x+94,y+100,LINE,.18)
    a=x+99
    b.note(a,y+98,'Stock and installed gauge')
    b.text(a,y+91,r['Stock'],10,'Bold',INK,limit=89)
    b.text(a,y+84,'Cut   '+item['CutGauge_mm']+'     /     Seated   '+item['Installed_mm'],9.3,'Bold',BLUE)
    b.line(a,y+78,x+187,y+78,LINE,.2)
    for j,(what,n) in enumerate([('Source',item['Source']+' / '+item['SourceInstance']),
                                  ('Net area',val(r['Area_mm2'],3)+' mm²'),
                                  ('Cut length',val(r['Cut_mm'],3)+' mm'),
                                  ('Loops',r['Loops'])]):
        b.text(a,y+71-j*6,what,8.6,'Bold',GREY)
        b.text(a+25,y+71-j*6,n,8.6,'Mono',INK,limit=63)
    end=b.wrap(a,y+42,87,TRIM[int(k[3:])-1],9.4,4.9)
    assert end>y+12.,(k,end)
    b.text(a,y+6.4,r['Path'],8.2,'Mono',PETROL,limit=87)


def loop(b,ref,y):
    r=SMALL[ref]
    bends=BANDS[ref]
    x=14
    b.box(x,y,392,118,None,LINE)
    b.box(x,y+106,392,12,SOFT)
    b.box(x,y+106,23,12,DEEP)
    b.text(x+11.5,y+110.6,ref,9.5,'Bold',WHITE,'center')
    b.text(x+27,y+110.3,r['Component'],11,'Bold',INK)
    b.text(401,y+110.7,'301 QH   /   t 0.15    •    Ri 0.395    •    K 0.42    •    '+r['QtyKit']+' EA',8.5,'Bold',PETROL,'right')
    b.text(19,y+97,bends[0]['SourceInstance']+'    /    '+r['Path'],9,'Bold',INK)
    pattern(b,r,17,y+60,174,34)
    a=189
    col=[('Bend',14),('Start',22),('Axis',22),('End',22),('Turn °',22),
         ('Sharp U',22),('Sharp V',22),('X',18),('Y',18),('Z',18)]
    table(b,a,y+97,col,[[f['Bend'],*[val(f[k],4) for k in ('Start_mm','Mid_mm','End_mm','Turn_deg','SharpU','SharpV','X','Y','Z')]] for f in bends],gap=5.2)
    poly=[tuple(float(q['Sharp'+t]) for t in 'UV') for q in bends]
    u,v=zip(*poly)
    s=min(59/(max(u)-min(u)),42/(max(v)-min(v)))
    U=lambda t:53+s*(t-.5*(max(u)+min(u)))
    V=lambda t:y+32+s*(t-.5*(max(v)+min(v)))
    for (u0,v0),(u1,v1) in zip(poly[-1:]+poly[:-1],poly):
        b.line(U(u0),V(v0),U(u1),V(v1),GREY,.34)
        b.circle(U(u1),V(v1),.62,PETROL)
    b.line(U(0),V(poly[0][1])-3,U(0),V(poly[0][1])+3,RUST,.34)
    b.tag(U(poly[0][0])+2.9,V(poly[0][1]),'1',PETROL,2.3,7.5)
    b.note(89,y+50,'Neutral line')
    b.wrap(89,y+43,90,'Start at the lower seam and travel in +U. Mark signed rotations in this local U / V plane. Positive turns go counterclockwise. Sketch joins virtual sharp corners only.',9.05)
    b.note(a,y+30,'Joint   /   '+('SB-02' if ref in ('SF-25','SF-26') else 'SB-01'))
    b.wrap(a,y+23,203,'Form over matched tooling with coupon correction for springback. Butt at the lower seam. Centre the separate lap piece across it and qualify the pulse joint off the sensor. Gauge pressure, insulation, edge clearance and repeatability.',9.3,4.65)


def laps(b):
    for j,k in enumerate(('SB-01','SB-02')):
        q=SMALL[k]
        x=14+200*j
        b.register(x,17,192,k,'Butt joint doubler','SLIT    /    '+q['QtyKit']+' EA')
        pattern(b,q,x+5,22,88,90)
        a=x+98
        b.note(a,113,'Thermal strap accessory')
        b.text(a,105,'301 stainless quarter hard    /    0.15',9.7,'Bold',INK)
        names='SF-27, SF-28 and SF-29' if not j else 'SF-25 and SF-26'
        b.wrap(a,96,88,'One per '+names+' loop. Centre along width. Overlap each side of the butt equally. Keep the joint, weld splash and heat clear of cable, bed and sensing parts.',9.3)
        b.text(a,48,'Lap per end   '+val(float(q['WidthU_mm'])/2)+' nominal',9.3,'Bold',BLUE)
        b.text(a,26,q['Path'],8.4,'Mono',PETROL)


def book(path):
    data=getviews(path)
    b=Sheets('Fabrication','Station  /  Sheet parts, shims and bands','ST')
    for q in rows('Sheets'):main_panel(b,q,data[q['ID']])
    titles=['Latch cheeks and captive clips','Retainers and floor insulation',
            'Seat films, collar ring and seals','Capacitor lining and cushions',
            'Slide friction, thermal pads and sensor shims','Thermal interface blanks']
    for m,title in enumerate(titles):
        b.heading(title,'One file per article.   Cut to the free gauge.   Installed thicknesses are trial selections under load.   See SmallStock.csv for normals and the audit under Cutouts.csv.',
                  'SECONDARY PATTERNS     /     REVIEW ONLY')
        for i in range(4):small(b,i,SMALL[f'SF-{1+4*m+i:02d}'])
        b.end('Millimetres   /   Do not scale   /   DXF contours control   /   Keep release backing outside finished gauges   /   Check both stations and Load allocations')
    for m,title in enumerate(('Resistor bands','Barrel and capacitor bands','P2 band and strap doublers')):
        b.heading(title,'Strip 2.20 wide.   Bend positions along the developed length.   XYZ at virtual intersections in the installed example.   See Segments.csv and Supports.md.',
                  'THERMAL CONTACT     /     REVIEW ONLY')
        loop(b,f'SF-{25+2*m}',140)
        if m==2:laps(b)
        else:loop(b,f'SF-{26+2*m}',17)
        b.end('Millimetres   /   Do not scale   /   Bends on drawings only   /   Qualify surface pressure, retention and insulation before accepting the article')
    assert b.num==20
    b.close()


if __name__=='__main__':book(Path(sys.argv[1]))
