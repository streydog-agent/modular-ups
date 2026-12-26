"""Independent OpenCascade checks on installed FreeCAD solids. B2 must be zero."""
from math import hypot
import FreeCAD as App
import Part
from common import HERE,CAD,KICAD,rows,table

V=App.Vector
d=App.openDocument(str(CAD.parent/'Source.FCStd'))
d.recompute()
parts={o.Members:o.Shape for o in d.Objects if o.TypeId=='Part::Feature'}
assert 'MP_FanSeal' in parts and all(o.Placement.Base.Length<1.e-6 for o in d.Objects if o.TypeId=='App::Part')
gauge=Part.read(str(HERE/'Gauge.step'))
pads={b:[(s,s.BoundBox) for s in parts[f'DP2_{b}_Lands'].Solids] for b in ('Control','Power')}


def close(a,b):
    assert abs(a-b)<1.e-5,(a,b)


def gap(a,b):
    return a.distToShape(b)[0]


def touch(a,b):
    close(gap(a,b),0)


def at(x,y,b):
    return max(abs(x-b.Center.x),abs(y-b.Center.y))<1.e-5


def joints():
    for r in rows(HERE/'Gauge.csv'):
        ref,n=r['ref'],r['pin']
        if not ref.startswith(('L','C')):continue
        key='DP2_'+ref
        x,y=float(r['X_mm']),float(r['Y_mm'])
        lead,=[s for s in parts[key].Solids if at(x,y,s.BoundBox) and s.BoundBox.ZMax>90.5]
        tip=lead.BoundBox.ZMax
        free=gap(lead,gauge)
        assert free>.09
        roof=gap(lead,parts['MECH_Cooler'])
        assert roof>4
        if r['aperture']=='Support':
            d0=gap(lead,parts['DP2_Power'])
            close(d0,.51)
            yield [ref,n,x,y,free,d0,'','','','',roof]
            continue
        top,bottom=sorted([s for s,b in pads['Power'] if at(x,y,b)],
                          key=lambda s:-s.BoundBox.ZMin)
        wall=parts[f'{key}_{n}_Wall']
        solder=parts[f'{key}_{n}_Solder']
        close(gauge.common(lead).Volume,0)
        for a,b in [(wall,top),(wall,bottom),(solder,top),(solder,bottom),
                    (lead,solder),(wall,solder)]:
            touch(a,b)
            close(a.common(b).Volume,0)
        for a,b,c in [(top,90.42,90.49),(bottom,88.91,88.98),(wall,88.98,90.42),
                      (solder,88.91,90.87)]:
            close(a.BoundBox.ZMin,b)
            close(a.BoundBox.ZMax,c)
        d0=gap(lead,wall)
        coil=ref.startswith('L')
        close(d0,.77-hypot(.38,.26) if coil else .2)
        rear=88.91-(88.75 if coil else 84.90)
        lip=tip-solder.BoundBox.ZMax
        # Allow .10 each for seat height and card thickness, and either
        # .50 short lead or .10 short trim on the incoming capacitor.
        yield [ref,n,x,y,free,d0,tip-90.49,lip,lip-.2-(.50 if coil else .10),rear,roof]


def harness():
    native={r['reference']:r for r in rows(KICAD/'Pins.csv') if r['reference'].startswith('J')}
    links={tuple(k.strip() for k in r['title'].split('/')):r['key']
           for r in rows(CAD/'Source.csv') if r['deck']=='Harness' and r['title'].startswith('J')}
    pairs=rows(KICAD.parent/'firmware/sync/Pairs.csv')+[dict(Power='J552',Control='J563',net='PGND')]
    for row in pairs:
        a,b,net=row['Power'],row['Control'],row['net']
        for board,ref in [('Power',a),('Control',b)]:
            p=native[ref]
            assert p['board']==board and p['net'].lstrip('/')==net
            u,v=float(p['u_mm']),float(p['v_mm'])
            x,y=(77-u,107+v) if board=='Power' else (8+u,25+v)
            (land,bb),=[(s,q) for s,q in pads[board] if at(x,y,q)]
            if a=='J589':
                contact,link='MP_'+ref+'_Joint','MP_J589_Cu'
            elif a=='J552':
                contact,link=('MECH_Power090','MECH_Power089') if board=='Power' else ('W01_F563','MP_M06')
                touch(parts['MECH_Power089'],parts['MP_M06'])
            else:
                contact,link=links[ref,net,'contact allowance'],links[a,net,b]
            joint=parts[contact]
            c=joint.BoundBox
            inset=min(c.XMin-bb.XMin,bb.XMax-c.XMax,c.YMin-bb.YMin,bb.YMax-c.YMax)
            assert inset>0,(ref,inset)
            touch(joint,land)
            touch(joint,parts[link])
            yield [board,ref,net,contact,link,inset,gap(joint,land),gap(joint,parts[link])]


