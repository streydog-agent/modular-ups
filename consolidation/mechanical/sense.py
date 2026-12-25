"""Nominal local cable paths. Each sweep includes insulation up to the joint box."""
from math import tan,cos,sin,acos,pi
from screen import rows
from base import Part,V

def centerline(points,radii):
    edges=[]
    def unit(segment):return segment/segment.Length
    previous=points[0]
    assert len(points)==len(radii)+2
    for a,b,c,r in zip(points,points[1:],points[2:],radii):
        i=unit(b-a);o=unit(c-b)
        angle=acos(i.dot(o))
        tangent=r*tan(angle*.5)
        first=b-i*tangent
        end=b+o*tangent
        center=first+(o-i*cos(angle))*(r/sin(angle))
        mid=center+unit(end+first-center*2)*r
        assert (first-previous).dot(i)>-1e-6,(previous,first,i)
        if (first-previous).Length>1e-6:edges.append(Part.makeLine(previous,first))
        edges.append(Part.Arc(first,mid,end).toShape())
        previous=end
    assert (points[-1]-previous).dot(points[-1]-points[-2])>0
    edges.append(Part.makeLine(previous,points[-1]))
    return edges

def rounded(points,radii):
    edges=centerline(points,radii)
    curve=Part.Wire(edges)
    section=Part.Wire(Part.makeCircle(.30,points[0],(points[1]-points[0]).normalize()))
    cable=curve.makePipeShell([section],True,False)
    assert cable.isValid() and len(cable.Solids)==1
    assert abs(cable.Volume/(pi*.30**2)-curve.Length)<.01
    return cable,curve.Length,edges

# Preserve the physical order of the non-Kelvin Power pads. Control is
# on the opposite face of the stack and has the opposite X transform.
ORDER=(571,570,572,576,577,581,575,573,578,574,582)
PAIR={'J579':('J567','CSA1',54.9,109.4),'J580':('J566','CSB1',55.7,108.6)}
def path(p,q,ref):
    points=[V(p.x,108.35,88.55),V(p.x,106.25,88.55)]
    radii=[1.8]
    if ref in PAIR:
        dest,expected,x,y=PAIR[ref]
        # Go between the fourth tee and the data bundle, below the dock
        # and around the right edge of Control to reach the shunt.
        points.extend([V(p.x,106.25,80),V(x,y,80),V(x,y,17.2),
                     V(60,y,17.2),V(70,q.y,17.2),V(79.2,q.y,17.2),
                     V(79.2,q.y,13.2),V(76.75,q.y,13.2),V(75.70,q.y,13.65),
                     V(75.25,q.y,13.65)])
        radii.extend([2,2,2.5,3,3,2,2,1.8,1.8])
    else:
        i=ORDER.index(int(ref[1:]))
        assert abs(q.x-(11+2*i))<.001 and abs(q.y-99)<.001 and abs(q.z-15.6)<.001
        # Spread into three transverse ranks behind P4, then fan out into
        # a single file to the left of J104 below the data bundle.
        group,column=divmod(i,4)
        x=31.+1.55*(column-1)
        y=110.35-1.1*group
        lane=117.75-1.15*i
        if ref=="J574":
            points+=[V(p.x,106.25,85.5),V(p.x,105.95,81.5)]
        points+=[V(p.x,105.95 if ref=="J574" else 106.25,76),V(p.x,y,71),V(p.x,y,68.5),
                 V(x,y,47.5),V(x,y,46),V(x,lane,40)]
        if column!=1:
            points+=[V(x,lane,38.5),V(31,lane,34)]
        if i==10:
            points+=[V(31,lane,15.95)]
        elif i==9:
            points+=[V(31,lane,19.7),V(q.x,lane-2,19.7),
                     V(q.x,lane-3.9,19.7),V(q.x,101.2,15.95)]
        else:
            points+=[V(31,lane,19.7),V(q.x,lane,19.7),
                     V(q.x,lane-3,19.7),V(q.x,101.9,15.95)]
        points+=[V(q.x,q.y+.65,15.95)]
        radii.extend([1.8]*(len(points)-3))
    return points,radii

