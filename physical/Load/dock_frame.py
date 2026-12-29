"""Fabricated cold dock. Local stations, facing right (+X). Stainless weldment."""
from metals import *
from dock import CANOPY,SUPPORT,deadfront

BASE=.50
FLOOR=BASE+S08.thickness
CEILING=84.45
EDGE=-61.50
BACK=185.
POST_STOCK=SS
TOP_HOLES=((-65.95,78.),(-65.95,147.),(-65.95,181.0),(-18.,110.),(-19.15,181.90))

def footwall():
    m=Model('Plinth',SUPPORT)
    # Constant 90 degree wall on the right. End-cut the cable feeds before
    # brake forming. Keep the full shoulder under both bearing rectangles.
    c=Channel(BASE,stock=S08)
    c.span(61.,BACK,-92.5,EDGE,right=CEILING-BASE)
    for y0,z0,y1,z1 in [(60.,17.,80.,61.),(74.,82.20,97.,87.),(103.,60.,140.,87.),(171.,28.,186.,38.)]:
        c.tools.append(block(EDGE-1.,y0,z0,EDGE+.1,y1,z1))
        a=EDGE+c.m.allowance-2.*c.m.outside-BASE
        c.punches.append(block(a+z0,y0,-.1,a+z1,y1,c.t+.1))
    for y in (117.,152.):
        c.drill('Trim screw','wall',V(EDGE,y,44.),-X,2.90)
    ready(m,'Plinth',c,'LD-70','Dock sole and partition',SHELL,
          note='Single brake. Keep lower case lands dead flat after welding.')
    q=plane(S08,BASE*Z,X,Y,EDGE,61.,-14.,195.)
    for data in [(-25.65,60.,-18.15,69.70),(-24.,185.,-13.,196.),
                 (-59.0,98.0,-26.,165.)]:
        x,y,a,b=data
        q.window(block(x,y,-.1,a,b,1.1))
    ready(m,'LowerDeck',q,'LD-71','Relieved right sole',SHELL)
    return m

def posts():
    m=Model('Case posts',SUPPORT)
    for i in range(1,5):
        label='Dock'+str(i)
        p=bearings.LOCS[label]
        a=bearings.head(p)
        if i==3:
            # Shift switch 3.5 toward +Y to descend behind the post.
            # Move back to final Y before engaging the paired pilots.
            a=bore(a,block(-27.,66.40,1.55,-20.50,70.,36.))
        if i==4:
            for z in (24.,71.):
                a=bore(a,cyl(2.5,(-18.,195.1,z),-7.30*Y))
        m.add(label,'Case head · '+p.seat,a,TIN,POST_STOCK,CUT,'LD-72-'+str(i),
              note='Preserve full bearing. Finish after welding to the case datum.')
    def beam(tag,x,y1,z1,y2,z2,part,stock=S10):
        q=plane(stock,x*X,Y,Z,y1,z1,y2,z2)
        ready(m,tag,q,'LD-'+str(part),'Dock beam · '+tag,SHELL)
    beam('Web1',-89.8,126.,FLOOR,142.,80.,73)
    beam('Web2',-71.,127.,FLOOR,141.,80.,74)
    beam('Web3',-71.,163.,FLOOR,174.20,80.,75)
    beam('Beam1',-89.8,142.,64.,177.,80.,76)
    beam('Beam2',-71.,141.,64.,163.,80.,77)
    beam('Beam3',-71.,174.20,64.,177.,80.,78)
    return m

def rail_carriage():
    m=Model('Frame extension',SUPPORT)
    beam=block(-17.75,85.,FLOOR,-15.75,137.,57.50)
    for z in (7.,27.):
        beam=bore(beam,cyl(6.50,(-18.,108.5,z),3.*X))
    m.add('RailStem','Upright to lower sole',beam,SHELL,SS,LASER,'LD-79')
    ear=block(-17.75,85.,57.5,-12.,137.,59.5)
    m.add('RailWing','Support for INV shoe',ear,STEEL,SS,LASER,'LD-80')
    beam=block(-17.75,99.,59.5,-15.75,113.,CEILING-6.)
    m.add('RailPost','Right roof support',beam,STEEL,SS,LASER,'LD-81')
    return m

def shell():
    m=Model('Covers',CANOPY)
    # Profile limits include coating. All fabricated steel stays inside
    # the cold support gauge, except the carrier face registration stops.
    top=plane(S08,CEILING*Z,X,Y,-93.3,61.,-11.,185.)
    for x0,y0,x1,y1 in [(-90.5,118.50,-68.50,131.50),(-90.5,164.50,-68.50,177.5),
                        (-62.65,70.,-8.,96.5),(-25.95,60.,-8.,71.25),
                        (-94.,60.,-62.25,66.)]:
        top.window(block(x0,y0,-.1,x1,y1,1.2))
    for x,y in TOP_HOLES:
        p=V(x,y,CEILING+S08.thickness)
        top.tools.append(cs(2.9,5.6,(x,y,S08.thickness+.01),-1.2*Z))
        top.punches.append(cyl(2.9,(x,y,-.1),1.4*Z))
        top.holes.append(Hole('web','lid',x,y,2.9,5.6,'sink'))
        boss=block(x-3.65,y-3.1,CEILING-6.,x+3.65,y+3.1,CEILING)
        boss=bore(boss,cs(2.5,5.6,p+.01*Z,-7.*Z))
        i=str(TOP_HOLES.index((x,y))+1)
        m.add('LidBoss'+i,'Tapped cover seat',boss,TIN,SS,CUT,'LD-82')
        m.add('LidBolt'+i,'M2.5 top access',screw(2.5,p-.08*Z,-6.*Z,
              head=5.,flat=True,hexsize=1.5),STEEL,SS,PURCHASE,'DIN 7991 M2.5 x 6')
    ready(m,'DockRoof',top,'LD-83','Insulated lead access',SHELL)
    face=plane(S08,61.*Y,Z,X,FLOOR,EDGE,CEILING,-25.65)

    face.window(block(17.,-62.,-.1,61.,-56.8,1.2))
    ready(m,'FrontStop',face,'LD-84','Blind switch heads',SHELL)
    cheek=plane(S08,-93.30*X,Y,Z,102.25,FLOOR,185.,CEILING)
    for y,z,a,b in [(144.,1.,186.,73.),(101.,56.,124.,85.),(100.,8.,112.,65.5),(101.,1.,107.20,9.)]:
        cheek.window(block(y,z,-.1,a,b,1.1))
    cheek.drill('S8 driver',117.,44.,6.50)
    ready(m,'SideBand',cheek,'LD-85','Power bay wall',SHELL)
    bridge=plane(S08,-93.30*X,Y,Z,70.50,60.,100.75,CEILING)
    ready(m,'FrontBand',bridge,'LD-85F','Operator fascia',SHELL)
    return m

def body():
    return footwall().merge(posts()).merge(rail_carriage()).merge(shell()).merge(deadfront())

if __name__=='__main__':
    a=body()
    print('Shape',deep(a),a.check())
