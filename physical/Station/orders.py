"""Reconcile installed IDs with distinct articles, workshop stocks and dispenses.

Separate the load-dock column all the way to the consolidated record. The
four joint bills in Load already include those items as assemblies. Values
are net drawing needs or explicitly stated raw blank estimates, never prices.
"""
from collections import Counter,defaultdict
from math import hypot,ceil,pi
from decimal import Decimal as D
import sys
from datums import HERE,PHYSICAL,read
from procurement import keyed,save,HOLD,MEASURE


BRANDS={
    '0031.1613':'Schurter','0031.1631':'Schurter','0314010.MXP':'Littelfuse',
    '1327FP':'Anderson Power','1327G6FP':'Anderson Power','261G3-LPBK':'Anderson Power',
    '9GA0412P6G001':'SANYO DENKI','F20A08005ACFA06E':'Cantherm',
    'MRS25000C1200FCT00':'Vishay','NTCLE100E3103JB0':'Vishay','P70-1000045R':'Harwin',
    **{k:'Molex' for k in ('43020-1000','43020-1200','43025-1000','43025-1200','43030-0002','43031-0002')},
    **{k:'Omron' for k in ('D2F-01','D2F-01F-D3','D2F-01L-D3')},
    **{k:'Vishay Dale' for k in ('RH02522R00FE02','RH02582R00FE02','RH0505R600FE02')},
    **{k:'Schneider Electric' for k in ('XB5AS8442','ZB5AZ902','ZBE102')},
}
REPLACE={
    'DIN 7991 M2 x 22':'DIN 7991 M2 x 25',
    'M2 x 10 d4.0':'DIN 7991 M2 x 10',
    'M2 x 13 d4.0':'DIN 7991 M2 x 16',
    'M2 x 5.1 trim':'DIN 7991 M2 x 6',
    'M2 x 5.45 trim':'DIN 7991 M2 x 6',
    'ST-D2F-M2-22.0':'DIN 912 M2 x 25',
    'ST-D2F-M2-7.25':'DIN 912 M2 x 8',
}
TUBE='ST-Lap-sleeve'
CHEM={'retention compound':'LOCTITE EA E-60HP','silicone V-0':'DOWSIL 3145 RTV grey'}


def units(r):
    return D(r['QtyStationKit']),D(r['QtyLoadDock'])


def trim(n):
    return int(n) if int(n)==n else round(float(n),5)


def upward(length):
    return ceil(length*2-1.e-6)/2.


def blanks(row):
    job=row['Job']
    proc=row['Process']
    dx,dy,dz=(float(row['D'+k]) for k in 'XYZ')
    if proc=='wind':
        data=keyed('Returns','Switch')['S9401' if 'Reset' in row['Instance'] else 'S9672']
        turns=float(data['Active'])
        length=hypot(pi*float(data['D_mm'])*turns,float(data['L0_mm'])-float(data['d_mm']))
        return 'Wire','Ø'+data['d_mm'],upward(length+20.),'mm','Estimated centreline plus 10 at each end'
    if proc=='mould':
        return 'Mould','To '+job,1,'ea','Installed envelope. Quote conditioned parts to drawing'
    # Bounds are in the assembly frame, including sloping fitted members.
    # A square billet encloses the entire transformed part without guessing
    # its lathe axis. A shop can quote a smaller oriented blank from the STEP.
    values=[upward(v+1.) for v in (dx,dy,dz)]
    dims=' × '.join(str(trim(v)) for v in values)
    return 'Billet',dims,1,'ea','Envelope plus 0.50 per face. Excludes grip and parting'