def restraints(cables,add):
    """Cured in place over the laid harness. No collars bonded to the dock."""
    groups={'all':tuple(cables),'control':tuple('J'+str(j) for j in ORDER),'kelvin':tuple(PAIR)}
    def solid(x,y,z,a,b,c):
        return Part.makeBox(a-x,b-y,c-z,V(x,y,z))
    def guide():
        # Cantilever from the Control board. The web nestles between the
        # wire exit and the reserved J104 body. No screw holes in copper.
        spread=solid(28.8,108.4,15.6,32.35,118.5,17.3)
        web=solid(31.70,105.5,15.6,32.35,118.5,24.3)
        rail=solid(30.25,105.5,24.3,32.35,118.5,27.4)
        return spread.fuse(web).fuse(rail).removeSplitter()
    records=[]
    def stake(label,shape,bundle,base,area):
        refs=groups[bundle]
        blank=shape.Volume
        # Limit booleans to the occupied interval. All paths must meet
        # their specified retainer, including both wires in each pair tie.
        for ref in refs:
            shape2=shape.cut(cables[ref])
            assert shape.Volume-shape2.Volume>.03,(label,ref)
            shape=shape2
        assert shape.isValid() and len(shape.Solids)==1,label
        add('Harness',label,'seal',shape,'restraint')
        records.append([label,base,round(area,6),len(refs),round(shape.Volume,5),round(blank-shape.Volume,5),
                        ' '.join(refs),'HOLD'])
    stake('SR1   /   Power edge',solid(32.4,107.15,87.55,55.1,107.8,88.9),
          'all','Power B.Cu',22.7*.65)
    stake('SR2   /   Control edge',solid(10.2,100.35,15.6,31.8,101.4,17.15),
          'control','Control B.Cu',21.6*1.05)
    stake('SR3   /   Kelvin joints',solid(76.15,102.45,12.5,77.30,106.15,14),
          'kelvin','Control F.Cu',1.15*3.7)
    stake('SR4   /   Kelvin return',solid(61.5,104.9,15.6,63.5,110,18.1),
          'kelvin','Control B.Cu',2*5.1)
    stake('SR5   /   Bias comb',guide(),'control','Control B.Cu',.65*13+2.9*10.1)
    stake('SR6   /   Midspan web',solid(29.6,107.6,54,42.8,110.9,56.5),
          'control','Self supporting',0)
    stake('SR7   /   Kelvin tie',solid(54.25,107.95,54,56.35,110.05,56.5),
          'kelvin','Self supporting',0)
    rows('StrainRelief.csv','reference,anchor,footprint_mm2,wires,net_volume_mm3,cable_void_mm3,power_refs,release',records)

def build(boards,pin,add):
    pins={(board,row[0]):(row[2].lstrip('/'),row[-1]) for board in ('Power','Control')
            for row in boards[board]['pads'] if row[0].startswith('J')}
    routes=[];vertices=[];regions=[];cables={};paths={}
    leads=sorted(n for card,n in pins if card=='Power' and n.startswith(('J57','J58')))
    assert leads==['J'+str(j) for j in range(570,583)]
    for ref in leads:
        net,layers=pins['Power',ref]
        p=pin('Power',ref,1)
        assert layers==['B.Cu'] and abs(p.y-109)<.001 and abs(p.z-88.90)<.001,(ref,p,layers)
        name=ref+'   /   '+net
        add('Harness',name+'   /   contact allowance','metal',
            Part.makeBox(.60,1.30,.60,V(p.x-.30,108.35,88.25)),'bond')
        if ref in PAIR:
            dest,expected,x,y=PAIR[ref]
            q=pin('Control',dest,1)
            assert abs(q.x-74.80)<.001 and abs(q.z-14)<.001
            assert pins['Control',dest]==(expected,['F.Cu']) and net==expected
            joint=Part.makeBox(1.15,.60,.60,V(74.1,q.y-.30,13.35))
        else:
            dest='J'+str(int(ref[1:])+100)
            assert pins['Control',dest]==(net,['B.Cu']),(ref,net,dest,pins['Control',dest])
            q=pin('Control',dest,1)
            joint=Part.makeBox(.60,1.30,.60,V(q.x-.30,q.y-.65,15.65))
        add('Harness',dest+'   /   '+net+'   /   contact allowance','metal',joint,'bond')
        points,radii=path(p,q,ref)
        cable,length,edges=rounded(points,radii)
        cables[ref]=cable
        paths[ref]=Part.Wire(edges)
        for i,e in enumerate(edges):
            b=e.optimalBoundingBox(False,False)
            box=(b.XMin-.3,b.YMin-.3,b.ZMin-.3,b.XMax+.3,b.YMax+.3,b.ZMax+.3)
            regions.append([name,i,*[round(x,6) for x in box]])
        color={'J579':'orange','J580':'blue','J570':'red','J571':'dark','J575':'gold','J581':'gold',
               'J577':'trim','J578':'blue','J576':'orange','J582':'red'}.get(ref,'signal')
        add('Harness',name+'   /   '+dest,color,cable,'pair' if ref in PAIR else 'signal')
        routes.append([ref,net,dest,round(length,5),min(radii),.60,'HOLD'])
        for i,(point,radius) in enumerate(zip(points,[0]+radii+[0])):
            vertices.append([ref,net,i,*[round(t,6) for t in point],radius])
    assert len(set(r[2] for r in routes))==13
    rows('SignalPaths.csv','power_land,net,destination,swept_length_mm,min_axis_radius_mm,od_mm,release',routes)
    rows('SignalRegions.csv','reference,segment,x0,y0,z0,x1,y1,z1',regions)
    rows('SignalBends.csv','power_land,net,vertex,x_mm,y_mm,z_mm,bend_radius_mm',vertices)
    restraints(cables,add)
    return paths
