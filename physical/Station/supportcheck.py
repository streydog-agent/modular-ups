"""Bearing paths, seating patches, lead restraint and trial mechanical loads.

A zero distance can be a single edge touch. Require a shared face patch at
each rigid or compliant seat instead. Use both PCB representations, retaining
the native laminate omission explicitly. Contact pressure and fatigue are
measurement gates, never inferred from a fitted elastomer volume.
"""
import sys
from math import pi,hypot
from solid import *
from boards import board_budget,native,critical
from datums import HEAT,SENSORS
from supports import pegs,PIN,BORE,POT,CLEAR,conservative
from ledgers import checkfile


def patches(a,b):
    area=0.
    # Sum actual coincident trimmed faces, including the radiused holder.
    region=bounds(b)
    other=[(g,bounds(g)) for g in b.Faces]
    for f in a.Faces:
        box=bounds(f)
        if not positive_overlap(box,region,-1.e-6):
            continue
        for g,target in other:
            if type(f.Surface)==type(g.Surface) and positive_overlap(box,target,-1.e-6):
                area+=f.common(g).Area
    return area


def board_parts(pcb):
    groups=[(bounds(g),g) for g in pcb.Solids]
    def get(x,y,z,a,b,c):
        result,=[g for box,g in groups
                 if all(abs(i-j)<.0001 for i,j in zip(box,(x,y,z,a,b,c)))]
        return result
    m={'Laminate':get(18.,20.,7.615,118.,180.,9.115),
       'C502':get(91.25,95.75,13.2,115.75,104.25,67.5)}
    for k,p in pegs():
        m[k+'Pin']=get(p.x-PIN/2,p.y-PIN/2,6.05,p.x+PIN/2,p.y+PIN/2,9.35)
    return m


def dispense(pcb,maximum,save):
    """B-side straight approach. Stop short of the mouth, keep the far side open."""
    raw=[(bounds(s),s) for s in pcb.Solids]
    data=[['Key','From','NozzleX','NozzleY','NozzleZ','OD_mm','Bore_mm','Free_mm',
           'StepPairs','BudgetPairs','Meter_uL','State']]
    for k,p in pegs():
        a=V(p.x+.865,p.y,7.42)
        needle=union(cyl(.35,a,-8.*Z),cyl(3.,a-7.95*Z,-12.*Z))
        # The process tip is intentionally inside its own winding's solid
        # underhang allowance. Test all actual pins and slots in the raw STEP
        # and every *other* component allowance on the conservative replay.
        host='Power_'+k[:4]
        assert intersection(needle,maximum.items[host].shape)>.1
        ext=[(bounds(v.shape),v.shape) for key,v in maximum.items.items() if key!=host]
        counts=[]
        for src in (raw,ext):
            n=0
            for box,s in src:
                if positive_overlap(box,bounds(needle)):
                    assert abs(intersection(needle,s))<.00001,(k,box)
                    n+=1
            counts.append(n)
        data.append([k,'-Z',*[round(i,4) for i in a],.35,.20,8.,*counts,
                     round(pi*.25*(BORE**2-PIN**2)*POT,5),HOLD])
    checkfile('PostAccess.csv',data,save)


