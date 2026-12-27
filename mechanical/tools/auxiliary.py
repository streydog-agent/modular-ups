"""Candidate auxiliary package allocations, mm. No extra PCB, wiring or release.

Model continuous dielectric and terminal space on each stamped insert as
one envelope. Pin witnesses on U90007, U90010 and the DWZ land rows are for review.
The checks in auxcheck.py compare these screens to the live I1 register.
"""
from model import Part, Piece, V
from loom import box, X

TEE='Tee drive'
FAN='Fan supply'
HEAD='Head bias'
DECKS=(TEE,FAN,HEAD)
PLASTIC='06748C'
RESIN='6C98AB'
BOND='00B590'
TIN='C0D3D9'
INK='172D3A'
colors=dict(C='D99749',R='9BAAAF',L='334757',D='8E4E76',U=INK,Q=INK)


def gauge(parts,deck,key,description,shape,color,item=''):
    unit='Head' if deck==HEAD else 'Source'
    parts.append(Piece(unit,deck,'AX_'+key,description+' / gauge only',color,shape,item))


def component(parts,deck,ref,x,y,a,b,h):
    # Lower-left package bounds on the front, inverted and vertical mounts.
    if deck==TEE:
        s=box(x,y,20.65,a,b,h)
    elif deck==FAN:
        s=box(x,y,79.6-h,a,b,h)
    else:
        s=box(-59.55-h,x,y,h,a,b)
    gauge(parts,deck,ref,ref+' / '+deck,s,colors[ref[0]],ref)


def tee(parts):
    # Three widths clear the lugs at the front and T15/T16 at the rear.
    web=box(37.5,46.5,19.5,18,12.5,1.15).fuse(
        box(39,59,19.5,14.25,14,1.15)).fuse(
        box(40.5,73,19.5,7.5,5.5,1.15)).removeSplitter()
    gauge(parts,TEE,'TeeWeb','RFQ insulated insert / P1',web,PLASTIC)

    # Top view rotated clockwise. Pin 1 at the +X end of the +Y row.
    # DWZ0008A includes a flash allowance of 0.15 per side on length.
    cx,cy=49.6,61
    body=box(cx-3.125,cy-4.05,20.85,6.25,8.1,2.60)
    gauge(parts,TEE,'U90138','U90138 / TPSI3052-Q1 DWZ',body,INK,'U90138')
    for side,tag in ((1,'Primary'),(-1,'Secondary')):
        leads=[]
        for j in range(4):
            x=cx+1.27*(1.5-j)-.30
            foot=box(x,cy+(4.55 if side>0 else -6.35),20.65,.6,1.80,.20)
            heel=box(x,cy+(4.55 if side>0 else -5.3),20.85,.6,.75,1.1)
            shoulder=box(x,cy+(4.05 if side>0 else -5.3),21.95,.6,1.25,.20)
            leads.append(foot.fuse(heel).fuse(shoulder).removeSplitter())
        gauge(parts,TEE,'DWZ'+tag,'U90138 / '+tag+' row and TI land span',
              Part.makeCompound(leads),TIN)

    # Full local package windows. Conductive features must stay outside
    # the 9.10 mm strip between rows. R90198 is an unbridged break.
    for entry in [
        ('U90137',46.25,67.7,5,5,2),
        ('C90193',43.35,47,5.5,6.5,3.5),('C90194',49.3,47,5.5,6.5,3.5),
        ('R90199',38.3,52.8,2,1,1),('R90202',40.8,52.8,2,1,1),
        ('C90195',39.35,65.8,6.5,5.5,5.5),
        ('C90191',40.8,71.8,2.3,1.5,1.5),('C90192',43.5,71.8,2.3,1.5,1.5),
        ('R90196',51.8,67.8,1,2,1),('R90201',51.8,70.4,1,2,1),
        ('R90200',41.25,74.5,6,3,1)]:
        component(parts,TEE,*entry)

    # Two vertical insulated ways to the *provisional* P1 switch envelope.
    # Do not tie these to the T17 drain connection or treat the cylindrical
    # interfaces as actual power device terminations.
    post=box(40,54.6,20.65,4,4,12.35)
    for x,name in ((41,'TAPG'),(43,'TAPSS')):
        corridor=Part.makeCylinder(.7,12.35,V(x,55.5,20.65))
        gauge(parts,TEE,name,name+' / paired drop into P1',corridor,'E07635')
        post=post.cut(corridor)
    gauge(parts,TEE,'TeeStem','P1 insert / paired dielectric guide',post,RESIN)


