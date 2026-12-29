"""Recessed, front-facing latched STOP. Two separate positive opening NC blocks.

Source geometry measured from Schneider's supplier envelope. Align the
contact end to the larger 43 mm datasheet reservation. Keep the 1.20 metal
backplate separate from both the UI lid and the front resistor spreader.
"""
from datums import STOP,STOP_PORT,STOP_DEPTH,HERE
from sheet import Channel
from solid import *
from structure import AL6
from boot import Bend
import io


CX,FACE,CZ=STOP
MOUTH=FACE+STOP_PORT
REAR=FACE+STOP_DEPTH
TILT=radians(10.)
SI,CO=sin(TILT),cos(TILT)
FLOOR=37.50
THICK=1.20
BASIS=(O,Y,-X,Z)


def entries():
    """At each mouth. Tangent points out. Driver for a detached station head."""
    for i,xx in enumerate((CX-10.,CX+10.),1):
        for j,(h,sign) in enumerate(((15.70,1.),(-16.30,-1.)),1):
            point=V(xx,MOUTH,CZ+h)
            vec=Y*SI+Z*CO*sign
            center=point-vec*6.05
            out=Y*CO-Z*SI*sign
            yield 'S9400.'+str(i)+str(j),point,vec,center+out*3.50,out


def table():
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(('Ref','X','Y','Z','TX','TY','TZ','ScrewX','ScrewY','ScrewZ',
                'ToolX','ToolY','ToolZ','ThroatOD','Tangent','JacketOD','Radius','State'))
    for ref,p,v,q,t in entries():
        w.writerow([ref,*[round(r,6) for r in (*p,*v,*q,*t)],2.,1.70,1.4,7.,HOLD])
    return buf.getvalue()


def switch(m):
    # Three concentric, external surfaces from a section of the Harmony head.
    # Panel zero and rear contact face are dimensioned from the larger PDF.
    p=V(CX,FACE,CZ)
    head=union(cone(31.,40.,p-39.50*Y,4.90*Y),
               cyl(40.,p-34.6*Y,1.7*Y),
               cone(40.,35.,p-32.90*Y,1.6*Y),
               cyl(30.,p-31.30*Y,9.9*Y),
               cyl(27.4,p-21.40*Y,14.60*Y))
    m.add('S9400Mushroom','STOP • Ø40 maintained operator',head,RED,
          'red polymer',PURCHASE,'XB5AS8442',origin='Schneider XB5AS8442',
          note='NC1 and panel fixing included. Front projection 39.5.')
    sleeve=union(cyl(28.50,p-6.80*Y,5.0*Y),
                 cyl(22.15,p-1.8*Y,THICK*Y+1.80*Y))
    m.add('S9400Head','STOP • sealed collar',sleeve,BLACK,'polymer',
          PURCHASE,'Included with XB5AS8442')
    m.add('S9400Ring','STOP • compressed face gasket',
          ring(29.,22.4,p-1.8*Y,1.8*Y),SKIRT,'elastomer',PURCHASE,
          'Included with XB5AS8442')
    m.add('S9400Legend','STOP • identification ring',
          bore(ring(33.50,29.30,p-.20*Y,.20*Y),block(87.,40.,40.,89.35,41.,80.)),'F6C443','PET V-0 with PSA',LASER,
          'ST-Stop-ring',note='Separate operator legend. Verify adhesion and legibility.')
    # Anti-rotation profile, drawn as a seat for ZB5AZ902. Verify orientation
    # and gasket compression with the real plate before ordering this fitting.
    washer=union(block(CX-14.8,FACE+THICK,CZ-14.8,CX+14.8,FACE+THICK+.35,CZ+14.8),
                 block(CX-1.45,FACE,CZ+11.17,CX+1.45,FACE+THICK+.35,CZ+12.85))
    # Leave the formed key on the inside of the opening.
    washer=bore(washer,cyl(22.24,p-.1*Y,(THICK+.6)*Y))
    m.add('S9400Index','STOP • locating plate',washer,STEEL,
          SS,PURCHASE,'ZB5AZ902',note='Nominal 29.6 × 29.6 × 0.35, verify plate and tongue.')
    y=FACE+THICK+.35
    end=REAR-23.60
    rim=union(cyl(23.1,(CX,y,CZ),5.50*Y),cyl(22.2,(CX,y+5.50,CZ),6.7*Y),
              orient(roundrect(-14.90,-18.50,0.,29.80,41.25,end-y-6.9,2.5),
                     V(CX,y+6.90,CZ),-X,Z,Y))
    # Top fixing screw available from the rear before fitting the contact clips.
    seat=V(CX,end,CZ+18.90)
    rim=bore(rim,cyl(5.10,seat+.1*Y,-6.9*Y))
    m.add('S9400Carrier','STOP • ZB5 fixing saddle',rim,BLACK,
          'reinforced resin',PURCHASE,'Included with XB5AS8442')
    m.add('S9400Seat','STOP • clamp screw',cyl(4.9,seat-6.8*Y,5.80*Y),STEEL,
          SS,PURCHASE,'Included with XB5AS8442')
    for i,xx in enumerate((CX-10.,CX+10.),1):
        label='S9400NC'+str(i)
        key='Included with XB5AS8442' if i==1 else 'ZBE102'
        body=prism([(xx-4.9,REAR+d,CZ+h) for d,h in (
            (0.,-14.8),(0.,14.2),(-4.12,15.7),(-14.0,15.7),
            (-23.6,12.),(-23.6,-10.8),(-9.987,-16.30),(-4.12,-16.30))],9.8*X)
        openings=[]
        for ref,port,vec,tip,out in entries():
            if abs(port.x-xx)>1.e-4:
                continue
            openings.extend((cyl(3.75,port+.25*vec,-8.7*vec),
                             cyl(6.10,tip-.02*out,6.8*out)))
            slot=bore(cyl(5.52,tip,1.1*out),
                      orient(block(-3.,-.45,0.,3.,.45,1.),tip+.45*out,X,out.cross(X),out))
            m.add('Screw'+ref,'STOP • PZ1 / 4 mm terminal '+ref[-2:],slot,TIN,
                  SS,PURCHASE,'Included with '+('XB5AS8442' if i==1 else 'ZBE102'))
        m.add(label,'STOP • independent NC '+str(i),bore(body,*openings),BLACK,
              'reinforced resin',PURCHASE,key,origin='Schneider ZBE102',
              note='Pitch 10. Verify code and terminal orientation on production collar.')


