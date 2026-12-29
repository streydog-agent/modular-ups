"""Registered detail drawings with true CAD hidden edges and local dimensions."""
from plates import frame,by,vec,title
from drawing import *
from pathlib import Path
import json,sys
from math import pi

PAGES=[
 ('Four mounting shoes','LD-59-1 LD-59-2 LD-59-3 LD-59-4'),
 ('Case registration and reaction posts','LD-72-1 LD-72-2 LD-72-3 LD-72-4'),
 ('Transfer arm and lock key','LD-01 LD-02 LD-02R LD-03'),
 ('Switch seats and roof anchors','LD-04 LD-05 LD-05T LD-82'),
 ('Carrier frame and cable combs','LD-07 LD-08 LD-09 LD-10'),
 ('Remote control keeper and glands','LD-58 LD-63 LD-64 LD-69'),
 ('Fuse service fittings','LD-86-1 LD-86-2 LD-87 LD-88S'),
 ('Harness restraints and switch boots','LD-89 LD-90 LD-91 LD-68'),
 ('Encapsulation and sliding jackets','LD-92 LD-93 LD-94-1 LD-94-2'),
 ('DC terminal shield','LD-96 LD-97 LD-98 LD-129'),
 ('Local rocker guard','LD-100 LD-101 LD-102 LD-128'),
 ('Frame connection and protective bond','LD-135'),
]
N={
 'LD-01':('Four blind M4 x 0.7. Front pair Y0, X8 / 23, Z8.6 to depth 6.3. Top pair Z11, X8 / 23, Y11.5 to depth 6.6.',
          'Top pair only, deburr to Ø4.60 x 90° before seating the screws. See Heads.csv. Keep the four bores separate.'),
 'LD-02':('M4 blind depth 6.9 at X8.5, Z6.5 / 21.5 from Y0. Keeper Ø6.50 and clearance Ø3.30 at Y69, Z8 / 24.',
          '90° seat to Ø6.65 from X19.25. Preserve the 5 mm outer web. Fit both captive screws before staking keepers.'),
 'LD-02R':('Turn OD6.50. Bore Ø3.80 through. Length 7.15 including 2.15 extension inside the transfer arm.',
            'Fit flush at X-12.75 in the assembly. Check 2 AF key access and full thread release. Retain with a controlled stake.'),
 'LD-03':('M3 x 0.5 through from X0 at Y13, Z8 / 24. Ø2.90 through roof at X7.95, Y4 / 22.',
          'Face against the INV guard only. Plate remains attached when the offset bracket moves to the station.'),
 'LD-04':('M4 x 0.7 through on Y7, Z5 / 25. Two Ø3.90 pilots at Y54, Z4 / 26 project 4.2 from the 3.0 web.',
          'Locate S90007 from the right. Weld to the partition with the screws removed. Reface pilot shoulders after joining.'),
 'LD-05':('M4 x 0.7 through at X9.5 / 29.5, Y7. Two Ø3.90 pilots at X8.5 / 30.5, Y54 project 4.2 from the 2.0 web.',
          'Join LD-05T at the negative X edge. Check rear clearance of both screw tips and complete engagement after seating.'),
 'LD-05T':('M2.5 x 0.45 through X at Y15.5 / 50.5, Z8.65. Match the LD-70 post-form drills.',
            'Weld square to LD-05. Face before tapping. Mount as a cassette with S90008 prewired.'),
 'LD-07':('Turn Ø4.40 shoulder to X5.45. Ø2.24 pilot length 1.24. Tap M2.5 x 0.45 from X0 to 4.45 blind.',
          'Keep OD at most 4.45. Eccentricity at most 0.03. Confirm thread life, screw tip recess and separation to copper at all holes.'),
 'LD-08':('Eleven Ø1.75 exits, Y1.70. Four Ø2.90 supports and two 90° seats Ø5.58 on Ø2.90. Use Surfaces.csv for exact axes.',
          'Mill from both sides. Preserve the 1.20 top rim and open remote slot. Verify all wire edges and four asymmetric pilots.'),
 'LD-09':('Ten Ø1.15 through X and one Ø1.46 at Z15.25 for W8. Common Y1.30. Individual heights in Surfaces.csv.',
          'Thread jackets before terminating. Fit without side load on any soldered pad. Verify strain retention on conditioned samples.'),
 'LD-10':('Two Ø1.15 at X4.68, Y2.60 / 6.10 through Z. Gauge the 0.115 residual nominal lip on the open edge.',
          'Mould on gauge pins if machining tears the lip. Back with the fitted tray and bond continuously. Reject splits.'),
 'LD-58':('Blind M3 depth 6.30 at X8.45 / 15.45, Y9.60 from Z0. M2 depth 4 at X2.05, Y1.95 / 6.55 from Z16.70.',
          'Upper tapped ledge has 1.0 drill relief. Round wire tunnel R0.95 at its inner transitions. Keep the flange clearance cut.'),
 'LD-63':('Two Ø2.35 through Z at X1.85, Y9.40 / 14.00. Seat flat against the post bridge.',
          'Retain the plug shoulder under its broad cheek. Verify housing fit, locking feature and independent jacket pull.'),
 'LD-64':('Two Ø1.144 through X at Y1.75, Z1.47 / 3.97. Prethread RC1 and RC2 before terminating J402.',
          'Final installed dimensions include compression. Fit into the backstop with no loose flash against wires.'),
 'LD-68':('Supplied sleeve shown at recovered ID2.90, OD3.70, length 7.84 along each barrel.',
          'Measure barrel after crimp. Accept only rated insulation. Verify heating procedure away from the switch and adjacent jackets.'),
 'LD-69':('Fitted OD6.30 x 11.30. Pair of Ø1.448 ways at 2.4476 pitch, centred symmetrically in end face.',
          'Prethread or slit and close in fixture. Seal the actual two-wire gland under an approved compression and retention test.'),
 'LD-72-1':('Top round seat Ø4.20 x 3.50 deep. Centre X10.50, Y6.00. Gauge depth from finished top.',
            'Weld to both web ends in a coplanar fixture. Preserve full 18 x 9 contact footprint and roof clearance.'),
 'LD-72-2':('Top slot 4.20 x 5.60 x 3.50 deep along Y. Midpoint X10.50, Y6.00. Ends R2.10.',
            'Secondary pilot at Y171 in S01. Keep slot axis square to the round datum. Finish both seats in one setup.'),
 'LD-72-3':('Keep the 0.5 and 86.5 assembly elevations. Local relief X0 to 5.15, Y5.70 to 9, Z1.05 to 35.50.',
            'Stop the relief short of the sole. Back the thin web in machining. Preserve the 5.5 x 7 pressure land.'),
 'LD-72-4':('Two M2.5 x 0.45 at X6, Z23.5 / 70.5. Tap 7.2 deep from Y10. Leave full blind floors.',
            'Rear carrier brace. Preserve both 8 x 8 contact patches. Check flatness after joining and after bolt torque.'),
 'LD-82':('Central M2.5 x 0.45 through Z. Finish the 90° entry with the fitted LD-83. Ø3.98 at boss top.',
          'Recheck 5.26 major-diameter length below seat. Gauge bottom clearance and concentricity after tapping.'),
 'LD-86-1':('Two M2 x 0.4 from Y0, depth 3.90 at X2.40, Z3 / 19. Locate to the fuse panel in the welding fixture.',
            'Preserve 0.60 closed bottom. Gauge actual head, tooth engagement and tightening torque.'),
 'LD-86-2':('Two M2 x 0.4 from Y0, depth 3.90 at X2.30, Z3 / 19. This rail is 0.15 wider than LD-86-1.',
            'Gauge the 0.60 bottom. Inspect the holder key and service tool path after welding.'),
 'LD-87':('Turn Ø4.0. M2 x 0.4 through. Finish paired 90° seat with the 0.8 lid. Open Ø2.68 entry to Ø2.70 per Heads.csv.',
          'Join to LD-12 before mounting the socket. Gauge the gap behind the lid and check the screw cannot bottom.'),
 'LD-88S':('Special shallow 90° head Ø3.60 with 0.20 rim. Thread M2 x 0.4. Length 4 including head. 1.30 AF x 0.75 deep.',
           'Turn from qualified screw stock. Verify proof torque, recess strength and flush mounting in LD-88.'),
 'LD-89':('Cast to P1 and DCN installed paths. Spool-edge 0.80 channel in 4.65 body. Bottom seal overhang 2.20.',
          'Fit to LD-70 passage. Dress each end square to its wire tangent. Trial 2 to 4 percent squeeze.'),
 'LD-90':('Mould on DCN and INV48_P jacket gauges. Use split tool against LD-85. 0.80 edge capture.',
          'Trial 2 to 4 percent squeeze. Preserve tangency of both wear sleeves and inspect for edge contact throughout travel.'),
 'LD-91':('Fit around the STOP conductor in the 0.80 wall opening. Capture on both sides. Keep the lead centred.',
          'Trial 2 to 4 percent squeeze. Check release force under temperature and after shock.'),
 'LD-92':('Cast over P2 and the exposed DCN window. Preserve the uncut return conductor and stress-free branch angle.',
          'Close tool on the registered wires after joint inspection. No voids, masked metal, pinched insulation or hard flash.'),
 'LD-93':('Cast around both FEC tag laps. Ø9.30 gauge at Y100.45 in S01, extending 9.05 toward +Y.',
          'Retain service envelope and full conductor bend. Verify holder material, cure temperature and void-free insulation.'),
 'LD-94-1':('FEP, ID3.455 and OD4.055 at finished fit. Cut 27.6079 along centre. Form to DCP bend before termination.',
            'Between X-97.25 and -124.60 in S01. Capture against axial movement. No heat on installed conductors.'),
 'LD-94-2':('FEP, ID3.455 and OD4.055 at finished fit. Cut 27.4393 along centre. Form on the DCN mandrel.',
            'Between X-97.25 and -124.60. Check for rub at the OEM handle ends through the full stroke.'),
 'LD-96':('Turn 6.00 OD x 3.455 ID x 5.00 true length. Slit lengthwise. Centre on the sloping bores in LD-97 and LD-98.',
          'DCP at +7° toward +Y from +Z. DCN at -4°. Gauge squeeze, retention, seal and exit radius on actual jackets.'),
 'LD-97':('M2.5 x 0.45 bottom at X9.95, Y5.75 / 35.95 to depth 4.35. Three M2 blind face taps per Surfaces.csv.',
          'Pair-machine Ø6 jacket bores with LD-98. Keep full-height dielectric walls and preserve plate withdrawal along +X.'),
 'LD-98':('Three Ø2.30, 90° seats Ø4.43 at +X face. Top Y4.15 / 35.45 at Z34.15. Bottom Y19.85 at Z2.30.',
          'Keep 1.25 bottom sheet. Match the two angled grooves with LD-97. Check all polarities before fitting the face.'),
 'LD-100':('M2.5 from Z0 at X8.4, Y2.15 / 21.15 to 4.35. Line bore Ø1.60 at X1.19, Y2.76 through both ears.',
           'Preserve Ø5.30 FG entry and stop ledge. Check travel with the actual rocker OFF and block closure over ON.'),
 'LD-101':('Pin Ø1.60 x 31. Match the two fixed ears. Retain both ends within the indicated length.',
           'Stake flush after fitting the flap and both discs. Check free rotation over the 108° stroke.'),
 'LD-102':('Hinge OD2.90, bore Ø1.65 full length. Panel thickness 0.66. Preserve 2.0 high stop tongue.',
           'Gauge protrusion only on the actual operator. Verify the open stop and resistance to accidental closure.'),
 'LD-128':('Punch two discs Ø2.80 x Ø1.66. Fitted thickness 0.20. One at each end of the flap.',
           'Grade against actual hinge stack. Validate friction, return, temperature and retention after cycling.'),
 'LD-129':('Turn Ø5.28 root and Ø7.50 flange. Machine the Ø3.023 curved wire channel against the FG mandrel.',
           'Slit along the outer bend. Bond through the shield slot. Verify local squeeze and contact at the factory clamp.'),
 'LD-135':('M5 x 0.8 through at X9 and Z12.7 from Y3.4. Machine the 6.80 thread span after welding.',
           'Keep the ring land free of insulating finish. Qualify aluminum-to-copper interface and final protective continuity.'),
}
for j in range(1,5):
    a=['9 / 3.9','9 / 35.5','9 / 3.9','9 / 3.9'][j-1]
    head=['Round Ø4.20 x 3.50 at X9, Y42.60.',
          'Flat head. Keep the full 12 x 6 seat.',
          'Flat head. Preserve full 12 x 6 seat.',
          'Slot 4.20 x 5.60 x 3.50 at X36.75, Y3.90. Turn 28.9409° from X.'][j-1]
    arm='Y span. Arm Z55.2 to 59.7.' if j<3 else 'X span. Arm Z41.7 to 49.7.'
    N['LD-59-'+str(j)]=('Blind M5 x 0.8 from Z0 at X / Y '+a+'. Gauge 7 deep. Base 18 x 7.8 x 5.5. R1 inside knees.',
                         arm+' '+head+' Check slot and height on the received unit.')