def fan(parts):
    # Roof attachment ends before the pocket turns up at X52.5.
    joint=box(29.5,42,80.75,22.5,21.5,.25).fuse(
        box(42.5,16.5,80.75,9,25.5,.25)).removeSplitter()
    web=box(29,42,79.60,28,22,1.15).fuse(
        box(42,16,79.60,10,26,1.15)).removeSplitter()
    gauge(parts,FAN,'FanBond','S05 / insulating bond',joint,BOND)
    gauge(parts,FAN,'FanWeb','RFQ insulated insert / B1401',web,PLASTIC)
    for entry in [
        ('R90339',45,29.6,4,3,2),('D90011',44,25.5,6,3.2,3),('D90012',42.9,34,8.13,6.22,2.62),
        ('L90011',29.85,42.85,10.3,10.3,3.08),
        ('U90145',41,42.5,6,5,1.5),('C90196',40.95,47.9,6.1,5.4,4),
        ('C90221',47.5,42.5,6.5,5.5,5.5),
        ('C90197',47.5,48.5,3.5,2.8,2.8),('C90222',51.5,48.5,3.5,2.8,2.8),
        ('U90170',29.5,54,6,5,1.5),
        ('Q90011',36,54,3,3,1.5),('Q90012',39.5,54,3,3,1.5)]:
        component(parts,FAN,*entry)
    for i in range(7):
        component(parts,FAN,'C'+str(90223+i),43+3.2*(i%4),54+2.4*(i//4),2.3,1.5,1.5)
    for i,n in enumerate([90204,*range(90322,90339)]):
        component(parts,FAN,'R'+str(n),29.5+2.75*(i%10),59.8+1.9*(i//10),2,1,1)


def head(parts):
    # The SCWN drawing gives 31.8 x 20.3 x 10.2. Grow each by .5, and
    # use 1.5 standoff and 4.3 projection for the high-stack gauge. The
    # lead pair positions use nominal pitch, viewed from +X.
    web=box(-59.55,112,11,4.30,22,74)
    seat=box(-71.75,112,9.25,16.5,22,1.75)
    gauge(parts,HEAD,'Foot','H05 / isolated base',seat,RESIN)
    gauge(parts,HEAD,'FootBond','H05 / dielectric bond',box(-71.75,112,9,16.5,22,.25),BOND)
    # Orient both HOLD12 ends inward and keep the branch feeds separate.
    for ref,variant,center,orient in [('U90010','12',32.1,-1),('U90007','05',66.5,1)]:
        gauge(parts,HEAD,ref,ref+' / SCWN03A-'+variant+' body',
              box(-71.75,112.6,center-16.15,10.7,20.8,32.3),INK,ref)
        for sign,cols in [(-1,('2','3','9','11')),(1,('23','22','16','14'))]:
            for num,index in zip(cols,(-4.5,-3.5,2.5,4.5)):
                pos=V(-61.05,123+orient*sign*7.62,center+orient*index*2.54)
                pin=Part.makeCylinder(.275,5.8,pos,X)
                web=web.cut(pin)
                gauge(parts,HEAD,'Pin'+ref+'_'+num,ref+'.'+num+' / pin station',pin,TIN)
    gauge(parts,HEAD,'HeadWeb','RFQ insulated insert / vertical spine',web,PLASTIC)
    for entry in [
        ('C90030',114.3,48.55,2.3,1.5,1.5),('C90031',114.3,12.75,2.3,1.5,1.5),
        ('R90034',119.5,11.4,9,4.1,3),('C90021',129.4,48.55,2.3,1.5,1.5),
        ('C90022',129.4,83.05,2.3,1.5,1.5),('R90027',126.8,83.3,2,1,1)]:
        component(parts,HEAD,*entry)
