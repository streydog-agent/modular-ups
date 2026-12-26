"""Offline payload audit. No CAD, network or hardware access required."""
import csv,hashlib,re,subprocess,zipfile
from collections import Counter
from pathlib import Path
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
def rows(path):
    with path.open(encoding='utf-8') as f:return list(csv.DictReader(f))
def require(ok,detail):
    if not ok:raise ValueError(str(detail))
def extract(path):
    return subprocess.check_output(['pdftotext','-layout',str(path),'-'],text=True)
def run():
    for name in ('source','controller'):
        h=ROOT/'housings'/name
        m=ROOT/'manufacturing'/name
        for r in rows(h/'Inputs.csv'):
            require(hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256'],r['path'])
        parts=rows(h/'Parts.csv')
        qty={r['item']:int(r['qty_per_assembly']) for r in parts}
        require(len(qty)==len(parts),name)
        require(all(r['status']=='HOLD' and r['rev']=='M01' for r in parts),name)
        inv=rows(h/'Inventory.csv')
        occ=Counter(row['label'].split('  /  ')[0] for row in inv if row['label'].split('  /  ')[0] in qty)
        require(occ==qty,(occ,qty))
        require(Counter(r['item'] for r in rows(m/'Instances.csv'))==qty,'occurrences')
        require({r['item']:int(r['per_unit']) for r in rows(m/'Traveler.csv')}==qty,'traveler')
        require({r['item']:int(r['kit_qty']) for r in rows(D.parent/'housing-process'/(name+'.csv'))}=={k:q*(3 if name=='source' else 1) for k,q in qty.items()},'pricing')
        made={r['item'] for r in parts if r['buy_make']=='MAKE'}
        require(made=={r['item'] for r in rows(m/'Features.csv')},'features')
        for folder,ext in [(h/'parts','.FCStd'),(h/'parts','.step'),(m/'drawings','.pdf')]:
            require(made=={p.stem for p in folder.glob('*'+ext)},(folder,ext))
        for path in list((h/'parts').glob('*.FCStd'))+[h/'Assembly.FCStd']:
            with zipfile.ZipFile(path) as archive:require(archive.testzip() is None,path)
        for k in made:
            text=extract(m/'drawings'/(k+'.pdf'))
            require(k in text and 'M01' in text and 'ENGINEERING HOLD' in text,k)
        text=extract(m/'Assembly.pdf')
        for k in qty:
            require(len(re.findall(r'(?<![\w-])'+re.escape(k)+r'(?![\w-])',text))>=2,'missing balloon or table row '+k)
        for r in rows(m/'profiles/Index.csv'):
            path=m/'profiles'/(r['item']+'.dxf')
            require(path.read_text().count('POLYLINE')==int(r['loops']),path)
        for f in ('PartsReopen','AssemblyReopen'):
            report=rows(h/(f+'.csv'))
            require(all(r['check']=='PASS' and r['release']=='HOLD' and r['FCStd_solids']==r['STEP_solids'] for r in report),f)
            if f=='PartsReopen':require(made=={r['item'] for r in report},'reopened components')
            else:require(sum(int(r['solids']) for r in inv)==int(report[0]['FCStd_solids']),'solids')
        report=rows(h/'Audit.csv')[0]
        require(int(report['features'])==len(inv) and int(report['pairs'])==len(inv)*(len(inv)-1)//2 and int(report['hits'])==0,'assembly')
        require(not rows(h/'Interference.csv'),'collision')
        require(all(int(r['hits'])==0 for r in rows(h/'Access.csv')),'tool path')
        service=rows(h/'Service.csv')
        require(len([r for r in service if r['case']=='Cover lift' and not int(r['hits'])])==7,'lift')
        if name=='controller':
            require(len([r for r in service if r['release']=='REJECT' and int(r['hits'])==2])==1,'adverse tool')
            board=rows(ROOT/'consolidation/controller/Parts.csv')
            expected={r['Reference']+' '+r['Value'] for r in board if r['Compact']=='FIT'}
            installed={r['label'] for r in inv if r['group']=='Supervisor'}
            require(expected<=installed,expected-installed)
            require(len(board)==224 and len(expected)==191,'recheck board population')
        else:
            require(sum('C502   /   APL90' in r['label'] for r in inv)==1 and not any('C503' in r['label'] for r in inv),'capacitor count')
        print(name,len(qty),'order rows',sum(qty.values()),'items',len(made),'matched drawing sets',len(inv),'objects')
    require(len(rows(D/'Mates.csv'))==9 and all(r['hits']=='0' for r in rows(D/'Mates.csv')),'mates')
    require(float(rows(D/'Variation.csv')[1]['residual_mm'])<0,'adverse bore')
    require(all(float(r['interference_mm3'])>0 for r in rows(D/'Pilot.csv') if r['case'] in ('upside down','off axis')),'wrong mate')
    require(sum(r['screen'].startswith('eligible') for r in rows(D.parent/'dock-interface/ProofCases.csv'))==1,'proof')
    print('M01 payload reconciliation PASS / all physical actions HOLD')
if __name__=='__main__':run()