ITEM=by('BOM.csv')
DETAIL=by('Details.csv')
FACES=by('Surfaces.csv')

def draw_edges(b,g,x,y,scale,iso=False):
    for label in ([1,0] if iso else [3,2,1,0]):
        if not g[label]:continue
        width=([.22,.13,.125,.12][label])*(.88 if iso else 1)
        col=(DEEP if label==0 else PETROL) if iso else (INK,PETROL,LINE,LINE)[label]
        c=b.doc
        c.setDash([1.4,.72] if label>1 else [])
        p=c.beginPath()
        for line in g[label]:
            for i,(u,v) in enumerate(line):
                (p.lineTo if i else p.moveTo)(x+u*scale,y+v*scale)
        c.drawPath(p,**b.paint(None,col,width))
    b.doc.setDash([])

def graphic(b,x,y,k,d):
    lx,ly,lz=vec(DETAIL[k][0]['ExtentXYZ'])
    sc=min(79/(lx+ly),68/(ly+lz))
    u=x+17.5+(79-(lx+ly)*sc)*.5
    v=y+15.+(68-(ly+lz)*sc)*.5
    q=u+lx*sc+11
    h=v+lz*sc+11
    draw_edges(b,d['Front'],u,v,sc)
    draw_edges(b,d['Side'],q,v,sc)
    draw_edges(b,d['Plan'],u,h,sc)
    def extent(x0,span):
        label=val(span,4)
        compact=span*sc<length(label,8.6,'Mono')+1.9
        b.dim(x0,v,x0+span*sc,v,None if compact else label,v-6.)
        if compact:b.text(x0+span*sc*.5,v-10.15,label,8.6,'Mono',PETROL,'center')
    extent(u,lx)
    b.dim(u,v,u,v+lz*sc,val(lz,4),u-6.,True)
    extent(q,ly)
    b.line(x+114,y+6,x+114,y+100,LINE,.18)
    pict=d['Pictorial']
    p,qv=zip(*[p for edges in pict[:2] for line in edges for p in line])
    sc2=min(29.5/(max(p)-min(p)),26/(max(qv)-min(qv)))
    draw_edges(b,pict,x+172.5-(max(p)+min(p))*.5*sc2,
               y+87.0-(max(qv)+min(qv))*.5*sc2,sc2,True)

