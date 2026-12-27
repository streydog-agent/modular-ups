"""Parametric polygon and free-space inductance screens, never clamp settings."""
from math import sqrt, pi, acosh, asinh, ceil, hypot
from assemble import D, V, rows
from loom import fillets
from through import T19
from station_rails import T21


def closure(local,dx):
    """M03 and M04, T14…17, T19, T21 and LocalSw follow the neutral axes.

    Cut the loop at the Power lands and the actual tee. Retain the real
    shunt offset and both 3AB cartridges. Unresolved internal continuous
    conductors are dimensional chords. No longitudinal bypass is implied.
    """
    paths=[]
    def add(k,pts):
        pts=list(pts)
        if paths:
            assert (paths[-1][1][-1]-pts[0]).Length<1e-5,(k,paths[-1][1][-1],pts[0])
        paths.append((k,pts))
    def line(k,*coords):
        add(k,[paths[-1][1][-1]]+[V(*v) for v in coords])
    def wire(k,q,reverse=False):
        pts=q.discretize(Deflection=.035)
        add(k,pts[::-1] if reverse else pts)
    def filed(k):
        data=[r for r in rows(D/('WirePaths.csv' if k[0]=='M' else 'FusePaths.csv'))
              if r['route' if k[0]=='M' else 'id']==k]
        points=[V(*(float(r[d]) for d in 'XYZ')) for r in data]
        wire(k,fillets(points,[float(r['radius']) for r in data[1:-1]]))
    filed('M03')
    line('R502 chord',(73.5,142,69))
    filed('M04')
    line('Q90007/8 chords',(42.35,125.90,63.60),(42.35,120,63.60),
         (42.35,120,71.25),(43,125.9,71.55))
    wire('LocalSw',local,True)
    line('K501 chord',(32.5,93.5,60))
    filed('T14')
    line('FH501/F501 chords',(32.5,48,32.5),(32.5,46.75,28.5),
         (32.5,13.5,28.5),(32.5,13.5,23.5),(32.5,43.9,23.5),(32.5,57,20.75))
    filed('T15')
    line('Fork chord',(46,95,22.5))
    filed('T16')
    line('FH1101/F1101 chords',(61,43.9,23.5),(61,13.5,23.5),(61,13.5,28.5),
         (61,46.75,28.5),(61,48,32.5),(61,56,32.5),(56,56,34.5))
    filed('T17')
    line('Q90009/10 chords',(43.25,56,37.75),(43.25,49.5,38.05),
         (43.25,49.5,45.7),(43,56,46),(43,56,54))
    if dx:
        line('P1 closure P2',(43-dx,56,54),(43-dx,71,54),(43,71,54))
    else:
        line('Tee closure',(43,71,54))
    line('W9601 plus terminals',(44,71,46),(44,71,33))
    wire('T21',fillets([V(*v) for v in T21],[3]*(len(T21)-2)),True)
    line('J104.2 blade',(44,110,31.7))
    wire('T19',fillets([V(*v) for v in T19],[3]*(len(T19)-2)),True)
    line('Power closure',(65.5,100,95.5))
    return paths


def neumann(paths,radius,max_step):
    """μ0/(4π)=0.1 nH/mm. Uniform effective round radius regularization.

    Integrate each straight source segment analytically along its tangent.
    Target line integral by midpoint subdivision. Radius is an uncertainty
    parameter on *all* segments. Geometric term only, no skin model,
    ferrites, chassis images, via fields, board pours or fixture loops.
    """
    sources,targets=[],[]
    total=0
    for _,points in paths:
        for a,b in zip(points,points[1:]):
            h=b-a
            if h.Length<1e-7:
                continue
            length=h.Length
            u=h/length
            sources.append((*a,*u,length))
            total+=length
            n=ceil(length/max_step)
            d=h/n
            targets.extend((*(a+d*(i+.5)),*d) for i in range(n))
    s=0.
    for ax,ay,az,u,v,w,length in sources:
        for x,y,z,dx,dy,dz in targets:
            proj=u*dx+v*dy+w*dz
            if abs(proj)<1e-10:
                continue
            i,j,k=ax-x,ay-y,az-z
            t=i*u+j*v+k*w
            r=sqrt(radius**2 + i*i+j*j+k*k-t*t)
            s+=proj*(asinh((t+length)/r)-asinh(t/r))
    return round(total,5),round(s*.1,4)


