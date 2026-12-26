"""Re-open the DP2 source and intersect opposed faces in the installed pose."""
from data import MECH, read, save
import FreeCAD as App
import Part


def contacts(bodies):
    def seat(a,b,z):
        def flats(key):
            for face in bodies[key].Faces:
                box = face.BoundBox
                if max(abs(box.ZMin-z),abs(box.ZMax-z))<1.e-5:
                    yield face
        g = bodies[a].distToShape(bodies[b])[0]
        area = sum(f.common(t).Area for f in flats(a) for t in flats(b))
        assert g<1.e-5 and area>1.e-4, (a,b,z,g,area)
        return dict(lower=a,upper=b,Z_mm=z,gap_mm=g,face_mm2=area)
    roof = 'MECH_Cooler'
    for q in ('Q502','Q602','Q503','Q603'):
        yield seat('DP2_'+q,'MP_'+q+'_Upper',91.85)
        yield seat('MP_'+q+'_Upper','MP_Cap',92.15)
    for p in (1,2):
        q = f'MP_Q{p+4}02_'
        l = f'MP_L50{p}_'
        for s in (f'MP_SW{p}_',f'MP_LEG{p}_'):
            seq = ['DP2_Power']+[s+k for k in ('Copper','Mask','Bond','Tile','Top')]+['MP_Cap']
            for a,b,z in zip(seq,seq[1:],(90.42,90.49,90.50,90.675,91.175,91.275)):
                yield seat(a,b,z)
        yield seat('MP_Collector',q+'Lower',88.45)
        yield seat(q+'Lower',q+'Film',88.90)
        yield seat(q+'Film','DP2_Power',88.98)
        for leg in 'AB':
            yield seat('MECH_Base',l+'Bond'+leg,9.)
            yield seat(l+'Bond'+leg,l+'Stand',9.2)
        yield seat(l+'Stand',l+'Bed',64.71)
        yield seat(l+'Bed',f'DP2_L50{p}',65.51)
        yield seat(f'DP2_L50{p}',l+'Seat',88.75)
        yield seat(l+'Seat','DP2_Power',88.9)
        d = f'D50{p+2}'
        yield seat('DP2_'+d,'MP_'+d+'_Pad',96.)
        yield seat('MP_'+d+'_Pad',roof,97.)
    for a in ('MP_Cap','MP_Collector'):
        yield seat(a,a+'Bond',96.8)
        yield seat(a+'Bond',roof,97.)
    yield seat('MECH_Fan','MP_FanSeal',110.2)
    yield seat('MP_FanSeal','MECH_Cooler019',111.25)
    for n in range(35):
        root = f'MP_Root{n:02d}'
        yield seat(roof,root,102.)
        yield seat(root,f'MP_Fin{n:02d}',102.1)


def passages(bodies):
    # Axial clearance check with channel solids continued past the rear panel.
    # Inlet gauge covers the full fan projection above the grille.
    def gauge(name,x0,y0,z0,w,d,h):
        s = Part.makeBox(w,d,h,App.Vector(x0,y0,z0))
        hits = []
        checks = 0
        for key,part in bodies.items():
            if not part.BoundBox.intersect(s.BoundBox):
                continue
            checks += 1
            if part.common(s).Volume>1.e-5:
                hits.append(key)
        assert not hits,(name,hits)
        return dict(gauge=name,X=x0,Y=y0,Z=z0,width=w,depth=d,height=h,
                    candidates=checks,hits=len(hits))
    for n in range(34):
        yield gauge('channel '+str(n+1),7.8+n*70.9/34,68.,102.,70.9/34-.5,112.,9.)
    yield gauge('inlet',9.5,17.5,112.,40.,40.,30.)