def detail(b,i,k,d):
    f=DETAIL[k][0]
    item=ITEM[k][0]
    x,y=frame(b,i,k,title(f['Instance']),item['Operation'].upper()+'      /      '+f['Qty']+' EA')
    graphic(b,x,y,k,d)
    b.text(x+118,y+98,'FINISHED PART',8.6,'Bold',PETROL)
    b.paragraph(x+118,y+92.5,37.6,item['Material'],9.1,4.35,'Bold')
    b.text(x+118,y+77,'V   '+val(f['Volume_mm3'],2)+' mm³',8.2,'Plain',GREY,limit=39)
    b.line(x+118,y+72.5,x+189,y+72.5,LINE,.16)
    b.text(x+118,y+67,'O   '+f['LowerXYZ'],8.8,'Mono',BLUE,limit=70.5)
    b.text(x+118,y+61.8,'XYZ '+f['ExtentXYZ'],8.8,'Mono',BLUE,limit=70.5)
    h=b.paragraph(x+118,y+54,70.8,N[k][0],9.05,4.45)
    h=b.paragraph(x+118,h-2.,70.8,N[k][1],9.05,4.45,colour=GREY)
    assert h>y+8,(k,h-y)
    if FACES[k]:
        b.text(x+118,y+5.8,'Surfaces.csv   /   '+str(len(FACES[k]))+' curved faces indexed',7.9,'Bold',PETROL)
    else:b.text(x+118,y+5.8,'Use registered STEP child for form',7.9,'Bold',PETROL)

