"""DP2 in M01 coordinates in mm. Occupancy and retention studies only."""
import math
from model import App,Part,V,Piece,rows,write,bounds
import loom
from loom import box,fillets,X,Y,Z
CU='DC8542';TIN='CDD9D6';PEEK='E4D8B9';VMQ='43A6AB'
BODY='26353D';AL='9DAEB3';COAT='086284'
coils={'L501':(38,148.75),'L502':(19,148.75)}
def join(*items):
    s=items[0].multiFuse(list(items[1:])).removeSplitter()
    assert s.isValid() and len(s.Solids)==1
    return s.Solids[0]
def skew(points,z,t):
    return Part.Face(Part.makePolygon([V(x,y,z) for x,y in points+[points[0]]])).extrude(V(0,0,t))

def create(parts,D):
    def add(family,key,title,s,color,part=''):
        assert s.isValid() and len(s.Solids),(key,title)
        parts.append(Piece('Source',family,'MP_'+key,title,color,s,part))
        return s
    for ref,(x,y) in coils.items():
        def put(k,n,s,c,part):return add('Supports',ref+'_'+k,ref+' / '+n,s,c,part)
        def bed(w,d,z,h):return box(x-w/2,y-d/2,z,w,d,h)
        # Independent open arch. Machine the upper surface to the measured stack.
        # Neither a metal band round the winding nor a pressed load at the PTHs.
        for k,l in [('A',-7.5),('B',4.5)]:
            put('Bond'+k,'foot adhesive',box(x+l,y-12,9,3,24,.2),VMQ,'P1')
        stand=bed(15,24,9.2,55.51).cut(box(x-4.5,y-13,9,9,26,52.71)).removeSplitter()
        put('Stand','matched 6061 open arch',stand,AL,'P2')
        put('Bed','bonded dielectric thermal support',bed(15,24,64.71,.80),VMQ,'P3')
        put('Seat','compliant locator on masked face',bed(7,9,88.75,.15),VMQ,'P4')
    # Upright bulk reservoir, open vent to the floor, supported by the adjacent frame.
    def sleeve(w,d,z,h):return box(60-w/2,147.5-d/2,z,w,d,h)
    add('Supports','Jacket','C502 / insulating sleeve',sleeve(9,25,30.6,54.3).cut(
        sleeve(8.5,24.5,30,56)),PEEK,'P5')
    for i,z in enumerate([35,58]):
        add('Supports','Collar'+str(i),'C502 / compliant clamp',
            sleeve(10.5,26.5,z,5).cut(sleeve(9,25,z-.5,6)),'FF892E','P6')
        add('Supports','Bracket'+str(i),'C502 / isolating stay to S30',
            box(65.25,140,z,2.9,15,5),PEEK,'P7')
    add('Reserved','Vent','C502 / vent exclusion',sleeve(10,12,9.5,18.5),'007C8D')
    # Shared M06/M07 space moves forward, including one volume below fan pocket.
    # This preserves a booking in cubic mm, not a placement of outstanding functions.
    for key,(x,y,z,w,d,h) in enumerate([(58,43,87,20,34,9),(8,65,87,20,12,9),
                                              (30,43,65,25,20,7.428)]):
        add('Reserved','Logic'+str(key),'M06 and M07 / shared reserve '+str(key+1),
            box(x,y,z,w,d,h),'007C8D')
    wiring(add,D)
    cooler(add)
    seal=box(10,18,110.2,39,39,1.05).cut(Part.makeCylinder(18.8,2,V(29.5,37.5,110)))
    for x in (13.5,45.5):
        for y in (21.5,53.5):
            seal=seal.cut(Part.makeCylinder(2.1,2,V(x,y,110)))
    assert len(seal.Solids)==1
    add('Cooler','FanSeal','S13G / selected closed-cell inlet gasket',seal,'3A585A','S13G')
    for i in range(35):
        x=7.3+i*(70.9/34)
        add('Cooler','Fin%02d'%i,'S10 / duct vane %02d'%i,box(x,68,102.1,.50,92,8.90),'93A9AC','S10D')
        add('Cooler','Root%02d'%i,'S10 / thermal joint %02d'%i,box(x,68,102,.50,92,.10),VMQ,'S10B')

