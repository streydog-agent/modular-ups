"""L3.2 allocations in mating coordinates (mm). Spring array shown compressed.
Stroke, force, creepage, IP and terminal bending require independent proof.
"""
from base import Part,V
NAMES=('CLK5_ISO','CLK_A','CLK_B','CLK_R_ISO')
def port(a,g,x,ref,side,cover=False):
    # +1 for A and tail, -1 for B and head. Shared assembly axes.
    def start(d,w):return x+d if side>0 else x-d-w
    if cover:
        a.box(g,'Clock | insulating blank','dark',start(.08,3.92),17,31,3.92,15,19,.55)
        return
    a.box(g,ref+' | isolated clock cassette','blue',start(.52,3.48),17,31,3.48,15,19,.45)
    outer=Part.makeBox(.5,15,19,V(start(.02,.5),17,31))
    inner=Part.makeBox(.9,12.4,16.4,V(start(.02,.5)-.2,18.3,32.3))
    a.add(g,ref+' | independent seal allowance','ink',outer.cut(inner))
    for k,net in enumerate(NAMES):
        if ref=='J1803' and k in (0,3):continue
        a.cyl(g,ref+'.'+str(k+1)+' | '+net,'gold',start(0,.52),24.5,34.5+k*4,1.15,.52,'x')

def stage(a,g):
    b=a.box
    b(g,'L501 | gapped E55 magnetic envelope','case',10,132.6,16,58,31,58,1.3)
    for i,y in enumerate((140.,155.)):
        name=('C502','C503')[i]
        a.cyl(g,name+' | 470 uF 100 V sleeve','blue',15,y,82,6.5,42,'x')
        a.cyl(g,name+' | vent reserve','trim',10,y,82,5.8,5,'x')
        for z in (79.5,84.5):a.cyl(g,name+' | terminal zone','metal',57,y,z,.5,4,'x')
    b(g,'HV_LOCAL | termination board and bypass','pcb',61,133.5,74.7,1.6,28,14,.35)
    b(g,'C504 | ceramic array allowance','dark',62.6,134,76,5.3,18,10,.45)
    for k,ref in enumerate(('Q502','Q503','D503','D504')):
        x=10+k*16
        b(g,ref+' | insulation and heat interface','seal',x,135,96,15,25,1,.25)
        b(g,ref+' | TO-220 body and tab study','metal',x+1.8,139,91,11.4,16,5,.35)
        b(g,ref+' | lead zone','gold',x+2.5,133,91.5,10,6,2,.3)
    b(g,'M12 | guard and local shunt allocation','pcb',69,133,17,8,29,70,.7)
    for i,x in enumerate((35.8,50.2)):
        ref=('F501','F1101')[i]
        a.cyl(g,ref+' | 10 x 38 body','signal',x,51,24.3,5.1,38,'y')
        for y in (45,89):b(g,ref+' | contact allowance','gold',x-6.1,y,17,12.2,6,14,.3)
    b(g,'J104 | internal two pole allowance','pcb',33,98,16.7,19,24,15,.4)
    # 28 x 32 section, insertion normal to Y. Body and terminal allowance.
    b(g,'K501 | DC interrupt body allocation','trim',29,65,63.5,28,33,32,.6)
    b(g,'K501 | contacts and drive allowance','dark',29,98,63.5,28,7,32,.5)
    logic=Part.makeBox(68,61,6,V(9,44,88)).cut(Part.makeBox(30,42,10,V(28,64,86)))
    logic=logic.cut(Part.makeBox(46,21,10,V(8,44,86)))
    a.add(g,'M06 and M07 | reduced logic with relay cutout','pcb',logic)
    b(g,'M18 | 100 MHz phase card reserve','blue',9,106,88,68,24,6,.7)
    b(g,'M18 | isolated clock through loom zone','signal',6.5,16,10,73,3,3,.55)

def head(a):
    a.box('Head','S18 | master and isolated clock supply','blue',-51,46,9.1,40,77,4.6,.6)

def tail(a):
    a.box('Tail','J1803 | clock termination card','pcb',6.1,17,31,1.6,15,19,.25)
    a.box('Tail','Clock | passive 120R','blue',7.7,20,39,3,9,3,.35)

def cooler(a,g,roof):
    """40 x 40 x 20 fan, sealed sink pan, external exhaust path. Nominal sizes."""
    b=a.box
    # Fan volume relative to the 112 mm case. Front recess drops between
    # inlet wall, metrology and rear switching bay. No airflow through the PCB.
    pan=Part.makeBox(46,49,16,V(6.5,15,81))
    cut=Part.makeBox(43,46,24,V(8,16.5,83))
    # Step the floor clear of the full J105A reserve. Minimum internal
    # floor height at x<29 above the connector is 88 mm.
    pan=pan.cut(Part.makeBox(24,24,7,V(5,41,79.5)))
    cut=cut.cut(Part.makeBox(25.5,25.5,7,V(5,39.5,81)))
    a.add(g,'M14 | sealed plenum and thermal roof','shell',roof.fuse(pan).cut(cut))
    xx=29.5; yy=37.5
    fan=Part.makeBox(40,40,20,V(xx-20,yy-20,90.7))
    fan=fan.cut(Part.makeCylinder(18,22,V(xx,yy,89.7)))
    for dx in (-16,16):
        for dy in (-16,16):
            fan=fan.cut(Part.makeCylinder(1.5,22,V(xx+dx,yy+dy,89.7)))
    a.add(g,'B1401 | 9GA0412P6G001 frame study','dark',fan)
    a.cyl(g,'B1401 | rotor reserve','case',xx,yy,92,7.3,17)
    a.cyl(g,'B1401 | tach supervision','orange',xx,yy,109,6,.35)
    vanes=[]
    for i in range(7):
        v=Part.makeBox(9.65,3,10,V(xx+7.65,yy-1.5,96))
        v.rotate(V(xx,yy,0),V(0,0,1),360*i/7)
        vanes.append(v)
    a.add(g,'B1401 | swept path study','trim',Part.Compound(vanes))
    # 15 fins on 5 mm centres. Outer pair retain the duct over the channels.
    fins=[Part.makeBox(1.4,92,9,V(7.3+5*i,68,102)) for i in range(15)]
    a.add(g,'M14 | 14 exhaust channels','metal',Part.Compound(fins))
    for x in (7.3,77.3):b(g,'M14 | duct side','trim',x,13,102,1.4,55,9)
    b(g,'M14 | intake lip','trim',8.7,13,102,68.6,1.4,9)
    cover=Part.makeBox(71.4,147,1,V(7.3,13,111)).cut(Part.makeCylinder(18.1,2,V(xx,yy,110.5)))
    a.add(g,'M14 | air guide','trim',cover)
    for x in (-14,-10,-6,-2,2,6,10,14):
        bar=Part.makeBox(.8,40,.72,V(xx+x-.4,yy-20,111.1))
        a.add(g,'M14 | intake finger shield','metal',bar.common(Part.makeCylinder(18.1,2,V(xx,yy,110.5))))
    # Differential-pressure ports and exhaust probe allocations in side cover.
    for y in (31,48):a.cyl(g,'M14 | flow proof zone','orange',64,y,102,4,8.5)