def order(write=False):
    bom=keyed('BOM','Part')
    fix=keyed('Fittings','Part')
    stock=keyed('Materials','Stock')
    flats=keyed('Sheets','ID')|keyed('Cutouts','ID')
    thin=keyed('SmallStock','Part')
    jobs=keyed('Jobs','Job')
    copies=defaultdict(list)
    for r in read(HERE/'Copies.csv'):copies[r['Job']].append(r)
    assert set(jobs)==set(copies)
    book=defaultdict(list)
    debit=Counter()
    fields=['Route','Article','Specification','Form','Unit','StationQty','DockQty','Demand',
            'PartIDs','Jobs','Note','State']
    raw=[['Job','Process','Stock','Form','Unit','PerPiece','QtyStationKit','QtyLoadDock',
          'Required','PartIDs','Note','State']]
    def add(kind,part,source,size,unit,q,d,keys,note,route=''):
        book[kind,part,source,size,unit].append((q,d,keys,note,route))
    def charge(part,q,d):
        debit[part,0]+=q
        debit[part,1]+=d
    for code,r in jobs.items():
        q,d=units(r)
        assert (q,d)==tuple(map(sum,zip(*(units(c) for c in copies[code]))))
        for c in copies[code]:charge(c['Part'],*units(c))
        keys=r['DistinctNames']
        label,form,mult,unit,note=blanks(r)
        if code=='MP-064':
            note+='. Quote dielectric bond and primer separately per Manufacture.md'
        material=r['Material']
        raw.append([code,r['Process'],material,form,unit,mult,q,d,trim((q+d)*D(str(mult))),keys,note,HOLD])
        source=stock[material]['Specification']
        if label=='Mould':
            specs={bom[c['Part']]['Specification'] for c in copies[code]}
            assert len(specs)==1
            source=specs.pop()
            assert '3145' not in source
        add(label,material,source,form,unit,
            q*D(str(mult)),d*D(str(mult)),keys,note,code)
    covered=set()
    for part,r in bom.items():
        q,d=units(r)
        proc=r['Process']
        mat=r['Material']
        code=r['Routing']
        if code in flats:
            sheet=flats[code]
            material=sheet['Stock']
            assert material==mat,(code,material,mat)
            covered.add(code)
            gauge=thin[part]['CutGauge_mm'] if part in thin else sheet['t_mm']
            size='t'+gauge
            source=stock[material]['Specification']
            if code=='SF-23':
                source='BERGQUIST SIL PAD TSP A2000'
            w,h=[D(sheet[k]) for k in ('WidthU_mm','HeightV_mm')]
            dims=' × '.join(map(str,(w,h)))+' × '+gauge
            note='Sum of bounding rectangles before nesting, gauge in mm'
            raw.append([code,proc,material,dims,'mm2',trim(w*h),q,d,trim((q+d)*w*h),part,note,HOLD])
            add('Flat',material,source,size,'mm2',q*w*h,d*w*h,part,note,code)
        elif proc=='supplier':
            add('Catalog',part,BRANDS[part],r['Description'],'ea',q,d,part,
                'Manufacturer part with supplied subcomponents. See Sources.csv')
        elif proc in ('Buy','Shorten'):
            name=REPLACE.get(part,part)
            details=fix.get(name,r)
            model=details.get('Profile',r['Specification'])
            spec=details.get('OriginalStock',r['Source']).split(' x25')[0]
            if name=='DIN 7984 M3 x 6':spec='Accu 8721 SSCL-M3-6-A2'
            add('Fastener',name,spec,model,'ea',q,d,part,
                'Gauge then shorten per Fittings.csv' if proc=='Shorten' else 'Gauge per Fittings.csv')
        elif proc in MEASURE:
            name=CHEM.get(mat,mat)
            form='One-part RTV' if proc=='pot' else ('Solder' if proc=='join' else 'Two-part epoxy')
            add('Dispense',name,'Net CAD volume',form,
                'mm3',D(r['VolumeStation_mm3']),D(r['VolumeLoad_mm3']),part,
                'Net installed only. See separate process allowances')
        elif part==TUBE:
            add('Sleeve',part,'Custom lined thin wall','5.60 long recovered','ea',q,d,part,
                'Sort on Ø2.00 to OD 2.45 maximum. See Materials.csv')
        elif part=='C3-FLEX-24':
            # Reserve process trim once for the same four jackets listed by Harness.
            keywires=keyed('KeyHarness','Net')
            cuts=defaultdict(list)
            for a in read(PHYSICAL/'Harness'/'Blanks.csv'):
                if a['Source']!='Station key':continue
                wire=keywires.pop(a['Piece'])
                assert a['Stock']=='6712' and a['Qty']=='1' and a['A']==wire['Crimp']
                assert a['Installed_mm']==wire['NominalCut_mm'] and a['Color'] in ('Orange','Blue')
                cuts[a['Color']].append(D(a['Rough_mm'])+D(a['PlusMinus_mm']))
            assert not keywires and q==D('153.163') and d==0
            length=sum(map(sum,cuts.values()))
            form=f"Orange {trim(sum(cuts['Orange']))}, blue {trim(sum(cuts['Blue']))}"
            add('Wire','Alpha Wire 6712','24 AWG EcoWire',form,'mm',length,d,part,
                f'Includes trim and upper cut tolerance in Harness/Blanks.csv. Developed {q} per KeyHarness.csv. Count once')
        else:
            assert code in ('By instance','Fittings.csv'),(part,code)
            continue
        charge(part,q,d)
    assert covered==set(flats)
    for part,r in bom.items():
        assert units(r)==(debit[part,0],debit[part,1]),part
    assert set(BRANDS)=={k for k,r in bom.items() if r['Process']=='supplier'}
    assert all(k in REPLACE for k,v in fix.items() if v['BuyOrMake']=='Shorten')
    rows=[fields]
    for (kind,name,spec,dims,unit),records in sorted(book.items()):
        a,b,keys,notes,ids=zip(*records)
        q,d=sum(a),sum(b)
        rows.append([kind,name,spec,dims,unit,trim(q),trim(d),trim(q+d),' | '.join(keys),
                     ' | '.join(k for k in ids if k),' / '.join(sorted(set(notes))),HOLD])
    for key,n in (('DIN 7991 M2 x 6',110),('DIN 7991 M2 x 10',12),('DIN 912 M2 x 8',42)):
        item,=[r for r in rows if r[1]==key]
        assert item[5]==n
    save('Purchase',rows,write)
    save('Blanks',raw,write)
    print(len(bom),'families. Raw jobs',len(raw)-1,'orders by source, grade and form',len(rows)-1)
    print(Counter(r[0] for r in rows[1:]))


if __name__=='__main__':
    order('--write' in sys.argv)