def interfaces():
    def check(seq):
        for a,b in zip(seq,seq[1:]):
            touch(parts[a],parts[b])
    for i in (1,2):
        lower=f'MP_Q{i+4}02_'
        check(['MP_Collector',lower+'Lower',lower+'Film','DP2_Power'])
        close(parts[lower+'Lower'].BoundBox.ZLength,.450)
        for kind in ('SW','LEG'):
            prefix=f'MP_{kind}{i}_'
            keys=[prefix+s for s in ('Copper','Mask','Bond','Tile','Top')]
            check(['DP2_Power',*keys,'MP_Cap'])
            for key,width in zip(keys,(.070,.010,.175,.50,.10)):
                close(parts[key].BoundBox.ZLength,width)
                close(parts[key].common(parts['DP2_Power']).Volume,0)
        q=f'MP_L50{i}_'
        for leg in 'AB':
            check(['MECH_Base',q+'Bond'+leg,q+'Stand',q+'Bed',f'DP2_L50{i}',q+'Seat','DP2_Power'])
    for s in ('MP_Cap','MP_Collector'):
        check([s,s+'Bond','MECH_Cooler'])
    check(['MECH_Fan','MP_FanSeal','MECH_Cooler019'])
    for i in (0,1):
        check(['DP2_C502','MP_Jacket',f'MP_Collar{i}',f'MP_Bracket{i}'])
    # The central 10 x 12 projected exclusion is extended down to the floor.
    vent=Part.makeBox(10,12,19,V(55,141.5,9))
    for key,part in parts.items():
        if key!='MP_Vent' and part.BoundBox.intersect(vent.BoundBox):
            assert vent.common(part).Volume<1.e-5,key
    # Cylinder sweep conservatively books the whole outer radius of blade
    # travel. Include frame and mounting posts, omit rotor and hub proxies.
    rotor=parts['MECH_Fan003'].BoundBox
    swept=Part.makeCylinder(17.3,rotor.ZLength,V(29.5,37.5,rotor.ZMin))
    for key,part in parts.items():
        if key in {'MECH_Fan001','MECH_Fan002','MECH_Fan003'}:continue
        if part.BoundBox.intersect(swept.BoundBox):
            assert swept.common(part).Volume<1.e-5,key
    # Vertical removal of the frame after releasing the upper duct.
    pull=Part.makeBox(40,40,50,V(9.5,17.5,90.2))
    for key,part in parts.items():
        if key.startswith('MECH_Fan') or key in {'MECH_Cooler019','MP_FanSeal'}:continue
        if part.BoundBox.intersect(pull.BoundBox):
            assert pull.common(part).Volume<1.e-5,key
    for a,b,t in [('DP2_L502','MECH_Boards007',.45),('DP2_L501','DP2_L502',.90),
                  ('DP2_L501','MP_Collector',.705),('DP2_L502','MP_Collector',.705),
                  ('DP2_C502','MECH_Base',.45),('MP_J589_Jacket','MP_Collar0',.45),
                  ('MP_J589_Jacket','DP2_Control',.45),('MP_Jacket','MP_M04',.45),
                  ('DP2_C502_2_Solder','DP2_D504',.45),('DP2_C502_1_Solder','DP2_D503',.45),
                  ('DP2_L501_2_Solder','MP_Cap',.45),('DP2_L502_2_Solder','MP_Cap',.45),
                  ('MECH_Fan','MECH_Cooler019',.75),('MECH_Fan','MECH_Cooler019',1.15),
                  ('MECH_Fan003','MECH_Cooler019',.75)]:
        g=gap(parts[a],parts[b])
        assert g>0
        yield a,b,g,t,g-t


def metal():
    lands={(r['ref']+'.'+r['pin'],r['face']):r for r in rows(CAD/'Lands.csv') if r['board']=='Power'}
    for which,face,refs in [('MP_Collector','B.Cu','C527.2 C518.2 C612.1 C612.2 D611.1'),
                            ('MP_Cap','F.Cu','L501.2 L502.2')]:
        for ref in refs.split():
            row=lands[ref,face]
            x,y=77-float(row['u']),107+float(row['v'])
            (land,bb),=[(s,q) for s,q in pads['Power'] if at(x,y,q) and
                        ((q.ZMin>90) if face=='F.Cu' else (q.ZMax<89))]
            delta=gap(land,parts[which])
            for motion,bead in ((.20,.10),(.45,.10)):
                margin=delta-motion-bead
                yield [which,ref,row['net'],delta,motion,bead,margin,'review' if margin>0 else 'budget exhausted']


table('Metal','hardware pad net nominal_mm radial_motion_mm extra_fillet_mm left_mm trial',metal())
table('Joints','ref pin X_mm Y_mm plate_clear_mm finished_bore_clear_mm above_Cu_mm above_fill_mm adverse_above_fill_mm body_to_back_land_mm roof_gap_mm',joints())
table('Harness','board ref net contact link edge_margin_mm land_gap_mm wire_gap_mm',harness())
table('Installed','first second gap_mm trial_closure_mm left_mm',interfaces())
App.closeDocument(d.Name)
