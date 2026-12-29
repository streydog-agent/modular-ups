"""Independent numerical checks of issued tables. No CAD or generator imports."""
from collections import Counter
import csv
from decimal import Decimal as D
from math import ceil, prod, radians, sqrt, tan
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rows(file):
    with (ROOT/(file+'.csv')).open(newline='') as f:
        return list(csv.DictReader(f))


def package():
    outside = rows('Case/Outside')
    def spans(r):
        return tuple(D(r[k+'_mm']) for k in 'XYZ')
    maximum = tuple(map(sum,zip(*(spans(r) for r in outside[:-2]))))
    assert maximum==spans(outside[-2]) and prod(maximum)<20000000<prod(spans(outside[-1]))
    for r in (outside[0],*outside[-2:]):
        assert prod(spans(r))==D(r['Envelope_L'])*1000000
    print('Maximum mm',*maximum,'L',prod(maximum)/1000000,
          'extra Z to 20 L',round(20000000/prod(maximum[:2])-maximum[2],5))
    for source,keys in (
        ('Case/Bends','Gauge_mm InsideR_mm KTrial Degrees Allowance_mm'),
        ('Station/Folds','t_mm Ri_mm K Deg BA_mm'),
        ('Load/Brake','Thickness_mm Radius_mm Kfactor Angle_deg BA_mm')):
        for r in rows(source):
            t,radius,k,angle,ba = (float(r[q]) for q in keys.split())
            neutral = radians(angle)*(radius+k*t)
            assert abs(neutral-ba)<.000051, r
            if 'BD_mm' in r:
                deduction = 2*(radius+t)*tan(radians(angle)/2)-neutral
                assert abs(float(r['BD_mm'])-deduction)<.000051, r
    for folder,files in (
        ('Case/Flats',[r['Path'].split('/')[-1] for r in rows('Case/Flats')]),
        ('Station/Profiles',[r['Path'].split('/')[-1] for r in rows('Station/Sheets')]+
                            [r['Profile'] for r in rows('Station/SmallStock')]),
        ('Load/Flats',[r['File'] for r in rows('Load/FlatCheck')])):
        assert sorted(files)==sorted(p.name for p in (ROOT/folder).glob('*.dxf')), folder
        print(folder,len(files),'unique DXFs')


def stock():
    orders = rows('Station/Purchase')
    assert all(D(r['Demand'])==D(r['StationQty'])+D(r['DockQty']) for r in orders)
    harness = rows('Harness/Purchase')
    load = [r for r in rows('Load/BOM') if r['Unit']!='asm']
    case = [r for r in rows('Case/BOM') if r['Process']!='installed reference']
    assert list(map(len,(orders,harness,load,case)))==[198,34,121,142]
    assert sum(D(r['KitUSD'] or 0) for r in case)==D('154.89')
    flats = Counter()
    for r in rows('Station/BOM'):
        if r['Unit']=='ea':
            flats[r['Routing']] += int(r['QtyStationKit'])+int(r['QtyLoadDock'])
    sheets = rows('Station/Sheets')+rows('Station/Cutouts')
    assert all(flats[r['ID']]==int(r['QtyKit']) for r in sheets)
    assert sum(int(r['QtyKit']) for r in sheets)==215
    for shop,items,count in (('Case/Flats',case,175),('Load/Stock',load,35)):
        by_part = {r['Part']:r for r in items}
        assert sum(int(r['Qty']) for r in rows(shop))==count
        for r in rows(shop):
            ordered = by_part[r['Part']]
            assert ordered['Qty']==r['Qty']
            if r.get('Profile')=='Knife':
                assert ordered['Operation']=='route or knife'
    for card,n in (('Power',228),('Control',267),('Inverter',5)):
        assert sum(r['Population']=='FIT' for r in rows(card+'/Assembly'))==n
    # The load bill books both flexible spans on the appliance. Packed mass
    # apportions them between the two halves and must preserve the total.
    mass = Counter()
    for r in rows('Case/Mass'):
        mass[r['Group']] += D(r['Kit_g'])
    assert mass['LoadAdapter']+mass['LoadOEM']==sum(D(r['Trial_g']) for r in rows('Load/Weight'))
    limits = dict(Station=3*1900,Shell=2900,Deck=3800,LoadAdapter=1600,LoadOEM=2650)
    assert set(limits)==set(mass) and all(mass[k]<v for k,v in limits.items())
    print('Trial packed grams',sum(mass.values()),'structural comparison',sum(limits.values()))
    # Use each cut list exactly once. The four end-key cuts belong to Station.
    bulk,key,lead,dock = (Counter() for _ in range(4))
    for r in rows('Harness/Blanks'):
        if r['Source'].startswith('Integral '):
            continue
        owner = {'Bulk':bulk,'Station key':key}[r['Source']]
        owner['Alpha '+r['Stock']+' '+r['Color']] += int(r['Qty'])*(D(r['Rough_mm'])+D(r['PlusMinus_mm']))
    assert bulk=={r['Part']:D(r['QtyKit']) for r in harness if r['Type']=='Wire'}
    end, = [r for r in orders if r['PartIDs']=='C3-FLEX-24']
    assert key=={'Alpha 6712 Orange':106,'Alpha 6712 Blue':105} and sum(key.values())==D(end['Demand'])
    external = {r['Ref']:r for r in case if r['Unit']=='cuts'}
    for r in rows('Case/Cuts'):
        if r['State']!='Packed':
            continue
        order = external.pop(r['Piece'])
        assert (r['Candidate'],r['Sets'])==(order['Part'],order['Qty'])
        lead[r['Candidate']+' '+order['Item'].split()[0]] += int(r['Sets'])*(D(r['Rough'])+D(r['RoughPlusMinus']))
    assert not external
    for r in rows('Load/ControlStock')+rows('Load/Bond'):
        name = 'Alpha '+r['Series']+' '+r['Colour'] if r['Piece']!='FG' else 'Alpha 6718 GN/YL'
        blank = int(r['TrialBlank_mm'])
        assert blank==ceil(12+D(r['Centreline_mm']))
        dock[name] += blank
    assert dock=={r['Part']:int(r['Qty']) for r in load if r['Unit']=='mm'}
    totals = [sum(c.values()) for c in (bulk,key,lead,dock)]
    print('Alpha mm, Harness / cap / clip pairs / Load',*totals,'total',sum(totals))
    assert sum(totals)==D('43001.4')