def tolerances(bodies):
    # Positive clearances can still miss controlled manufacturing windows.
    fan,cap = (bodies[k] for k in ('MECH_Fan','MECH_Cooler019'))
    assert abs(fan.Volume-11076.992927)<1.e-4
    top = sum(f.Area for f in cap.Faces if f.BoundBox.ZMin>111.99999)
    assert abs(top-9774.217717)<1.e-4
    # XY translation and vertical closure are separate sensitivities.
    # For unformed silicone the bounds are process trials, not OEM ratings.
    def gauge(name,nom,allow,lo,hi,free=None):
        return dict(item=name,nominal_mm=nom,allowance_mm=allow,min_mm=nom-allow,max_mm=nom+allow,
                    trial_floor_mm=lo,trial_ceiling_mm=hi if hi else '',
                    verdict='outside' if nom-allow<lo-1.e-6 or (hi and nom+allow>hi+1.e-6) else 'inside',
                    free_mm=free or '',squeeze_pct=100*(1-nom/free) if free else '',
                    min_squeeze_pct=100*(1-(nom+allow)/free) if free else '',
                    max_squeeze_pct=100*(1-(nom-allow)/free) if free else '')
    def zspan(name):
        return bodies['MP_'+name].BoundBox.ZLength
    gap = fan.distToShape(cap)[0]
    assert abs(gap-1.05)<1.e-5, gap
    yield gauge('fan to relieved grille',gap,.5+.10+.10+.05,.25,None)
    yield gauge('fan seal stock',zspan('FanSeal'),.75,.7*1.30,.9*1.30,1.30)
    yield gauge('fan seal selected',zspan('FanSeal'),.10,.7*1.30,.9*1.30,1.30)
    for h in (19.5,20.5):
        free = (gap+20-h)/.8
        yield gauge(f'seal selected for {h} mm frame',gap+20-h,min(.10,.08*free),
                    .7*free,.9*free,free)
    yield gauge('fan radial rebate',.8,.15+.15+.1,.25,None)
    yield gauge('fan to left cheek',.8,.15+.15+.1,.25,None)
    yield gauge('short post top to pocket',2.20,.10+.10+.10,1.75,None)
    yield gauge('fin channel width',70.9/34-.50,.05+.10,1.45,None)
    yield gauge('fin root adhesive',zspan('Root00'),.05,.075,.125)
    yield gauge('AlN upper compound inset',.30,.10+.10+.15,.05,None)
    yield gauge('AlN upper compound inset selected',.30,.05+.05+.05,.05,None)
    for k,lo,hi,err in [('Q502_Upper',.20,.40,.15+.05+.05+.10),
                        ('Q502_Lower',.35,.55,.05+.05+.10),
                        ('SW1_Bond',.125,.225,.05+.05+.10),
                        ('SW1_Top',.075,.125,.05+.05+.05),
                        ('CapBond',.15,.25,.05+.05+.05),
                        ('CollectorBond',.15,.25,.05+.05+.05)]:
        yield gauge(k,zspan(k),err,lo,hi)
        yield gauge(k+' fixture target',zspan(k),min(.05,(hi-lo)/4),lo,hi)
    for k in ('D503_Pad','D504_Pad'):
        yield gauge(k+' nominal stock',zspan(k),.15,.70*1.016,.90*1.016,1.016)
        yield gauge(k+' selected',zspan(k),.08,.70*1.25,.90*1.25,1.25)
    for ref in ('L501','L502'):
        t = zspan(ref+'_Bed')
        yield gauge(ref+' unsorted height',t,.51+.10+.05+.03,.70*1.016,.90*1.016,1.016)
        yield gauge(ref+' matched stand',t,.05,.70*1.016,.90*1.016,1.016)


if __name__=='__main__':
    d = App.openDocument(str(MECH.parent/'Source.FCStd'))
    d.recompute()
    shapes = {o.Members:o.Shape for o in d.Objects if o.TypeId=='Part::Feature'}
    assert set(shapes)=={p['key'] for p in read(MECH/'Source.csv')}
    save('Interfaces',contacts(shapes))
    save('Passages',passages(shapes))
    save('Gauges',tolerances(shapes))
    App.closeDocument(d.Name)
