"""Nominal local cable paths. Each sweep includes insulation up to the joint box."""
from math import tan,cos,sin,acos,pi
from screen import rows
from base import Part,V

def rounded(points,radii):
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
    curve=Part.Wire(edges)
    section=Part.Wire(Part.makeCircle(.30,points[0],unit(points[1]-points[0])))
    cable=curve.makePipeShell([section],True,False)
    assert cable.isValid() and len(cable.Solids)==1
    assert abs(cable.Volume/(pi*.30**2)-curve.Length)<.01
    return cable,curve.Length,edges

def build(boards,pin,add):
    pins={(board,row[0]):(row[2].lstrip('/'),row[-1]) for board in ('Power','Control')
            for row in boards[board]['pads'] if row[0].startswith('J')}
    pairs={'J579':('J567','CSA1',54.9,109.4),'J580':('J566','CSB1',55.7,108.6)}
    routes=[];vertices=[];regions=[]
    for ref in sorted(n for card,n in pins if card=='Power' and n.startswith(('J57','J58'))):
        net,layers=pins['Power',ref]
        p=pin('Power',ref,1)
        assert layers==['B.Cu'] and abs(p.y-109)<.001 and abs(p.z-88.90)<.001,(ref,p,layers)
        name=ref+'   /   '+net
        add('Harness',name+'   /   contact allowance','metal',
            Part.makeBox(.60,1.30,.60,V(p.x-.30,108.35,88.25)),'bond')
        points=[V(p.x,108.35,88.55),V(p.x,106.25,88.55)]
        radii=[1.8]
        if ref in pairs:
            dest,expected,x,y=pairs[ref]
            q=pin('Control',dest,1)
            assert abs(q.x-74.80)<.001 and abs(q.z-14)<.001
            assert pins['Control',dest]==(expected,['F.Cu']) and net==expected
            # Descend through the channel between the fourth tee and the data
            # bundle. Turn underneath the floating dock and around the card edge.
            points.extend([V(p.x,106.25,80),V(x,y,80),V(x,y,17.2),
                         V(60,y,17.2),V(70,q.y,17.2),V(79.2,q.y,17.2),
                         V(79.2,q.y,13.2),V(76.75,q.y,13.2),V(75.70,q.y,13.65),
                         V(75.25,q.y,13.65)])
            radii.extend([2,2,2.5,3,3,2,2,1.8,1.8])
            add('Harness',dest+'   /   '+net+'   /   contact allowance','metal',
                Part.makeBox(1.15,.60,.60,V(74.1,q.y-.30,13.35)),'bond')
        else:
            dest='external stub'
            points.append(V(p.x,106.25,84))
        cable,length,edges=rounded(points,radii)
        if ref in pairs:
            for i,e in enumerate(edges):
                b=e.optimalBoundingBox(False,False)
                regions.append([name,i,b.XMin-.3,b.YMin-.3,b.ZMin-.3,b.XMax+.3,b.YMax+.3,b.ZMax+.3])
        add('Harness',name+'   /   '+dest,'orange' if ref=='J579' else 'blue' if ref=='J580' else 'trim',
            cable,'pair' if ref in pairs else 'stub')
        routes.append([ref,net,dest,round(length,5),min(radii),.60,'HOLD'])
        for i,(point,radius) in enumerate(zip(points,[0]+radii+[0])):
            vertices.append([ref,net,i,*point,radius])
    assert len([r for r in routes if r[2]!='external stub'])==2
    rows('SignalPaths.csv','power_land,net,destination,swept_length_mm,min_axis_radius_mm,od_mm,release',routes)
    rows('SignalRegions.csv','reference,segment,x0,y0,z0,x1,y1,z1',regions)
    rows('SignalBends.csv','power_land,net,vertex,x_mm,y_mm,z_mm,bend_radius_mm',vertices)