def wiring(add,D):
    route=loom.Loom()
    run=route.sweep
    # Force harness occupancy. The W01 endpoint normals and section envelopes
    # are retained. A new run passes around the vertical bulk capacitor.
    run('M03','OUT_AN','J553.1','R502.1',
        [(65.5,100,95.5),(65.5,94.5,95.5),(78.9,94.5,95.5),(78.9,94.5,87.3),
         (73,94.5,87.3),(73,136.3,87.3),(79,136.3,87.3),(79,136.3,77),
         (79,142,69),(79,142,21),(73.5,142,21),(73.5,142,27)],
        [3.5,1.5,1.5,3,3,1.6,5,5,2,2],3.6,.6,X)
    run('M04','OUT_K','R502.3','Q90007.2*',
        [(73.5,142,69),(73.5,142,75.35),(73.5,133.45,75.35),
         (50,133.45,75.35),(50,120,75.35),(50,120,65)],[4,2.4,2.4,4],5.4,1,Y)
    run('M06','PGND','J552.1','J563.1',
        [(20.5,100,95.5),(20.5,94.5,95.5),(6.8,94.5,95.5),(6.8,94.5,91.40),
         (6.8,136,91.40),(6.8,136,22),(6.8,128.6,16.2),(6.8,128.6,10.25),
         (33,128.6,10.25),(42,128.6,11.6),(63,128.6,11.6),(67,128.6,11.95),(72,128.6,11.95),(72,122.5,11.95)],
        [3.5,1.5,2.5,3,3,3,1.6,3,3,3,3,3],3.6,.6,X)
    run('M07','PGND','J554.1','K90011.1*',
        [(60.5,100,95.5),(60.5,81.5,95.5),(72,81.5,95.5),(72,77,95.5)],
        [3,3],3.6,.6,X)
    for k,s in route.parts.items():
        add('Conductors',k,k+' / '+route.links[k][0]+' / insulated allocation',s,'C89645',k)
    write(D/'WirePaths.csv','route vertex X Y Z radius',route.vertices)
    data=[[k,*route.links[k],*[round(x,6) for x in route.routes[k]]] for k in route.parts]
    input_path(add,data,D)
    write(D/'WireRuns.csv','route net start end length_mm min_R_mm width thick',data)

def input_path(add,data,D):
    def put(key,title,s,c,part=''):return add('Conductors',key,title,s,c,part)
    # One bonded common input link, moved clear of the magnetic terminals.
    x=57; X1=55.4; y=127.5; y1=133.15
    joint=put('J589_Joint','J589 / L_IN bond',box(x-1.6,118.55,88.65,3.2,4.4,.2),TIN,'A2')
    bottom=put('J562_Joint','J562 / L_IN bond',box(60.4,121.4,13.35,3.2,4.8,.6),TIN,'A2')
    def form(w,t):
        def bend(path,r):
            p=[V(*q) for q in path];line=fillets(p,[r]*(len(p)-2))
            v=(p[1]-p[0]).normalize().cross(X)
            rect=[p[0]+X*(i*w/2)+v*(j*t/2) for i,j in ((1,1),(-1,1),(-1,-1),(1,-1))]
            s=line.makePipeShell([Part.makePolygon(rect+[rect[0]])],True,False)
            assert s.isValid() and abs(s.Volume-w*t*line.Length)<1e-4
            return s,line.Length
        panel=skew([(x-w/2,118.55),(x+w/2,118.55),(x+w/2,122.95),(X1+w/2,125.3),
                     (X1+w/2,125.6),(X1-w/2,125.6),(X1-w/2,125.3),(x-w/2,122.95)],88.5-t/2,t)
        high,a=bend([(X1,125.6,88.5),(X1,y,88.5),(X1,y,60),
                     (X1,y1,54),(X1,y1,46)],1.30)
        low,b=bend([(62,y1,27),(62,y1,13.2),(62,121.4,13.2)],1.30)
        pts=[V(X1+i*w/2,y1+j*t/2,46) for i,j in ((1,1),(-1,1),(-1,-1),(1,-1))]
        web=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(62-X1,0,-19))
        return join(panel,high,web,low),a+b+math.hypot(19,62-X1)+4.7+math.hypot(x-X1,2.35)
    strip,length=form(3.2,.30)
    put('J589_Cu','J589 / L_IN to J562',strip,CU,'J589')
    shell=form(3.6,.6)[0].cut(strip).cut(joint).cut(bottom).removeSplitter()
    put('J589_Jacket','J589 / insulation',shell,'087368','I1')
    anchor=box(59.2,132.2,9,5.6,2.35,14).cut(strip).cut(shell).removeSplitter()
    put('J589_Lower','J589 / anchor to S04',anchor,VMQ,'P8')
    data.append(['J589','L_IN','J589.1','J562.1',round(length,6),1.30,3.2,.30])

