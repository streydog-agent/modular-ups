"""Tab-up Q502/503 and D503/504 leads, using rectangular supplier maxima in mm."""
from math import hypot
from base import Part,V
from screen import rows

def formed(x,y,w,t,shoulder,reach,z):
    """Straight through the drill, one tangent bend, widened end to the package."""
    r=1.60
    start=V(x,y,88)
    first=V(x,y,z-r)
    end=V(x,y+r,z)
    mid=first+V(0,r*(1-2**-.5),r*2**-.5)
    shoulder_begin=V(x,y+6.30-reach,z)
    path=Part.Wire([Part.makeLine(start,first),Part.Arc(first,mid,end).toShape(),
                    Part.makeLine(end,shoulder_begin)])
    cross=[start+V(i*w/2,j*t/2,0) for i,j in ((1,1),(-1,1),(-1,-1),(1,-1))]
    core=path.makePipeShell([Part.makePolygon(cross+cross[:1])],True,False)
    wide=Part.makeBox(shoulder,reach,t,shoulder_begin+V(-shoulder*.5,0,-t*.5))
    terminal=core.fuse(wide).removeSplitter()
    assert len(terminal.Solids)==1 and terminal.isValid()
    return terminal, path.Length+reach

def populate(board,pin,add):
    # TI KCS0003B drawing 4222214/B and ST DS5095 Rev. 2 table 4.
    pads={(p[0],p[1]):p for p in board['pads'] if p[0] in ('Q502','Q503','D503','D504')}
    table=[]
    for ref,target in [('Q502',17.5),('Q503',33.5),('D503',49.5),('D504',65.5)]:
        at=pin('Power',ref,2)
        assert abs(at.x-target)<.01 and abs(at.y-131.35)<.01,(ref,at)
        # Terminal height uses midrange distance to inside face of the lead.
        if ref.startswith('Q'):
            width,thickness,shoulder,reach,inside,stock=.90,.47,1.36,3.90,2.69,12.70
            span,height,full_depth,body_depth,hole_d,hole_y=10.36,4.70,15.75,9.25,3.84,2.75
        else:
            width,thickness,shoulder,reach,inside,stock=.88,.70,1.55,3.93,2.56,13.
            span,height,full_depth,body_depth,hole_d,hole_y=10.40,4.60,15.75,9.55,3.75,2.80
        start=at.y+6.30
        # The first 9.25 / 9.55 mm use the full body thickness. The free tab
        # occupies the remaining length. No bolt projects through the board.
        package=Part.makeBox(span,body_depth,height,V(at.x-span/2,start,96.-height))
        tab=Part.makeBox(span,full_depth-body_depth,1.32,V(at.x-span/2,start+body_depth,94.68))
        hole_center=start+full_depth-hole_y
        bore=Part.makeCylinder(hole_d/2,1.6,V(at.x,hole_center,94.55))
        shell=package.fuse(tab).cut(bore).removeSplitter()
        add('Power',ref+'   /   TO-220 tab up','metal',shell)
        z=96.-inside-thickness*.5
        hole_cad=pads[ref,''][4]+107 if (ref,'') in pads else None
        for i in (1,2,3):
            x,y,_=pin('Power',ref,i)
            terminal,length=formed(x,y,width,thickness,shoulder,reach,z)
            add('Power',ref+'.'+str(i)+'   /   formed lead','gold',terminal,'lead')
            drill=pads[ref,str(i)][9]
            diagonal=hypot(width,thickness)
            assert stock>length and 6.30-reach>1.60,(ref,stock,length)
            table.append([ref,i,*[round(v,6) for v in (width,thickness,diagonal,drill,(drill-diagonal)/2,
                           z,1.60-thickness*.5,6.30-reach-1.60,length,stock-length,
                           start,hole_center)],hole_cad if hole_cad is not None else '',
                           round(hole_center-hole_cad,6) if hole_cad is not None else '','HOLD'])
    rows('Formed.csv','reference,pin,max_width_mm,max_thickness_mm,diagonal_mm,drill_mm,nominal_radial_margin_mm,lead_center_z_mm,inner_bend_r_mm,after_shoulder_mm,centerline_mm,stock_reserve_mm,body_y_mm,tab_hole_y_mm,pcb_hole_y_mm,offset_mm,release',table)