def fgline(b):
    x,y=frame(b,1,'FG','Jumper   /   fixed to bed','PE_HEAD      /      1 EA')
    bond=rows('Bond.csv')[0]
    paths=rows('BondPath.csv')
    pts=[]
    for j,f in enumerate(paths):
        a=vec(f['StartXYZ'])
        end=vec(f['EndXYZ'])
        if not f['CentreXYZ']:
            if j==0:pts.append(a)
            pts.append(end)
            continue
        c=vec(f['CentreXYZ'])
        v=vec(f['UnitTangent'])
        for n in range(1,121):
            th=radians(float(f['Arc_deg']))*n/120.
            pts.append([c[i]+(a[i]-c[i])*cos(th)+float(f['R_mm'])*v[i]*sin(th) for i in range(3)])
        assert max(abs(u-v) for u,v in zip(end,pts[-1]))<.001
    k=1.06
    def view(h,j):
        X=lambda r:x+15+(r[0]+176.)*k
        Y=lambda r:h+(r[j]-(58 if j==1 else 0))*k
        c=b.doc
        for w,col in [(3.023,DEEP),(2.40,'#459674'),(.40,'#E2D239')]:
            p=c.beginPath()
            for i,r in enumerate(pts):
                (p.moveTo if i==0 else p.lineTo)(X(r),Y(r))
            c.drawPath(p,**b.paint(None,col,k*w))
        for u in [pts[0],pts[-1]]:
            b.circle(X(u),Y(u),1.38,WHITE,PETROL,.33)
            b.cross(X(u),Y(u),1.03)
        if j==1:
            t=(X(pts[-1]),Y(pts[-1]))
            b.line(x+15,t[1],t[0]-2.,t[1],GREY,1.25)
            b.circle(x+15,t[1],5.715,MIST,DEEP,.25)
            b.circle(x+15,t[1],3.155,WHITE,DEEP,.22)
            b.text(x+13,h+13,'M5',8.6,'Bold',PETROL)
            b.text(X(pts[0])-4,Y(pts[0])+.8,'FG',8.6,'Bold',PETROL,'right')
            b.text(x+127,h+26,'R16.843',8.4,'Mono',BLUE,'right')
            b.text(x+67,h+11,'2 x R24',8.4,'Mono',BLUE,'center')
    view(y+46,1)
    view(y+12,2)
    for j,t in enumerate(['PLAN   /   X Y','ELEVATION   /   X Z']):
        b.text(x+6,y+(99 if j==0 else 36),t,8.6,'Bold',PETROL)
    X=x+148.
    b.line(X-5,y+7,X-5,y+99,LINE,.2)
    for j,t in enumerate(['FITTED PATH',bond['Series'],'AWG12   65/30','OD 3.023 max','', 'Finished',bond['Centreline_mm']+' mm','Trial blank 163','','STRIP   /   FG','9.25 at clamp','7.05 at ring','','TE 130191','TE 49935','12-10 cavity']):
        b.text(X,y+97-j*5.5,t,8.7,'Bold' if j in (0,5,9,13) else 'Mono',PETROL if j in (0,5,9,13) else INK,limit=41)

