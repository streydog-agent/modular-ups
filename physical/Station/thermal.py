"""Thermal protection and resistor kit. Dimensions from Sources.csv.

U is the long axis toward the tails, W the normal out of the observed face.
Mount eyes and panel dimensions use the supplier drawing. The fin taper,
internal turn, spring band and all terminal insulation need physical samples.
"""
from datums import RH,HEAT,SENSORS,PHYSICAL,read,unit,cross
from solid import *


PEEK='unfilled PEEK'
SIL='dielectric silicone'
BAND='301 stainless quarter hard'


def frame(entry):
    p,u,w=entry
    return V(p),V(unit(u)),V(unit(cross(w,u))),V(unit(w))


def band(points,width=2.20,t=.15,r=.47):
    """Closed convex lap-weld strap about XY points, centred across Z."""
    points=[V(x,y,0.) for x,y in points]
    normals=[(a-b).cross(Z).normalize() for a,b in zip(points[-1:]+points,points)]
    def section(k,shift):
        vertex=[]
        fillets=[]
        for i,(p,a,b) in enumerate(zip(points,normals,normals[1:]+normals[:1])):
            vertex.append(p+(a+b)*(k/(1+a.dot(b))))
            fillets.append((p,a.cross(b).z>0))
        pp=prism([v-(width/2+shift)*Z for v in vertex],(width+2*shift)*Z)
        # Fillet each axial edge according to local curvature. The outer
        # material radius at a re-entrant corner is the smaller one.
        for cvx in (True,False):
            chosen=[]
            for e in pp.Edges:
                if abs(e.tangentAt(0).z)<.999:
                    continue
                p=e.CenterOfMass
                if min(((p-q).Length,h) for q,h in fillets)[1]==cvx:
                    chosen.append(e)
            if chosen:
                pp=pp.makeFillet(r-k*(1 if cvx else -1),chosen)
        return pp
    return bore(section(-t/2,0.),section(t/2,.15))


def thermal_sensor(m,ref,bed,*,boss=2.45):
    """Sensor, dielectric bed and keyed insulating pressure button at the eye."""
    basis=frame(SENSORS[ref])
    profile=[(-4.,-2.45),(-1.85,-4.60),(14.,-4.60),(14.,4.60),(-1.85,4.60),(-4.,2.45)]
    tab=prism([(x,y,0) for x,y in profile],1.90*Z)
    case=[(3.8,-2.5),(5.9,-4.6),(14.,-4.6),(14.,4.6),(5.9,4.6),(3.8,2.5)]
    body=bore(union(tab,prism([(x,y,1.9) for x,y in case],4.*Z)),
              cyl(3.90,(0.,0.,-.1),2.1*Z))
    m.add(ref,ref+' • NC case switch',orient(body,*basis),BLACK,'PPS + insert',
          PURCHASE,'F20A08005ACFA06E',origin='Cantherm G410 ACFA')
    profile_head=[(-2.45,2.15),(2.45,2.15),(.65,1.9+boss),(-.65,1.9+boss)]
    # Keep the spigot short. All pressure must pass through the tab land,
    # never directly from the end of the spigot to the thermal interface.
    shoe=union(cyl(3.62,(0,0,.30),1.65*Z),cyl(5.4,(0,0,1.9),.45*Z),
               prism([(-2.15,v,w) for v,w in profile_head],4.30*X))
    # Crown fenced with two lips so the steel band cannot walk off the button.
    outer=boss+1.90
    lands=[]
    for s in (-1,1):
        lands.append(block(s*1.32,-.75,outer-.28,s*2.14,.75,outer+.34))
    m.add(ref+'Shoe',ref+' • captive insulating shoe',orient(union(shoe,*lands),*basis),
          WHITE,PEEK,CUT,'ST-TS-shoe'+str(boss))
    if bed:
        pad=prism([(x,y,0.) for x,y in profile],-bed*Z)
        m.add(ref+'Film',ref+' • electrically isolating foil',orient(pad,*basis),
              ACCENT,SIL,LASER,'ST-TS-foil'+str(round(bed,3)))
    return basis