def low(loom,unit=None):
    """Conditional continuous contour only for a parasitic sensitivity.

    JP401 is required open. A straight closure in this mathematical loop
    and both ideal contacts add no fixture features to the assembly.
    """
    from station_cable import path
    from station_port import X0,Z0
    paths=[]
    def part(k,ps):
        ps=list(ps)
        if paths and (paths[-1][1][-1]-ps[0]).Length>.0001:
            paths.append((k+' approach',[paths[-1][1][-1],ps[0]]))
        paths.append((k,ps))
    def wire(k,reverse=False):
        v=loom.axes[k].discretize(Deflection=.04)
        part(k,v[::-1] if reverse else v)
    def line(k,*v):
        part(k,[V(*p) for p in v])
    def lead(sign):
        edges=path(unit,sign,False)[2]
        data=[]
        for edge in edges:
            data.extend(v-V(86*unit,0,0) for v in edge.discretize(Deflection=.10))
        return data
    if unit is not None:
        part('Jaw positive',lead(-1))
    line('J101.1 chord',(X0-8,-34,Z0),(62,-16,79.9),(62,37.6,79.9))
    wire('PackP')
    # Shortest inter-pad connection first. No credit for copper or parts.
    wire('IsoP',True)
    line('Both P contacts',(56,32.6,74.3),(46,32.6,74.3),(46.75,17,38.6))
    line('R8400',(46.75,17,24.65),(46.75,55.8,24.65))
    wire('BatRaw')
    line('Q401 Q402 R401',(17,59,22.15),(17,63,35.65),(19,67,35.65),
         (19,67,25),(19,83.2,25))
    wire('Prot')
    line('K402',(27.35,95.1,61.7))
    wire('MainIn')
    wire('MainFlat')
    wire('MainBar')
    line('JP401 analytical closure only',(57,16.30,19.15),(57,22.5,15.6))
    from loom import station
    launches=station()
    part('M560',launches.axes['M560'].discretize(Deflection=.05)[::-1])
    line('Control closure',(62,55.5,13.95),(72,55.5,13.95))
    part('M561',launches.axes['M561'].discretize(Deflection=.05))
    wire('PostN',True)
    line('Both N contacts',(46,37.65,74.3),(56,37.65,74.3))
    wire('IsoN')
    wire('PackN',True)
    line('J101.2 chord',(69.9,-16,79.9),(X0+8,-34,Z0))
    if unit is not None:
        part('Jaw negative',lead(1)[::-1])
    part('Closure',[paths[-1][1][-1],paths[0][1][0]])
    return paths


