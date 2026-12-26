"""Regenerate mating sheets, passive coupon matrix, trim profiles and decision tables."""
from prints import *
from joint import interface
from build import code_model, cull
CI=D.parent/'dock-interface'
PR=D.parent/'housing-process'
def dock_views():
    c=new(D/'Interface.pdf','M01 common dock geometry')
    frame(c,'DM-01','Dock orientation and receiver limits','Mechanical interface    /    common planes')
    def face(x,y,rev,subtitle,mark):
        txt(c,x,y+280,subtitle,11,TEAL,'Bold')
        K=2.36
        def Y(t):return x+K*(174-t if rev else t)
        def Z(t):return y+K*t
        def block(p,q,w,h,r,col,fill=0):
            c.setStrokeColor(HexColor('#'+col));c.setFillColor(HexColor('#'+col));c.setLineWidth(.95)
            c.roundRect(min(Y(p),Y(p+w)),Z(q),K*w,K*h,K*r,fill=fill)
        block(7,9,160,88,2,SLATE)
        block(35,15,104,78,5,TEAL)
        block(40,20,94,68,.6,TEAL)
        block(42,22,90,64,5,SLATE)
        block(17,31,15,19,.6,SLATE)
        for j in range(4):
            c.setStrokeColor(HexColor('#'+AMBER));c.circle(Y(24.5),Z(34.5+j*4),2.5)
        txt(c,Y(24.5),Z(54),'1-4',8,AMBER,'Bold','center')
        for j,(p,q,r) in enumerate(P['guides_y_z_r'],1):
            c.setStrokeColor(HexColor('#'+DARK));c.circle(Y(p),Z(q),K*(r+2))
            c.circle(Y(p),Z(q),K*r)
            line(c,Y(p)-20,Z(q),Y(p)+20,Z(q),SLATE,.4)
            line(c,Y(p),Z(q)-20,Y(p),Z(q)+20,SLATE,.4)
            txt(c,Y(p),Z(q+10),'G'+str(j),8,DARK,'Bold','center')
        for p,q in product(P['stop_y'],P['stop_z']):block(p,q,7,7,1.4,DARK,1)
        for p in (2.5,167):block(p,53,4.5,14,.5,AMBER,1)
        for lbl,t in [('90 x 64',59),('No physical cavity map',51),('C10-78165'+mark+'-1000',43)]:
            txt(c,Y(87),Z(t),lbl,10,SLATE,'Bold','center')
        dimension(c,min(Y(35),Y(139)),Z(3),max(Y(35),Y(139)),Z(3),'104')
        dimension(c,x+K*179,Z(15),x+K*179,Z(93),'78')
        txt(c,x,y-18,('Y decreases to the right' if rev else 'Y increases to the right')+'     /     Z increases upwards',9)
    face(66,423,False,'B mating  /  A rear     •     look toward -X','1')
    face(655,423,True,'A mating  /  B rear     •     look toward +X','0')
    line(c,34,380,W-34,380,PALE)
    txt(c,35,353,'SEAM COORDINATES   /   DATUM B = X0',11,TEAL,'Bold')
    rows=[('G1','Y23   Z79','Pilot Ø8.40, sleeve Ø9.00'),('G2','Y151   Z28','Pilot Ø6.80, sleeve Ø7.40'),('Stops','Y11, 156   Z16, 85','7 x 7 corner positions, depth 4'),('Main','Y42   Z22','90 x 64 supplier reserve, R5'),('Port','Y41   Z21','92 x 66 aperture, R5'),('Clock','Y24.5   Z34.5','Pitch +4 in Z, Ø2.30 proxy'),('Latch','Y2.5, 167   Z53','4.5 x 14 cartridge ends'),('Seal','Y36   Z16','102 x 76 x 3.5 rim on B')]
    for j,row in enumerate(rows):
        y=324-25*j
        if j%2==0:rect(c,34,y-7,509,24,FOG)
        for t,v in enumerate(row):txt(c,[43,118,270][t],y,v,9.5,DARK,'Bold' if t==0 else 'Sans')
    txt(c,588,353,'AXIAL STACK   /   NO SUPPLIER FLOAT CREDIT',11,TEAL,'Bold')
    for j,n in enumerate(['J106 and J105B look right. J105A and J107 look left. Front C = Y0. Feet A = Z0.',
                         'A front is +2.00. B front is -2.00. Main field origin and float fasteners are held.',
                         'Taper tip +3.25, land end +1.75. A nose projects to -1.50. Allow 0.25 nominal timing.',
                         'Rear clearance 22 per source insert. Opposed backs leave 30 for all four tees.',
                         'Clock sidecar is separate. Keep its return isolated. Rear views define orientation only.',
                         'Latch return spans X9 to 11.5. Inspect parked with 2.5 outward travel, then 1 pull.',
                         'Set X0 at the seated stops. Face seal spans -1 to +1. Confirm back seal separately.',
                         'Guide axes ±0.05, radii ±0.02. Stops and lands ±0.03. Inspect after finish.']):
        txt(c,588,324-25*j,n,10)
    rect(c,34,70,W-68,48,FOG)
    txt(c,49,91,'Installed chain     •     head 80     +     86 per source     +     26 coded cap     =     364 overall at three stations. Every unit stands on its own feet.',11,DARK,'Bold')
    c.showPage();c.save()
    c=new(CI/'Fixture.pdf','Inert two-station fixture dimensions')
    frame(c,'DM-02','Two-station inspection fixture','Dock interface    /    nonfunctional gauges')
    ox,oy,k=172,236,2.15
    def X(x):return ox+x*k
    def Y(y):return oy+y*k
    def plate(x,y,w,h,col,title):
        rect(c,X(x),Y(y),w*k,h*k,col)
        txt(c,X(x+w/2),Y(y+h/2),title,10,WHITE,'Bold','center')
    plate(-42,-22,332,218,'D7E4E7','')
    for i in (0,86):
        plate(4+i,7,78,160,SLATE,'SOURCE 0'+str(i//86+1))
        for x in (10,58):
            for y in (18,132):plate(x+i,y,18,24,DARK,'')
    plate(-12,7,8,160,TEAL,'');plate(176,7,22,160,AMBER,'J107');plate(258,7,8,160,TEAL,'')
    for v in [0,86,172,254]:
        line(c,X(v),Y(-9),X(v),Y(183),DARK,1)
        txt(c,X(v),Y(186),'X'+str(v),9,DARK,'Bold','center')
    dimension(c,X(-42),Y(204),X(290),Y(204),'332')
    dimension(c,X(-49),Y(-22),X(-49),Y(196),'218')
    for x in (0,86):dimension(c,X(x),Y(-12),X(x+86),Y(-12),'86')
    for X0,Y0,label in [(-8,0,'A blank'),(187,0,'Cap'),(262,0,'B blank')]:txt(c,X(X0),Y(Y0),label,8,TEAL,'Bold','center')
    txt(c,833,663,'DATUM TRANSFER',11,TEAL,'Bold')
    y=638
    for n in ['Base X -42 to 290 and Y -22 to 196. Use an 8 thick flat plate below Z0. Height over support with plate is 120.',
              'Source feet start X10 and 58 per station, Y18 and 132. Each foot is 18 x 24. Stand the loose B cover on an 8 x 157 x 10 block at X258, Y8.',
              'Face centres at Y87 Z54. Gauge guide axes and both stop diagonals per DM-01. Record both hook strokes independently.',
              'Coded end is for identification only. The plain guards contain no codes or contacts. Cover A uses the earlier parked latch envelope.',
              'Fixture flatness target 0.05. Control differential foot height within 0.12. Shim beneath the feet, never at the connector.']:
        y=section(c,833,y,n,308,10.5,SLATE,15)-13
    rect(c,34,69,W-68,95,FOG)
    txt(c,49,140,'INERT EVIDENCE    /    SEPARATE APPROVAL REQUIRED',11,AMBER,'Bold')
    section(c,49,116,'Check only authorized nonconductive gauges. Do not connect cells, real converters, the controller, the inverter or test supplies. Stop for binding, wet faces, skew, any rear obstruction or a single accepted latch. Preserve left / right photographs, force versus travel, pilot order and rejected-mate records. Continuity checks require a separate isolated passive fixture and signed stage limits.',1082,10.6,DARK,16)
    c.showPage();c.save()

def matrix():
    aliases=['SRC_SUM','BUS_RET','AUX12','AUX_R','CANH','CANL','RUN_A+','RUN_A-','RUN_B+','RUN_B-','HEALTH_F','HEALTH_R','DOCK_F','DOCK_R','NC','NC']
    rows=[]
    for i,name in enumerate(aliases):
        code=('P'+str(i+1)) if i<4 else 'S'+str(i-3)
        A='C10-781685-021' if i<4 else 'ZH-795850-161' if i<14 else 'none'
        B='C10-781690-021' if i<4 else 'C10-780107-161' if i<14 else 'none'
        through=('Series healthy and both B contacts' if i==10 else 'Series both A contacts' if i==12 else 'independent through' if i<14 else 'empty')
        end='blind empty' if i<4 else '120 ohm pair' if i<6 else 'empty' if i<10 or i>=14 else '2200 ohm pair' if i<12 else '3320 ohm pair'
        rows.append([code,name,A,B,through,end,'empty','supplier drawing required','HOLD'])
    for i,n in enumerate(['CLK5_ISO','CLK_A','CLK_B','CLK_R_ISO']):
        rows.append([f'CLK.{i+1}',n,'cassette','cassette','independent through','120 ohm pair' if i in (1,2) else 'empty','empty','Y24.5 Z'+str(34.5+4*i)+' proxy','HOLD'])
    output(CI/'Continuity.csv','alias function J105A J105B_J106 through J107 both_blanks cavity release',rows)
    tests=[]
    for state in ('coded','A cover','B cover','absent','codes swapped','short','wrong orientation'):
        for front,rear,seat,lock in product([0,1],repeat=4):
            accept=(state=='coded' and all((front,rear,seat,lock)))
            tests.append([state,front,rear,seat,lock,'eligible for further proof' if accept else 'BLOCK','HOLD'])
    assert sum('eligible' in r[5] for r in tests)==1
    output(CI/'ProofCases.csv','tail front_AB rear_AB face_seated captive_lock screen release',tests)

def dxf(path,wires):
    # AutoCAD R12. Closed 2D cutting loops in millimetres. No kerf compensation.
    data=['999','M01 mm INERT REVIEW ONLY HOLD','0','SECTION','2','HEADER','9','$ACADVER','1','AC1009','0','ENDSEC','0','SECTION','2','ENTITIES']
    for j,nodes in enumerate(wires):
        layer='PROFILE' if not j else 'WINDOW'
        data+=['0','POLYLINE','8',layer,'66','1','10','0','20','0','30','0','70','1']
        for x,y in nodes:data+=['0','VERTEX','8',layer,'10',str(round(x,5)),'20',str(round(y,5)),'30','0']
        data+=['0','SEQEND','8',layer]
    path.write_text('\n'.join(data+['0','ENDSEC','0','EOF','']))

def flats(a):
    out=a.shop/'profiles'
    out.mkdir(exist_ok=True)
    rows=[]
    for l in a.lines.values():
        if l.code not in ['S13','S20','H20','S26','D17','S28','S24','H10','H16','S06','H07','S07','S08','S03','H03','H04']:continue
        s=l.shapes[0];bb=bounds(s)
        ax={'D17':0,'S24':0,'S03':0,'H03':0,'H04':0,'H10':0,'S07':1,'S08':1}.get(l.code,2)
        i,j=[q for q in range(3) if q!=ax]
        faces=[f for f in s.Faces if abs(f.normalAt(0,0)[ax])>.99999 and abs(bounds(f)[ax]-bb[ax])<1e-4 and abs(bounds(f)[ax+3]-bb[ax])<1e-4]
        assert len(faces)==1,(l.code,len(faces))
        face=faces[0]
        wires=[face.OuterWire]+[w for w in face.Wires if not w.isSame(face.OuterWire)]
        loops=[]
        for wire in wires:
            pts=wire.discretize(Deflection=.005)
            assert (pts[0]-pts[-1]).Length<1e-5
            loops.append([(p[i]-bb[i],p[j]-bb[j]) for p in pts[:-1]])
        dxf(out/(l.code+'.dxf'),loops)
        rows.append([l.code,'XYZ'[i]+'XYZ'[j],bb[i],bb[j],len(wires),round(face.Area,4),'HOLD'])
    dxf(out/'S23.dxf',[[(0,0),(54.3,0),(54.3,67),(0,67)]]) if a.name=='source' else None
    if a.name=='source':rows.append(['S23','wrap stock',0,0,1,3638.1,'HOLD'])
    output(out/'Index.csv','item axes X_origin Y_origin loops area_mm2 status',rows)

def estimate(a):
    # Budget scenarios only. No quote or external transaction.
    rows=[]
    mult=3 if a.name=='source' else 1
    for k,l in a.lines.items():
        factor=1
        if l.category=='BUY':basis='RFQ allowance'
        elif k in ['S13','S20','H20','S26','D17','S24','S28','S23','S06','H07','S07','S08','H10','S03','H03','H04']:
            basis='profile and deburr'
            if k not in ['D17','S26']:factor=.72
        elif k in ['H08','H09','S10','S11','S12','S21','S22','S25','S29','S30']:
            basis='cut stock with jig'
            factor=.62
        elif k in ['S01','S02','S04','S05','H01','H02','H05','H06']:
            basis='CNC rail or plate'
            factor=.85
        else:basis='small custom feature'
        q=len(l.shapes)*mult
        rows.append([k,basis,q,l.price,round(l.price*q,2),factor,round(l.price*q*factor,2),round(.7*l.price*q,2),round(1.8*l.price*q,2),'HOLD'])
    output(PR/(a.name+'.csv'),'item basis kit_qty unit_USD baseline_USD alternate_factor alternate_USD low_USD high_USD status',rows)

def traveler(a):
    rows=[]
    for k,l in a.lines.items():
        rows.append([k,len(l.shapes),l.stage,'','', '', '', '', '', '', 'HOLD'])
    output(a.shop/'Traveler.csv','item per_unit stage serial_lot drawing_revision gauge_ID result attached_evidence operator date release',rows)

if __name__=='__main__':
    dock_views()
    matrix()
    for name in ['source','controller']:
        a=code_model(name).make()
        flats(a);estimate(a);traveler(a)