def fgnotes(b):
    x,y=frame(b,2,'FIT','Frame screw and clamp','SECTION     /     NTS')
    b.text(x+7,y+97,'SECTION ALONG +Y    /    BED END',8.6,'Bold',PETROL)
    # Bed ring support block is cut through the M5 axis. Show empty thread
    # lines and installed stack as mutually aligned symbolic rectangles.
    c=y+69
    u=x+42
    a=4.5
    sc=lambda z:u+a*z
    b.box(u,c-7*a,6.8*a,14*a*.84,MIST,DEEP,.25)
    for j in range(8):b.line(u+j*3.8,c-7*a,u+j*3.8+1.5,c-7*a+3.,LINE,.16)
    b.box(sc(-.99),c-4.7625*a,.99*a,9.525*a,'#E2A475',RUST,.25)
    b.box(sc(-1.59),c-5*a,.60*a,10*a,SOFT,PETROL,.28)
    b.box(sc(-4.34),c-4.75*a,2.75*a,9.5*a,'#CFDDE1',INK,.26,r=1.4)
    b.box(sc(-1.59),c-2.50*a,8*a,5*a,'#CFDDE1',INK,.26)
    b.box(sc(-4.34),c-1.5*a,1.75*a,3*a,WHITE,INK,.19)
    b.line(x+13,c,x+82,c,BLUE,.14,[4,.66,.66,.66])
    b.dim(sc(-1.59),c-5*a,sc(6.41),c-5*a,'8',c-5*a-6.)
    b.dim(sc(0),c-7*a,sc(6.8),c-7*a,'6.80',c-7*a-8.)
    b.text(x+45,y+19,'0.99 ring   /   0.60 washer',8.4,'Mono',RUST,'center')
    b.text(x+45,y+11,'Smooth major diameters shown',8.1,'Plain',GREY,'center')
    X=x+89
    a=b.paragraph(X,y+97,98,'ISO 7380-1 M5 x 8, 3 AF. Serrated washer DIN 6798 A5.3, TE 130191 ring, machined contact seat. Nominal thread entry 6.41. One ring only. Confirm hard stop, treatment and tightening range.',9.3,4.6)
    a=b.paragraph(X,a-3,98,'At INV90001.FG, propose 9.00 insertion of the dressed Ø2.36 bundle on the floor of the Ø8 bore. Expose only 0.25 before the lip. Verify the actual screw, wire class, ferrule requirement, earth route and retention with MEAN WELL.',9.3,4.6)
    b.paragraph(X,a-3,98,'The jumper remains on the appliance bed. Neither DC return nor neutral joins it. Site grounding still needs a qualified installation decision.',9.3,4.6,'Bold',RED)
    x,y=frame(b,3,'REF','Reading these drawings','DETAILS     /     INDEX')
    for j,(t,s) in enumerate([
        ('O and XYZ','O is the lowest packed XYZ corner of the bounding box. Dimensions and axis centres on the detail sheets are local offsets from that corner. Transform once using Details.csv.'),
        ('Profiles and bores','Use the corresponding STEP child by name for tooling geometry. Surfaces.csv lists local cylinder and cone axis limits. A trimmed face can have a longer mathematical axis than the exposed bore. No drill depths follow from that axis alone.'),
        ('Tolerances','Use Manufacture.md, Hardware.md and the fitted thread and finish requirements. Diameters at tapped joints are major envelopes. Verify mating parts, blind relief and installed contact pressure. Approve tooling only after the inspection holds close.'),
        ('Jumper drawings','Use Bond.csv and the six reaches in BondPath.csv. Plan and elevation are centreline diagrams. Minimum inside radius is 15.3311, only 0.2161 above 5 times maximum OD. Gauge the formed part.'),
    ]):
        top=y+97-23.8*j
        b.text(x+6,top,t,9.2,'Bold',PETROL)
        after=b.paragraph(x+6,top-5.4,181,s,9.2,4.35)
        assert after>top-21,(t,after)
        if j<3:b.line(x+6,top-18.9,x+187,top-18.9,LINE,.15)

def run(data):
    assert set(N)==set(data)==set(DETAIL)=={k for _,ids in PAGES for k in ids.split()}
    b=Book('Machining.pdf','Load details and bond',code='LM',series='Detail machining')
    for j,(name,keys) in enumerate(PAGES):
        b.heading(name,'Third angle. Front X / Z, plan X / Y above, right side Y / Z. O is packed lower XYZ. Feature locations are local XYZ from O unless identified as S01.','A3   /   TRUE PROJECTIONS')
        for i,k in enumerate(keys.split()):detail(b,i,k,data[k])
        if j==len(PAGES)-1:fgline(b);fgnotes(b)
        b.end('mm   /   Do not scale   /   Major thread envelopes   ·   Grey dashed hidden edges   ·   Pictorial views for orientation only   /   Details.csv and Surfaces.csv')
    b.close()

if __name__=='__main__':run(json.loads(Path(sys.argv[1]).read_text()))
