"""Collect reviewer reports without overriding votes. Run from tdr."""
from pathlib import Path
import csv,json,re,sys
from collections import Counter
def rows(name):
    with open(name) as f:return list(csv.DictReader(f))
def save(name,h,rs):
    with open('decisions/'+name+'.csv','w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(h.split('|'));w.writerows(rs)
def get():
    panel=rows('brief/Panel.csv')
    findings=[];results=[]
    refs=[r['ID'] for x in ('Requirements','Verification','FMEA','Changes','Risks','BOM') for r in rows('brief/'+x+'.csv')]
    for p in panel:
        uid=p['ID']
        path=Path('reviews')/(uid+'.json')
        if not path.exists():continue
        r=json.loads(path.read_text())
        assert uid==r['id'] and r['decision'] in ['PROCEED','CONDITIONAL','HOLD'],r
        assert len(r['findings'])==2 and r['reason'] and r['counterargument']
        results.append([uid,p['Discipline'],p['Review style'],r['decision'],r['reason'],r['counterargument']])
        for j,f in enumerate(r['findings'],1):
            assert f['priority'] in ('P0','P1','P2')
            ids=re.findall(r'\b[RVLFDBK]\d\d\b',f['trace'])
            assert all(i in refs for i in ids) and any(i.startswith('R') for i in ids) and any(i.startswith(('V','L')) for i in ids),f
            findings.append([uid+'.'+str(j),p['Discipline'],f['priority'],f['title'],f['claim'],f['evidence'],f['recommendation'],f['trace']])
    return panel,results,findings
if __name__=='__main__':
    p,r,f=get()
    print(len(r),Counter(a[3] for a in r),Counter(a[2] for a in f))
    for v in r:print(v[0],v[3],*[a[0]+' '+a[2]+' '+a[3] for a in f if a[0].split('.')[0]==v[0]])
    if '--partial' not in sys.argv:
        assert len(r)==len(p)==18 and len(f)==36
        save('Votes','Reviewer|Discipline|Lens|Decision|Reason|Counterargument',r)
        save('Findings','Finding|Discipline|Priority|Issue|Consequence|Evidence|Recommendation and closure|Trace',f)