def support(body,pcb,save=False):
    geometry={k:p.shape for k,p in body.items.items()}
    geometry.update(board_parts(pcb))
    maximum=board_budget('Power')
    dispense(pcb,maximum,save)
    geometry['Power_B']=maximum.items['PowerSubstrate'].shape
    geometry['Maximum']=maximum.items['Power_C502'].shape
    alternative=conservative(body)
    out=[['System','First','Second','Shared_mm2','Minimum_mm2','Fit','State']]
    def seat(group,a,b,threshold,fit='installed'):
        aa,bb=geometry[a],geometry[b]
        area=patches(aa,bb)
        assert area>=threshold,(a,b,area,threshold)
        v=abs(intersection(aa,bb))
        assert v<.00001,(a,b,v)
        out.append([group,a,b,round(area,5),round(threshold,5),fit,HOLD])
    def path(group,parts,threshold):
        for a,b,t in zip(parts[:-1],parts[1:],threshold):
            seat(group,a,b,t)
        assert len(parts)==len(threshold)+1
    # Through pins are separate from soldered posts on the real Power model.
    for k,p in pegs():
        path(k[:4],[k+'Pin',k,'Laminate'],[(d*pi*POT)-.0001 for d in (PIN,BORE)])
        assert abs(geometry[k].Volume-pi*.25*(BORE**2-PIN**2)*POT)<.0001
    for i in (0,1):
        path('Can clip',['C502Band','C502Stake'+str(i),'C502Socket'],[18.,18.])
    seat('Can clip','C502Band','C502Barrier',400.)
    seat('Can clip','C502Socket','Spreader',80.)
    pads=['C502Pad'+str(i) for i in range(6)]
    for i,k in enumerate(pads):
        support='C502Socket' if i==1 else 'C502Barrier'
        area=(22.49 if i<2 else 13.49)
        path('Can clip',[support,k,'C502'],[area,area])
    seat('Case','C502Sleeve','C502',330.)
    # Pressure through the tab is mandatory, including the sides of the body
    # that have a thin, nearly flat dielectric film instead of a saddle.
    for ref in SENSORS:
        rhs='R'+ref[2:]
        band=(rhs if rhs in HEAT else ref)+'Band'
        if rhs in HEAT:
            panel='Front' if rhs in ('R414','R415') else 'Rear'
            path(ref,[panel,band,ref+'Shoe',ref,ref+'Film',rhs],[20.,2.79,10.9,147.,12.])
        elif ref in ('TS9410','TS9411'):
            barrel=('FH501' if ref.endswith('0') else 'FH1101')+'_socket'
            path(ref,[barrel,ref+'Heel',band,ref+'Shoe',ref,ref+'Saddle',barrel],
                 [22.4,10.5,2.79,10.9,147.,160.])
        elif ref=='TS9413':
            path(ref,['Spreader',ref+'Yoke',ref+'Spring',ref+'Shoe',ref,ref+'Film','Spreader'],
                 [38.7,2.85,2.85,10.9,147.,160.9])
        elif ref=='TS9414':
            path(ref,['C502Sleeve',band,ref+'Shoe',ref,ref+'Film','C502'],
                 [55.,2.79,10.9,147.,160.9])
        else:
            assert ref=='TS9415'
            path(ref,['A_Body',ref+'Strip',band,ref+'Shoe',ref,ref+'Film',
                      'A_JA9105_P2_shell',ref+'Back','A_Body'],[26.,21.,2.79,10.9,147.,39.,26.9,26.9])
        seat_ref=ref+('Saddle' if ref in ('TS9410','TS9411') else 'Film')
        assert abs(geometry[ref+'Shoe'].distToShape(geometry[seat_ref])[0]-.30)<.00001
    # The dielectric can move under load. The omitted copper/mask in native
    # STEP is not an air gap to design in. Prove bearing both to the finished
    # 1.60 board and to the bare laminate with the extra 15 microns restored.
    for key in ('Pad1','Pad2'):
        path('Base '+key,['Spreader',key+'Seat',key+'Bar',key+'Film','Power_B'],
             [56.60,56.60,49.49,49.49])
        x,y,z,a,b,c=bounds(geometry[key+'Film'])
        assert abs(c-7.600)<1.e-6
        geometry[key+'Trial']=block(x,y,z,a,b,7.615)
        seat('Base '+key,key+'Trial','Laminate',48.,'no mask')
    for key,minimum in (('WallBond',2650.),('FloorBond',4800.)):
        path('Base',['Tray',key,'Spreader'],[minimum,minimum])
    # The maximum board allowance extends beyond the supplier can. Replace
    # only the fitted cushions and inspect the contacts again in that pose.
    for k in pads+['C502Sleeve','TS9414Film']:
        name='Max_'+k
        geometry[name]=alternative.items[k].shape
        seat('Allowance',name,'Maximum',13.,'courtyard only')
        assert abs(geometry[name].cut(geometry[k]).Volume)<.00001
    x=geometry['C502Band']
    l=maximum.items['Power_L502'].shape
    gap=x.distToShape(l)[0]
    assert gap>.33 and (gap-.12*sqrt(2))>.15,gap
    vent=critical().items['C502Vent'].shape
    assert abs(vent.Volume-25.35*9.35*10.)<.00001
    # Preserve two failed strap seats and the spigot bypass as regressions.
    older=shift(geometry['TS9414Band'],-.015*Y)
    assert patches(older,geometry['C502Sleeve'])<1.e-6
    for k,barrel in (('TS9410','FH501_socket'),('TS9411','FH1101_socket')):
        assert abs(geometry[k+'Band'].distToShape(geometry[barrel])[0]-.325)<1.e-5
    old=shift(geometry['TS9413Shoe'],.30*X)
    assert patches(old,geometry['TS9413Film'])>10. and intersection(old,geometry['TS9413'])>1.
    checkfile('ThermalContacts.csv',out,save)
    print('Coincident faces',len(out)-1,'L502 courtyard to can band',round(gap,4),'mm',flush=True)
    return gap