def audit(a,record):
    from fitcheck import report
    def emit(n,hdr,data):
        report(D/('Station'+n+'.csv'),hdr,data,record)

    # Fast first pass and a convergence check. An ideal mathematical
    # short closes each loop for calculation, even at open JP401.
    cases=[]
    for dx in (0,43,129,215):
        tag='At tee' if not dx else 'S0'+str(1+dx//86)+' to face'
        cases.append(('Export',tag,closure(a.loom.axes['LocalSw'],dx),(.5,1.,1.6)))
    for unit in (None,0,1,2):
        tag='Wrist' if unit is None else 'S0'+str(unit+1)+' deployed jaw roots'
        cases.append(('Input',tag,low(a.loom,unit),(.65,1.,1.29,1.65)))
    comparison=[]
    for group,tag,paths,radii in cases:
        for r in radii:
            length,coarse=neumann(paths,r,1.5)
            _,fine=neumann(paths,r,.6)
            diff=round(abs(fine-coarse),4)
            assert diff<2,(group,tag,r,diff)
            comparison.append([group,tag,r,length,coarse,fine,diff])
    emit('Loops','side closure radius_mm length_mm coarse_nH refined_nH abs_delta_nH',comparison)
    # Chords are assumptions. Export each distinct local chain once to
    # support independent replacement by a terminal-level field model.
    vertices=[]
    for group,tag,paths,_ in (cases[0],cases[4]):
        for name,p in paths:
            for i,v in enumerate(p):
                vertices.append([group,tag,name,i,*[round(q,5) for q in v]])
    emit('LoopPaths','side closure section vertex x y z',vertices)
    trunk=[]
    for pitch in (43,86,129,215):
        for spacing in (14.5,15,15.5):
            for size in (1.15,1.29,1.40):
                value=.4*pitch*acosh(spacing/(2*size))
                trunk.append([pitch,spacing,size,round(value,5)])
    emit('Pair','length_mm spacing_mm radius_mm two_round_nH',trunk)

    # Equal-temperature true copper, no plating/contact allowance. Keep
    # body/tail dimensions and insulated copper lengths independently visible.
    contour=[]
    point=[]
    for name,(length,r,w,t) in a.loom.routes.items():
        if name.endswith('Skin'):
            continue
        area=w*t if t else 0
        cold=round(.017241*length/area,5) if area else ''
        hot=round(.017241*(1+.00393*105)*(length+.50)/((w-.05)*(t-.04)),5) if area else ''
        contour.append([name,*a.loom.links[name],round(length,5),r,w,t or '',cold,hot])
    for key,j,x,y,z,r in a.loom.vertices:
        if not key.endswith('Skin'):
            point.append([key,j,x,y,z,r])
    emit('Contours','member net start end length_mm min_R_mm w_or_OD_mm t_mm ideal_mohm '
         'hot_mohm',contour)
    emit('Tangent','member order X Y Z radius',point)
    estimates=[]
    for x in (61.5,73.5):
        for lead in (.80,.60):
            for hot in (0,1):
                rho=.017241*(1+.00393*105*hot)
                d=lead-.05*hot
                forward=a.loom.routes['BoostIn'][0]
                reverse=a.loom.routes['BoostRet'][0]
                pair=(forward+reverse+hot)/((3.2-.05*hot)*(.60-.04*hot))
                bus=2*(abs(x-67.7)+1.3+.50*hot)/((2.6-.05*hot)*(.60-.04*hot))
                foot=(10+hot)/((3-.1*hot)*(.45-.04*hot))+(2.2+hot*.2)/(8.8-hot*.2)
                leads=(4.05+3.05+hot)/(pi*(d/2)**2)
                partial=(1.25664*reverse/3.2 + .4*acosh(hypot(5,1)/2/sqrt(2.6*.60/pi))*
                         (abs(x-67.7)+1.3)+.4*acosh(5/d)*4.05)
                estimates.append(['BOOST_IN',x,20+hot*105,lead,round((pair+bus+foot)*rho,5),
                                  round(leads*rho,5),round((pair+bus+foot+leads)*rho,5),
                                  round(partial,4)])
    for x in (62.,73.5):
        for hot in (0,1):
            rho=.017241*(1+.00393*105*hot)
            d=.80-.05*hot
            # Spreading is not uniform. Narrow the trial width to 4.5 mm
            # and include a transverse effective launch from the outer leg.
            leads=(2.25+3.25+hot)/(pi*(d/2)**2)
            plates=(11.95+6.95+hot)/((4.50-.05*hot)*(.60-.04*hot))
            spreading=(abs(x-69.45)+abs(x-63.075)+hot)/((2.2-.05*hot)*(.60-.04*hot))
            partial=(1.25664*6.95/4.50+.4*acosh(5/d)*3.25+
                     .4*acosh(hypot(5,1)/2/sqrt(2.2*.60/pi))*(max(0,x-70.8)+1.10))
            rb=round((plates+spreading)*rho,5)
            estimates.append(['HV_LOCAL',x,20+hot*105,.80,rb,
                              round(leads*rho,5),round(rb+leads*rho,5),round(partial,4)])
    emit('Options','port X temp_C nominal_lead_mm external_mohm lead_mohm '
         'sum_mohm partial_nH',estimates)