def jackets():
    c3 = {r['Net']:r for r in rows('../electronics/Interconnect/Wires') if 'S9400.' in r['Terminals']}
    cuts = {r['ID']:r for r in rows('Harness/Cuts')}
    stop = {k:r for k,r in cuts.items() if r['A'].startswith('S9400.')}
    assert {k:r['A'] for k,r in stop.items()}==dict(
        H126='S9400.11',H066='S9400.12',H074='S9400.21',H057='S9400.22')
    for r in stop.values():
        planned = c3.pop(r['Group'])
        assert planned['AWG']=='24' and r['A'] in planned['Terminals'].split(' / ')
        assert (r['Stock'],r['AWG'],float(r['StripA_mm']))==('6713','22',6.50)
    assert not c3
    wire = {r['SKU']:r for r in rows('Harness/Wire')}
    margin = []
    for r in rows('Harness/Forms'):
        cut = cuts[r['ID']]
        if r['Surface']!='Jacket' or not r['R_mm'] or cut['Stock'] not in wire:
            continue
        item = wire[cut['Stock']]
        d = 25.4*(float(item['NomOD_in'])+float(item['PlusMinus_in']))
        margin.append((float(r['R_mm'])-(float(item['MinInside_D'])+.5)*d,r['ID']))
    gap,ref = min(margin)
    assert ref=='H052' and 0<gap<.10
    assert abs(min(g for g,k in margin if k in stop)-.1853)<1e-6
    load = rows('Load/ControlStock')
    assert [(r['Piece'],r['AWG'],r['Series']) for r in load if r['AWG']!=r['FrozenAWG']]==[
        (p,'20','6714') for p in ('INTERLOCK','SEAT','LOCK','STOP')]
    reserve = min(float(r['RminJacket_mm'])-6*float(r['ODmax_mm']) for r in load)
    assert abs(reserve-.086)<1e-6
    print('Jacket arcs',len(margin),'min 5D inside mm',ref,round(gap,4),'Load 6D centre',round(reserve,4))


def power():
    run, = [r for r in rows('../electronics/Control/Reconcile') if r['Stage']=='run']
    watts = [float(run['Member_W'])]*2+[float(run['Key_W'])]
    assert abs(sum(watts)-float(run['Three_stations_W']))<1e-6
    gross = (450/.91+sum(watts)/.80)/3
    net = [gross-v/.80 for v in watts]
    assert abs(sum(net)*.91-450)<1e-6
    paths = {r['Path']:r for r in rows('Harness/PathsR')}
    copper = sum(float(paths[k]['mOhm85']) for k in ('Boot','CaseMain','CaseTails'))/1000
    link = float(paths['F101cold']['mOhm20'])/1000
    series = copper+link
    print('Run at 50 V, gross W',round(gross,4),'net W',*[round(v,4) for v in net])
    print('Boost / V / A if V at board / A if V at post / board V / copper W / F101 W')
    for eta in (.95,.90,.80):
        for v in (12.,24.):
            need = gross/eta
            current = 2*need/(v+sqrt(v*v-4*series*need))
            board = v-series*current
            assert abs(board*current-need)<1e-6
            if v==12 and eta==.95:
                assert need/v<16<current
            print(*[round(x,5) for x in (eta,v,need/v,current,board,copper*current**2,link*current**2)])
    # Cross-check the optimistic, zero-distribution-loss rows by station.
    for v in (12.,24.):
        selected = [r for r in rows('Power/Demand') if r['Aux']=='run' and r['Split']=='equal'
                    and tuple(float(r[k]) for k in ('NTS_eta','P1_V','Boost_eta','Loaded_V'))==(.91,50,.95,v)]
        for i,r in enumerate(sorted(selected,key=lambda t:t['Station'])):
            assert abs(float(r['J7840_K402_A'])-gross/.95/v)<1e-6
            assert abs(float(r['J7844_J554_A'])-net[i]/50)<1e-6
        assert len(selected)==3


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions')
    package()
    stock()
    jackets()
    power()