def gauges():
    """First bend only. The four leads remain harness owner items."""
    m=Model('StopExits','STOP • tail reserve')
    rows=[]
    for ref,p,v,q,t in entries():
        # Allow a slim ferrule to protrude 1.70 beyond the mouth.
        m.add('Tail'+ref,'STOP • collar allowance',cyl(2.,p-6.5*v,8.2*v),
              AMBER,'air','reservation',role='exclusion')
        b=Bend(p+1.70*v,v,1.40,ref)
        # Lower contacts turn inboard clear of L502 and the spreader.
        # Both upper wires initially turn left.
        way=-X if v.z>0 or p.x>CX else X
        b.toward(way,7.,90.)
        b.line(1.50)
        rows+=b.finish(m)
    return m,rows


def drive():
    m=Model('StopTools','STOP • detached')
    for ref,p,v,q,t in entries():
        m.add(ref,'4 mm slotted tool lane',cyl(4.,q+1.1*t,48.*t),
              STEEL,'air','reservation',role='exclusion')
    return m


def panel(m,tray,lid=None):
    c=Channel(FLOOR)
    # Orient X of the blank along installed Y. Y develops towards -X.
    # Stop cheek starts behind the PCB edge. 1.50 relief at the end of the bend.
    c.span(-124.9,-123.65,.7,37.80)
    c.span(-123.65,-89.10,.7,FACE+THICK,right=47.5)
    c.span(-89.10,-80.,.70,37.80)
    c.drill('STOP Ø22.50','wall',(FACE+THICK,-CX,CZ),-X,22.50)
    # DIN lug window through the top tangent. Limit internal radius to 0.2.
    cut=orient(roundrect(-1.65,10.8,-.1,3.30,2.35,THICK+.2,.18),
               V(FACE,-CX,CZ),Y,Z,X)
    gx=FACE+THICK+CZ-FLOOR+c.m.allowance-2.*c.m.outside
    c.punches.append(roundrect(gx+10.8,-CX-1.65,-.1,2.35,3.30,THICK+.2,.18))
    c.tools.append(cut)
    # Return studs to the tray and hood. Keep both wire paths open.
    for i,x in enumerate((121.10,92.35)):
        lo=42.00 if i==0 else 78.75
        high=82.20 if i==0 else 85.10
        post=(block(119.50,FACE+THICK,lo,123.80,49.50,high) if i==0 else
              block(84.20,FACE+THICK,76.20,95.10,47.40,high))
        if i:
            post=bore(post,block(CX-15.25,FACE,CZ-15.25,CX+15.25,43.,CZ+15.25))
        for j,z in enumerate((47.,76.50) if i==0 else (81.5,)):
            # CSK approached from the inside of the formed channel.
            c.drill('Cheek M2','wall',(FACE+THICK,-x,z),-X,3.0)
            c.tools.append(cs(3.0,4.484,(FACE-.002,-x,z),1.22*X))
            c.holes[-1]=replace(c.holes[-1],countersink=-4.484)
            post=bore(post,cs(2.,2.54,(x,FACE+THICK-.01,z),5.80*Y))
            m.add('StopSeat'+str(i)+str(j),'STOP • panel M2',
                  screw(2.,V(x,FACE+.04,z),6.*Y,flat=True,head=4.,hexsize=1.30),
                  STEEL,SS,PURCHASE,'DIN 7991 M2 x 6')
        if i==0:
            for j,(frame,z) in enumerate(((tray,52.),(lid,68.))):
                if frame is None:
                    continue
                p=V(125.,46.,z)
                frame.drill('Stop post','wall',p,-X,3.0,4.484)
                post=bore(post,cs(2.,2.54,p-1.19*X,-4.70*X))
                m.add('StopSide'+str(j),'STOP • cheek M2',
                      screw(2.,p-.04*X,-5.*X,flat=True,head=4.,hexsize=1.30),
                      STEEL,SS,PURCHASE,'DIN 7991 M2 x 5')
        elif lid is not None:
            p=V(87.60,44.8,86.30)
            lid.drill('Stop post','web',p,-Z,3.0,4.484)
            post=bore(post,cs(2.,2.54,p-1.19*Z,-5.*Z))
            m.add('StopTop','STOP • top M2',
                  screw(2.,p-.04*Z,-5.*Z,flat=True,head=4.,hexsize=1.30),
                  STEEL,SS,PURCHASE,'DIN 7991 M2 x 5')
        m.add('StopPost'+str(i),'STOP • adjustable backer',post,AL,AL6,CUT,
              'ST-Stop-post-'+str(i))
    # One floor screw into the corner post. Fit before the operator.
    p=V(121.55,5.8,FLOOR+THICK)
    c.drill('Recess base M2','web',(p.y,-p.x,FLOOR),Z,3.0)
    c.tools.append(cs(3.0,4.484,(p.y,-p.x,p.z+.002),-1.22*Z))
    c.holes[-1]=replace(c.holes[-1],countersink=-4.484)
    post=m.items['FrontRPost']
    post.shape=bore(post.shape,cs(2.,2.54,p-1.19*Z,-3.50*Z))
    m.add('StopFloor','STOP • seat M2',
          screw(2.,p-.04*Z,-4.*Z,flat=True,head=4.,hexsize=1.30),
          STEEL,SS,PURCHASE,'DIN 7991 M2 x 4')
    c.finish(m,'StopPan','STOP • folded recess',AMBER,basis=BASIS)


def divider(m):
    # Moulded barrier follows the 8 mm step around Control. The upper lip
    # closes to the lid without loading the board or touching the moving head.
    prof=[(80.,.7),(81.4,.7),(81.4,17.5),(89.10,17.5),
          (89.10,40.7),(88.35,40.7),(88.35,18.85),(80.,18.85)]
    partition=prism([(x,y,FLOOR+THICK) for x,y in prof],46.4*Z)
    # Keys overlap the rear face and thin web, then secure with dielectric bond.
    foot=block(80.,.7,38.70,83.,17.5,39.90)
    tongue=block(81.,18.85,38.70,88.35,37.8,39.90)
    cheek=union(partition,foot,tongue)
    m.add('StopGuard','STOP • side shield',cheek,AMBER,GF,'mould','ST-Stop-guard',
          note='Seat to floor on dielectric bond. Maintain 0.35 to Control edge.')


def build(m,c,lid=None):
    module=Model('STOP','STOP')
    switch(module)
    panel(m,c,lid)
    divider(m)
    m.merge(module)