def cooler(add):
    def put(key,title,s,c,part=''):return add('Cooling',key,title,s,c,part)
    # Reverse-side copper shoe and wider roof interface.
    base=skew([(7.6,128),(17,128),(17,131.25),(26.6,131.25),(26.6,129.85),
               (34.25,129.85),(34.25,134.45),(26.6,134.45),(26.6,134.4),(7.6,134.4)],86.6,1.85)
    def flange(z,h):return join(box(7.6,121,z,4.4,7,h),box(7.6,128,z,.9,6.4,h))
    put('Collector','T1 / stepped copper shoe',
        join(base,box(7.6,121,88.45,.9,13.4,7.15),flange(95.6,1.2)),CU,'T1')
    put('CollectorBond','T1 / S05 thermal interface',flange(96.8,.20),VMQ,'T2')
    for r,x in [('Q602',11.5),('Q502',28.5)]:
        # Lower face is a thermal stack witness only. Check real copper separately.
        for suffix,title,z,t,c in [('Film','masked board allocation',88.900,.080,'128470'),
                                    ('Lower','dielectric TIM',88.45,.450,VMQ)]:
            put(r+'_'+suffix,r+' / '+title,box(x,129.85 if r=="Q502" else 129.4,z,5.4,4.6 if r=='Q502' else 4.8,t),c,'T3' if suffix=='Lower' else '')
    # Stepped top bridge inspired by DP1 C02, with a wider AlN foot.
    feet=[('SW1',31.6,5.2,2.5),('SW2',14.6,5.2,2.5),
          ('LEG1',40.05,4.6,1.7),('LEG2',23.05,4.6,1.7)]
    def cap(z,t):
        pieces=[box(10,129.7,z,31.15,4.6,t)]
        for _,x,w,d in feet:pieces.append(box(x-w/2-.1,134.3,z,w+.2,d+.9,t))
        return join(*pieces)
    top=cap(92.15,4.65)
    guard=box(9.65,129.35,92.40,31.85,5.30,4.40)
    for r,x in [('Q502',30.5),('Q602',13.5),('Q503',39.2),('Q603',22.2)]:
        put(r+'_Upper',r+' / dielectric top TIM',box(x-2.45,130,91.85,4.3,4,.30),VMQ,'T4')
    for n,x,w,d in feet:
        def foot(z,h):return box(x-w/2,135.2,z,w,d,h)
        put(n+'_Copper',n+' / zone witness',foot(90.42,.070),'BC854B')
        put(n+'_Mask',n+' / mask witness',foot(90.49,.010),'128470')
        put(n+'_Bond',n+' / dielectric compound',foot(90.50,.175),'028E99','T5')
        put(n+'_Tile',n+' / isolating AlN seat',foot(90.675,.50),'E7EBD9','T6')
        put(n+'_Top',n+' / dielectric compound',box(x-w/2+.3,135.5,91.175,w-.6,d-.6,.10),'028E99','T5')
        top=join(top,box(x-w/2+.3,135.5,91.275,w-.6,d-.6,.875))
        guard=join(guard,box(x-w/2-.45,134.65,92.40,w+.9,d+.90,4.40))
    put('Cap','stepped copper collector',top,'C5823F','T7')
    put('Skirt','insulating edge guard',guard.cut(cap(92,5)).removeSplitter(),PEEK,'T8')
    put('CapBond','collector to S05',cap(96.8,.2),VMQ,'T9')
    for i,x,w in [(503,52.5,11.5),(504,66.8,11.6)]:
        put('D'+str(i)+'_Pad','D'+str(i)+' / tab dielectric pad',box(x-w/2,135,96,w,24,1),VMQ,'T10')