def loads(gap,save=False):
    rows=[['Member','Probe','Value','Unit','Interpretation','State']]
    def row(member,probe,v,unit,note):
        rows.append([member,probe,round(v,6),unit,note,HOLD])
    g=9.80665
    # Conservative independent directions of in-plane force and uplift.
    # Equal stiffness at each of four pads. Validate on moving carriers.
    a,b,h,e=5.69,7.95,26.,2.
    w=.040
    v=h*hypot(1/a,1/b)
    t=1.+e/a+e/b
    A=.90*pi*1.18*1.20
    assert (2.19-1.26)/2-.12>.34
    row('AGP2923','Cast volume',pi*(BORE**2-PIN**2)*.25*POT,'uL/post','Nominal zero flash')
    row('AGP2923','Dispense pressure',128*67.5*.008*.03e-9/(pi*.0002**4)/1.e6,
        'MPa','Newtonian tube check, unmixed A viscosity')
    row('AGP2923','Differential strain',8.e-6*150.*hypot(a,b)/.345*100.,'%','8 ppm/K probe across 150 K')
    for n in (2.,30.):
        f=n*g*w
        axial=f/4*hypot(v,t)
        radial=f/4*(1+sqrt(2)*e/hypot(a,b))
        per=hypot(radial,axial)
        ref='AGP2923 '+str(int(n))+'g'
        row(ref,'Total inertia',f,'N','40 g design check')
        row(ref,'Resultant',per,'N/post','Equal stiffness and no solder credit')
        row(ref,'Mean load',per/A,'MPa','1.18 diameter by 1.20 long, 90% coverage')
        if n==2.:
            assert 3.*per<4.
            row(ref,'Coupon target',4.,'N/post','After environmental exposure')
        else:
            assert per>4.
            row(ref,'Beyond coupon',per/4.,'x','Legacy challenge only')
    area=2.*22.5+4.*13.5
    n=.05*area
    force=.016*2.*g
    row('C502','Mass allowance',force,'N','2g and 16 g')
    row('C502','Total squeeze',n,'N','50 kPa on 99 square mm at load')
    row('C502','Axial friction',.30*n,'N','Trial dry coefficient 0.30')
    row('C502','Residual test',.85,'N','Proof on isolated clamp')
    row('C502','Band to L502',gap,'mm','Rigid nominal to placement allowance')
    row('C502','Allowance net',gap-.12*sqrt(2),'mm','X and Y errors each limited to 0.12')
    assert force*2.<.85<.30*n
    row('C502','20g challenge',force*10.,'N','Above proposed axial proof, no vibration claim')
    # Bound a simply supported blade at minimum proposed hot modulus.
    I=2.20*1.55**3/12.
    span=15.40
    k=48.*6000.*I/span**3
    row('TS9413','Yoke compliance',1./k,'mm/N','Beam screen with E 6 GPa')
    row('TS9413','Yoke bending',2.*span/4*.775/I,'MPa','2 N crown load')
    assert 2./k<.040
    for t in (.48,.50,.52):
        c=(1.-.35/t)*100.
        row('TS9413','Shim '+str(t),c,'%','Trial loaded gap 0.35')
        assert 25.<c<34.
    row('TS9413','Aged shim',100*(1.-.38/.48),'%','0.03 opening or equivalent set at low gauge')
    row('TS9413','Pressure target',1.50/2.86,'MPa','Pressure shim at 1.5 N')
    for gap in (1.43,1.50,1.515):
        ratio=(1.-gap/2.032)
        row('TGP 6000ULM','Gap '+str(gap),ratio*100.,'%','Nominal 0.080 inch stock')
        row('TGP 6000ULM','Load '+str(gap),41.3/1000.*ratio*49.50,'N/shoe','Linear estimate only')
        row('TGP 6000ULM','Thermal '+str(gap),gap*1000./(6.*49.50),'K/W per shoe','Bulk only')
        assert .24<ratio<.30
    checkfile('SupportLoads.csv',rows,save)


if __name__=='__main__':
    from station import body
    save='--write' in sys.argv
    loads(support(body(),native('Power'),save),save)
