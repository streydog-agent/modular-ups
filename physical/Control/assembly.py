"""Extract board datums, package envelopes and all hand-wired terminals."""
import csv
import io
import math

from substrate import (k, HERE, SOURCE, WIDTH, HEIGHT, SITE, CIRCUIT, ENDPOINTS,
                       MOUNTS, PAIRS, DNP, rows, box, point, as_mm)


def schedule(name,header,records,write):
    buf=io.StringIO()
    writer=csv.writer(buf,lineterminator='\n')
    writer.writerow(header.split())
    writer.writerows(records)
    target=HERE/(name+'.csv')
    if write:
        target.write_text(buf.getvalue())
    assert target.read_bytes()==buf.getvalue().encode(),f'Stale {name}'


def allowance(ref,lid,pop):
    if pop=='HOLE':
        return 0,'M2.5 NPTH. Reserve diameter 7 for hardware'
    if pop=='DNP':
        return 0,'Development open. Do not populate'
    if pop=='LAND':
        if ref+'.1' in ENDPOINTS:
            return (2.7 if ref in {'J6815','J6816'} else 2.2),'Hand joint. Independent comb and bend external'
        return 0,'Cold probe only'
    lib,part=lid.split(':')
    if part=='VO14642AABTR':
        return 4.5,'Vishay 81646 p7. Allow body plus standoff and solder'
    if part=='RGX0011A':
        return 1.3,'TI 4221908/A. Height max 1 plus assembly'
    if part.startswith('Texas_DDF0008A'):
        return 1.4,'TI 4222047/E. Height max 1.1 plus assembly'
    if lib=='Oscillator':
        return 1.5,'Abracon ASE. Height max 1.2 plus assembly'
    height={'C_0603_1608Metric':1.3,'C_0805_2012Metric':1.7,
            'C_1210_3225Metric':3.1,'L_Coilcraft_XAL5030-XXX':3.5,
            'L_0603_1608Metric':1.4, 'DCU0008':1.4}.get(part)
    if height is None:
        height={'Resistor_SMD':1.1,'Package_SO':2.2,'Package_TO_SOT_SMD':1.8,
                'Package_QFP':2.1,'Fuse':1.5}[lib]
    return height,part+' mounting allowance'


def extract(board,write):
    placements,leads=[],[]
    bom={r['Ref']:r for r in rows(SOURCE/'BOM.csv')}
    fps={f.GetReference():f for f in board.GetFootprints()}
    assert len(fps)==len(board.GetFootprints())==459
    assert fps.keys()==CIRCUIT.keys()|MOUNTS.keys()
    assert {r for r,f in fps.items() if f.IsDNP()}==DNP
    for ref,f in sorted(fps.items()):
        x,y=point(f.GetPosition())
        assert not f.IsFlipped(),ref
        pop=CIRCUIT[ref]['Population'] if ref in CIRCUIT else 'HOLE'
        assert f.IsExcludedFromPosFiles()==(pop!='FIT')
        assert f.IsExcludedFromBOM()==(pop in ('LAND','HOLE'))
        lid=f.GetFPIDAsString()
        h,basis=allowance(ref,lid,pop)
        assert 0<=h<=float(SITE['front_mm'])
        assert (ref in bom)==(pop=='FIT')
        f.BuildCourtyardCaches()
        l,t,r,d=box(f.GetCourtyard(f.GetLayer()).BBox())
        if pop=='HOLE':
            assert (x,y)==MOUNTS[ref]
            l,t,r,d=x-3.5,y-3.5,x+3.5,y+3.5
            pad=next(iter(f.Pads()))
            assert pad.GetAttribute()==k.PAD_ATTRIB_NPTH and as_mm(pad.GetDrillSize())==(2.7,2.7)
        else:
            assert CIRCUIT[ref]['Footprint']==lid
            assert CIRCUIT[ref]['Value']==f.GetValue()
            for u,v in MOUNTS.values():
                assert math.hypot(max(l-u,u-r,0),max(t-v,v-d,0))>=3.5,ref
        assert 0<=l<r<=WIDTH and 0<=t<d<=HEIGHT,(ref,l,t,r,d)
        mpn=bom.get(ref,{}).get('Candidate_MPN','')
        placements.append([ref,f.GetValue(),mpn,lid,pop,'F',x,y,f.GetOrientationDegrees(),
                           l,t,r,d,h,0,basis])
        for p in sorted(f.Pads(),key=lambda a:a.GetNumber()):
            i=p.GetNumber()
            key=ref+'.'+i
            if key not in ENDPOINTS:
                continue
            net=p.GetNetname().rsplit('/',1)[-1]
            assert net==ENDPOINTS[key]['Net']
            assert pop=='LAND' and not p.IsOnLayer(k.F_Paste)
            u,v=point(p.GetPosition())
            w,a=as_mm(p.GetSize())
            if round(p.GetOrientationDegrees()/90)%2:
                w,a=a,w
            if ref in PAIRS:
                assert u==round(35+2.8*PAIRS.index(ref),6) and v==2.5
                assert (w,a)==((1.8,3.4) if ref in {'J6815','J6816'} else (1.,2.))
            leads.append([ref,i,net,'F',u,v,w,a])
    assert len(leads)==71 and {a+'.'+i for a,i,*_ in leads}==ENDPOINTS.keys()
    schedule('Assembly','Ref Value MPN Footprint Population Side X_mm Y_mm Rotation_deg '
             'Left_mm Top_mm Right_mm Bottom_mm Height_mm Underhang_mm Height_basis',placements,write)
    schedule('Terminals','Ref Pin Net Side X_mm Y_mm Width_mm Height_mm',leads,write)


if __name__=='__main__':
    from argparse import ArgumentParser
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--board',default=str(HERE/'Control.kicad_pcb'))
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    extract(k.LoadBoard(args.board),args.write)
