"""Count the packed occurrence tree once, with explicit article boundaries."""
from collections import Counter,defaultdict
from tempfile import TemporaryDirectory
from pathlib import Path
import csv,sys
HERE=Path(__file__).resolve().parent
COLUMNS=['Group','Ref','Item','Qty','Unit','Part','Stock','Process','KitUSD','Evidence','Note','State']
IMPORTED={
 'Station':'Enclosure with installed hardware and battery receptacle',
 'Harness':'Formed internal wire harness',
 'Member':'S9685 contact and blank',
 'Pilot':'S9685 contact and pilot key on S02',
 'VacantRole':'S9671 and S9673 without passive end key',
 'EndRole':'S9671 and S9673 at keyed end',
 'Disengaged':'S9402 and S9403 with battery plug detached',
 'Power':'Populated Power board',
 'Control':'Populated Control board',
 'InletGuard':'Station inlet blind',
 'Plug':'JBAT1 and J110 battery plug',
 'LeadGuard':'Battery plug blind',
 'stationlock':'Interstation bridge pair',
 'Keylock':'End key bridge pair',
 'Cap':'S03 passive end key and two cams',
 'Aguard':'First station A-face guard',
 'Aguardlock':'A-face front bridge',
 'Aguardrear':'A-face rear bridge',
 'LoadAdapter':'Inverter dock, interlocks and carrier support',
 'Inverter':'Populated Inverter board',
 'LoadOEM':'NTS-450-148GFCI, bed, ground bond and guards',
 'LoadStored':'Two DC and two RC wires and rocker guard',
 'LoadParking':'Stowage bracket for inverter guard',
 'INV':'Inverter mating carrier',
 'INVguard':'Inverter transport guard',
 'INVlock':'Inverter front bridge',
 'INVrear':'Inverter rear bridge'}
ARTICLES={
 'BU-111-2':('Cable','Red spring clip','Mueller',6),
 'BU-111-0':('Cable','Black spring clip','Mueller',6),
 '01500603Z':('Cable','150603 covered inline holder and 14 AWG factory loop','Littelfuse',10),
 '0314020.MXP':('Cable','F101 ceramic 3AB 20 A','Littelfuse',3),
 '19164-0077':('Cable','Sealed step-down splice 12–10 to 16–14 AWG','Molex',3),
 'NTCLE100E3103JB0':('Cable','RT101 and RT102 non-insulated thermistors. Fit CK-NTC dielectric beds.','Vishay',1),
 'PTF564K9900BYEK':('Cable','Sensor lead series resistor 4.99 kΩ','Vishay',1)}
WIRE={'6719','6712','C3-K10','C3-FLEX-24'}
NOTES={
 'CK-HubFoot':'Overmould on jaw keeper. Secondary slots by instance per SeatJobs.csv.',
 'CK-Fence':'Secondary relief differs on P and N. See SeatJobs.csv.',
 'CK-Keeper-bed':'Groove 2.00 wide by 3.65 deep. Locate by instance per SeatJobs.csv.',
 'CK-Guard':'Ø5.50 / 3.80 trial. 22.064 long per positive.',
 'CK-Dress':'8 wide by 0.35 installed. Fit to barrel bypass, removable.',
 'CK-Lap':'3.00 long by Ø2.20 / 1.64 installed. Fit and dielectric check.',
 'CK-Joint':'3 mm soldered laps. Process consumption, no additional crimp.',
 'CK-NTC':'One external cast dielectric bed, 31.5 × 6.9 × 4.65 exclusion.',
 'CK-Bond':'0.10 after consolidation. Trial assembly.',
 'CK-Locator-1.45':'Four resilient locators, one round and slot pair per lower group.'}
COLOURS={'W101_F':'red','W102_F':'black','W101_A':'blue P high','W101_B':'orange P low',
         'W102_A':'blue N high','W102_B':'orange N low'}


def data(file):
    with file.open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))


def row(group,ref,item,n,part,stock,process,evidence,note='',unit='each',price=''):
    assert n>0
    return [group,ref,item,n,unit,part,stock,process,price,evidence,note,'HOLD']


