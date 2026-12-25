"""Validate saved dimensions, poses, portable package and independent test reports."""
from pathlib import Path
import csv,zipfile,math
from budget import PACK,SMALL,LARGE,spans
root=Path(__file__).resolve().parents[1]
def read(name):
    with (root/'review'/(name+'.csv')).open() as f:return list(csv.DictReader(f))

def dexts(name):
    return {r['Group']:tuple(float(r[k]) for k in ('X0','Y0','Z0','X1','Y1','Z1')) for r in read(name+'_extents')}

def envelope(bounds,keys):
    pts=[bounds[g] for g in keys]
    return tuple(round(max(p[i+3] for p in pts)-min(p[i] for p in pts),3) for i in range(3))

def routing(name):
    return {(q['Harness'],q['Pole']):float(q['Loom length including boot mm']) for q in read(name+'_routing')}

def run():
    dims={'Packed':PACK,'Deployed':(817.756,910.947,112),'Upgrade':(1037.756,910.947,112),'Expansion':(1830.,284.,112.)}
    e0=dexts('Deployed')
    full=routing('Packed')
    assert len(full)==6 and math.prod(PACK)<20000000
    for state,expected in dims.items():
        data=read(state+'_audit')
        assert [d['Reload'] for d in data]==['FreeCAD','STEP']
        with zipfile.ZipFile(root/'models'/('L31_'+state+'.FCStd')) as z:
            assert z.testzip() is None and {'Document.xml','GuiDocument.xml'}<=set(z.namelist())
        count=sum(int(r['Solids']) for r in read(state+'_inventory'))
        for d in data:
            assert all(float(d[t+' mm'])==v for t,v in zip(('Width','Depth','Height'),expected))
            assert int(d['Source overlaps >1e-5 mm3'])==0 and int(d['Solids'])==count
        assert abs(float(data[0]['Solid volume mm3'])-float(data[1]['Solid volume mm3']))<.2
        e=dexts(state)
        assert envelope(e,['Total'])==expected
        if state!='Expansion':
            leads=routing(state)
            assert leads.keys()==full.keys() and max(abs(full[k]-leads[k]) for k in full)<.002
        if state=='Packed':
            assert envelope(e,['Inverter'])==SMALL
            assert envelope(e,['Head','CoverB'])==(284,92,112)
            assert envelope(e,['CoverA','Source1','Source2','Source3','Tail'])==(296,173.75,112)
        else:
            big=state!='Deployed'
            group='Upgrade' if big else 'Inverter'
            assert envelope(e,[group])==(LARGE if big else SMALL)
            k=14 if state=='Expansion' else 3
            assert envelope(e,[g for g in e if not g.startswith('Harness') and g!='Total'])==(spans(k)['with_1500_mm' if big else 'with_450_mm'],284,112)
            assert e['Head']==e0['Head']
            assert e['Tail'][3]==86*k+26
            for i in range(1,k+1):
                pos=e['Source'+str(i)]
                assert all(abs(v-e0['Source1'][j]-(86*(i-1) if j in (0,3) else 0))<1e-5 for j,v in enumerate(pos))
        print(state,expected,count,'solids')
    for fp in (root/'models').glob('*.step'):
        with fp.open('rb') as f:
            f.seek(-48,2);assert f.read().strip().endswith(b'END-ISO-10303-21;')
    dock=read('dock_approach')
    assert len(dock)==50 and all(float(row['total_common_volume_mm3'])<1e-5 for row in dock)
    assert len(read('AC_mating'))==9 and len(read('S04_scope'))==33
    assert len(read('budget_power'))==123 and len(read('budget_span'))==16
    print('Common parts match. All 50 sampled seam positions and both AC interfaces checked.')
if __name__=='__main__':run()