def rh_body(dims):
    a,b,c,d,e,f,g,h,j,l,n=dims
    out=e/2
    flange=block(-c/2,-out,0,c/2,out,h)
    tools=[]
    for s in (-1,1):
        ear=block(s*(a/2-4.65),s*(out-.20),0,s*c/2,s*f/2,h)
        flange=union(flange,ear)
        tools.append(cyl(l,(s*a/2,s*b/2,-.1),(h+.2)*Z))
    # G is measured *above* the flange in the Vishay end view.
    side=[(out,h),(out,h+.55)]
    for i in range(5):
        z=h+.55+i*(g-3.25)/5.
        pitch=(g-3.25)/5.
        side.extend([(out-.60,z+.22*pitch),(out-.60,z+.66*pitch),
                     (out,z+.83*pitch),(out,z+pitch)])
    side.extend([(out-.75,g+h-1.95),(out-1.65,g+h-1.95),(out-2.75,g+h)])
    cross_section=[(-c/2,y,z) for y,z in side]+[(-c/2,-y,z) for y,z in reversed(side)]
    shell=bore(union(flange,prism(cross_section,c*X)),*tools,
               cyl(6.45,(-c/2-.05,0,j),(c+.1)*X))
    core=cyl(6.44,(-c/2,0,j),c*X)
    contacts=[]
    for s in (-1,1):
        stem=cyl(1.64,(s*c/2,0,j),s*(d-c-.3)/2*X)
        tip=d/2-1.7
        eye=cyl(3.4,(s*tip,0,j-.45),.9*Z)
        eye=union(eye,block(s*(tip-3.1),-.76,j-.45,s*tip,.76,j+.45))
        lug=bore(union(stem,eye),cyl(n,(s*tip,0.,j-1.),2.*Z))
        contacts.append(lug)
    return shell,core,*contacts


def heater_profile(ref,dims):
    """Installed neutral-geometry trace and lap orientation for the brake fixture."""
    p,u,v,w=frame(HEAT[ref])
    q,t,a,n=frame(SENSORS['TS'+ref[1:]])
    outer=dims[4]/2
    d=dims[6]+dims[7]
    assert abs((q-p).dot(u)+1.5)<1.e-6
    depth=(q-p).dot(n)-outer
    radial=(q-p).dot(w)
    # n faces the sensor. Use the true transverse axis n x w for both variants.
    origin=p-1.5*u
    edge=outer+1.35
    face=outer+depth+4.35+.075
    profile=[(-edge,-1.575),(edge,-1.575),(edge,.80),
             (face,radial-1.05),(face,radial+1.05),(outer+2.58,14.70),
             (outer-1.15,d+.65),(-outer+.18,d+.65),(-edge,4.5)]
    return origin,n,w,n.cross(w),profile,edge,depth


def keeper(m,ref,plate,dims):
    """Separate metal strap through paired panel slots, weld lap externally."""
    origin,n,w,axis,profile,edge,depth=heater_profile(ref,dims)
    _,u,_,_=frame(HEAT[ref])
    thermal_sensor(m,'TS'+ref[1:],depth)
    keeper=band(profile)
    # Actual heat-shielded overlap joint has a doubler under the outer latch.
    tail=block(-2.,-1.8,-1.1,2.,-1.65,1.1)
    strap=orient(union(keeper,tail),origin,n,w,axis)
    m.add(ref+'Band',ref+' • closed retainer',strap,STEEL,BAND,FORM,
          'ST-Band-'+('50' if ref=='R415' else '25'),
          note='2.20 wide by .15 strip. Lap 4. Tension and weld qualification open.')
    for side in (-1,1):
        center=origin+side*edge*n
        if abs(u.z)>.5:
            a,b=1.55,3.40
        else:
            a,b=3.40,1.55
        plate.window(roundrect(-plate.s*center.x-a/2,center.z-b/2,-.1,a,b,1.7,.50))