def bill(root):
    ex=root/'Exchange'
    station_tools={r['Part']:int(r['Tools']) for r in data(HERE.parent/'Station'/'BOM.csv')
                   if int(r['Tools'])}
    refs=defaultdict(list)
    layers={}
    for r in data(ex/'Poses.csv'):
        if r['Posture']=='Packed':
            k=r['Component']
            refs[k].append(r['Instance'])
            layers[k]=r['Layer']
    assert sum(map(len,refs.values()))==83
    for s in data(ex/'Sources.csv'):
        key=s['Component']
        if key not in refs:
            continue
        assert key!='Tools'
        instances=refs.pop(key)
        qty=len(instances)
        path='../'+s['Path_from_physical']
        yield row('Owner exchange',' '.join(instances),IMPORTED[key],qty,key,path.split('/')[1],
                  'installed reference',path,'Included once under its source bill. Packed '+layers[key]+'.','assembly')
    assert layers.keys()-refs.keys()==IMPORTED.keys()
    grouped=defaultdict(list)
    for p in data(ex/'CaseParts.csv'):
        k=p['Assembly']
        if k not in refs:
            continue
        part=p['Part']
        if part.startswith('Included with ') or part in WIRE:
            continue
        grouped[part].append((p,len(refs[k])))
    assert set(refs)=={p['Assembly'] for p in data(ex/'CaseParts.csv') if p['Assembly'] in refs}
    priced={r['Item']:r for r in data(HERE/'LeadQuotes.csv')}
    profiles={r['Part']:r for r in data(HERE/'Flats.csv')}
    counts={}
    for k,items in sorted(grouped.items()):
        first=items[0][0]
        m=sorted(set(r['Assembly'] for r,n in items))
        qty=sum(n for r,n in items)
        if k in ARTICLES:
            category,item,stock,splits=ARTICLES[k]
            assert qty%splits==0
            qty//=splits
            quote=priced[k]
            assert int(quote['Qty'])==qty
            yield row(category,quote['Use'],item,qty,k,stock,'supplier','LeadQuotes.csv',
                      'Qualification open. See Clamps.md.',price=quote['ExtUSD'])
        elif k.startswith('CK-Sleeve-'):
            assert qty==9
            qty//=3
            length='288.2' if k.endswith('P') else '469.2'
            yield row('Cable',k,'Ø6.8 / 5.4 jacket',qty,k,'braided silicone','sleeve',
                      'Clamps.md','Start at '+length+' ±1.5 mm including two end portions.')
        else:
            assert all((r['Process'],r['Material'])==(first['Process'],first['Material']) for r,n in items),k
            tool=k.startswith('ST-') or (k.startswith('CK-Wrench-') and '-clip-' not in k)
            group='Tool' if tool else ' + '.join(m)
            evidence='Exchange/CaseParts.csv'
            title=first['Description']
            process=first['Process']
            if k in profiles:
                evidence=profiles[k]['Path']
                assert qty==int(profiles[k]['Qty'])
            note=NOTES.get(k,'')
            if k.startswith('CK-Cushion'):
                note='Installed size. Fit each free build to BearingFit.csv.'
            if k.startswith('ST-'):
                assert station_tools.pop(k)==qty==1
                process='installed reference'
                evidence='../Station/Purchase.csv'
                note='Counted in Station. '+('Shared release wedge.' if k=='ST-Release' else 'Component of one two-ended shared driver.')
            if k=='CK-Locator-1.45':
                title='Dock and appliance locator'
            if k.startswith('CK-Mark'):
                title='Flush coloured marking'
                note='Return locations in Parking.csv.'
            if k.startswith('CK-Stop-') and k!='CK-Stop-dowel':
                title='End reaction strip'
            if k.startswith('CK-Web-'):
                title='Insulated lift textile'
            if k.startswith('CK-Cushion-'):
                title='Bearing cushion'
            if k.startswith('CK-Seat-'):
                title='Keyhole seat '+k.split('-')[-1]
            if k in ('CK-Lap','CK-Joint'):
                title='Covered lap' if k=='CK-Lap' else 'Solder allowance'
            if k=='CK-NTC':
                title='Exterior NTC bed'
            yield row(group,' '.join(m),title,qty,k,first['Material'],process,evidence,note,
                      'locations' if k in ('CK-Joint','CK-NTC') else 'each')
        counts[k]=qty
    assert not station_tools,station_tools
    assert set(profiles)<=counts.keys()
    assert set(priced)==ARTICLES.keys()
    # The additional RT1401 ambient NTC is already in the station equipment.
    c3=Counter()
    for r in data(HERE.parents[1]/'electronics'/'Interconnect'/'BOM.csv'):
        if r['Scope']=='Station' and r['Reference']!='RT1401' and r['Item'] in (*ARTICLES,'C3-CLIP-SLEEVE'):
            assert r['State']=='HOLD' and r['Unit']=='ea'
            c3[r['Item']]+=int(r['Kit'])
    assert all(counts[k]==c3[k] for k in ARTICLES)
    assert counts['CK-Sleeve-P']+counts['CK-Sleeve-N']==c3['C3-CLIP-SLEEVE']==counts['CK-NTC']==6
    assert counts['CK-Guard']==counts['CK-Dress']==3
    for r in data(HERE/'Cuts.csv'):
        if r['State']=='Packed':
            yield row('Cable',r['Piece'],COLOURS[r['Piece']]+' • '+r['AWG']+' AWG',int(r['Sets']),
                      r['Candidate'],r['Allocation'],'cut and terminate','Cuts.csv',
                      'Rough '+r['Rough']+' ±'+r['RoughPlusMinus']+' mm. Nominal fitted '+r['Fitted']+' mm.','cuts')
    for ref,title,why in (
        ('Assembly','Metal joining and finishing','Weld consumables, pretreatment, isolating finish, anti-gall system and lock witness marks.'),
        ('Assembly','Secondary bonds','Insulating pads, liners, retainers, textile laps, captive washer seats and keys.'),
        ('Cable','Termination consumables','Solder, flux removal, seal and label materials. Joints and sensor beds counted by location.')):
        yield row('Process',ref,title,1,'Process allowance','qualified system TBD','apply','Travel.md',why,'lot')


def publish(root,target):
    entries=list(bill(root))
    price=round(sum(float(a[8] or 0.) for a in entries),2)
    assert price==154.89
    with (target/'BOM.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(COLUMNS)
        w.writerows(entries)
    print(len(entries),'bill lines • priced subset USD',price)


if __name__=='__main__':
    root=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else HERE
    if '--write' in sys.argv:
        publish(root,HERE)
    else:
        with TemporaryDirectory() as d:
            publish(root,Path(d))
            assert (Path(d)/'BOM.csv').read_bytes()==(HERE/'BOM.csv').read_bytes()