def resistor(m,plate,ref):
    row,=[r for r in read(PHYSICAL/'Power'/'Assembly.csv') if r['Ref']==ref]
    assert row['Population']=='CHASSIS'
    series=row['MPN'][:5]
    dims=RH[series]
    basis=frame(HEAT[ref])
    p,u,v,w=basis
    a,b,c,d,e,f,g,h,j,l,n=dims
    shell,core,left,right=rh_body(dims)
    m.add(ref,ref+' • '+row['Value'],orient(shell,*basis),'C58438',
          'anodised aluminium',PURCHASE,row['MPN'],origin='Vishay RH/NH 30201 p2')
    m.add(ref+'Fill',ref+' • insulation',orient(core,*basis),BLACK,'potting',
          PURCHASE,'Included with '+ref)
    for i,lug in enumerate((left,right)):
        s=2*i-1
        m.add(ref+'Lug'+str(i+1),ref+' • solder eye '+str(i+1),orient(lug,*basis),
              TIN,'tinned copper',PURCHASE,'Included with '+ref)
        # Cover the soldered eye and provide a first insulating lead exit.
        tip=s*(d/2-1.7)
        cap=bore(cyl(5.90,(tip,0,j-2.20),4.75*Z),
                 cyl(4.65,(tip,0,j-1.60),4.40*Z),
                 cyl(2.2,(tip-3.10*s,0,j),2.4*s*X))
        m.add(ref+'Hood'+str(i+1),ref+' • eye boot '+str(i+1),orient(cap,*basis),
              SKIRT,SIL,'mould','ST-Flex-Eye')
        point=p+u*(s*a/2)+v*(s*b/2)
        plate.punch(ref,point.x,point.z,2.25,4.484)
        length=5.45 if ref=='R415' else 5.10
        bolt=screw(2.,point-1.46*w,length*w,flat=True,head=4.,hexsize=1.30)
        m.add(ref+'Bolt'+str(i+1),ref+' • shortened M2 screw',bolt,
              STEEL,SS,PURCHASE,'M2 x '+str(length)+' trim')
        nut=block(s*a/2-2.,s*b/2-2.,h,s*a/2+2.,s*b/2+2.,h+1.50)
        nut=bore(nut,cyl(2.,(s*a/2,s*b/2,h-.1),1.70*Z))
        m.add(ref+'Nut'+str(i+1),ref+' • square M2 nut',orient(nut,*basis),
              TIN,SS,PURCHASE,'M2 square 4 x 4 x 1.5')
    keeper(m,ref,plate,dims)


def resistors(m,front,rear):
    for ref in HEAT:
        resistor(m,front if ref in ('R414','R415') else rear,ref)


AUX={'TS9415':(5.90,11.00,[(5.90,2.50),(1.05,4.425)],.20),
     'TS9414':(13.30,9.94,[(13.30,.65),(7.,1.10),(1.05,4.425)],.55)}


def trace(edge,depth,points,bed):
    return [(-edge,-depth),(edge,-depth)]+points+[(-x,y) for x,y in reversed(points)]


def monitor(m,ref,edge,depth,points,bed):
    p,u,v,w=thermal_sensor(m,ref,bed)
    contour=trace(edge,depth,points,bed)
    shape=band(contour)
    tail=block(-1.85,-depth-.225,-1.10,1.85,-depth-.075,1.10)
    strap=orient(union(shape,tail),p,v,w,u)
    m.add(ref+'Band',ref+' • steel keeper',strap,STEEL,BAND,FORM,'ST-Band-'+ref,
          note='2.20 x .15 formed. Verify clamp force and lap seam heat.')


def wall_bridge(m):
    """Internal U shoe. Remove two flush screws to lift the wired cassette."""
    from structure import YOKE
    thermal_sensor(m,'TS9413',.25)
    # 2.20 blade captive between the shoe fences. The relief under the crown
    # permits a metered compliant shim. Symmetric outer lands sit on the skin.
    profile=[(116.,33.9),(119.65,33.9),(119.65,34.1),(117.55,35.7),
             (117.55,43.3),(119.65,44.9),(119.65,45.1),(116.,45.1)]
    blade=prism([(x,108.90,z) for x,z in profile],2.20*Y)
    ends=[block(116.,107.40,z-2.30,122.5,112.60,z+2.30) for z in YOKE]
    yoke=bore(union(blade,*ends),*[cyl(2.,(115.9,110.,z),6.7*X) for z in YOKE])
    m.add('TS9413Yoke','TS9413 • twin foot pressure bridge',yoke,SKIRT,
          'PEEK-GF30',CUT,'ST-Edge-Yoke')
    m.add('TS9413Spring','TS9413 • selected pressure shim',
          block(117.55,108.9,38.85,117.90,111.1,40.15),ACCENT,
          SIL,LASER,'ST-Edge-Shim',note='0.35 installed. Grade under instrumented load.')


def auxiliaries(m):
    wall_bridge(m)
    monitor(m,'TS9415',*AUX['TS9415'])
    m.add('TS9415Back','P2 • keyway support',block(8.60,132.65,66.62,18.60,135.35,67.30),
          WHITE,'dielectric silicone','mould','ST-P2-bed',
          note='Grade to installed bottom rib. Bond to cradle before closing rear keeper.')
    m.add('TS9415Strip','P2 • bearing pad',block(10.6,128.95,64.975,13.4,138.60,65.10),
          ACCENT,SIL,LASER,'ST-P2-film',note='Match thickness to strap before setting tension.')
    # Avoid C502 relief path, accommodate the maximum body and wrap the bed
    # under a removable mid-height keeper. The cradle reacts lateral forces.
    monitor(m,'TS9414',*AUX['TS9414'])
    from supports import thermal_pad
    thermal_pad(m)
