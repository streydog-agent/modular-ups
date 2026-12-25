"""Read-only cross-check of the L3 review. Run with Python 3 from tdr."""
import hashlib,re,sys,zipfile,math
from pathlib import Path
from collections import Counter
import fitz, openpyxl
from collect import rows,get
sys.path[:0]=['../chain/source','../analysis']
import budget,model

for item in Path('brief.sha256').read_text().splitlines():
    expected,path=item.split('  ')
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==expected,path
panel,votes,findings=get()
assert len(panel)==len(votes)==18
assert list(Counter(v[1] for v in votes).values())==[2]*9
assert Counter(v[3] for v in votes)=={'HOLD':15,'CONDITIONAL':3}
for a,b in [(votes,'Votes'),(findings,'Findings')]:
    assert a==[list(x.values()) for x in rows('decisions/'+b+'.csv')]
acts=rows('decisions/Actions.csv')
assert Counter(f[0] for f in findings)==Counter(x for a in acts[:-1] for x in a['Findings'].split())
assert len(acts)==15 and all(a['State']=='OPEN' for a in acts)
vv=rows('brief/Verification.csv')
assert len(vv)==44 and all(t['State']=='OPEN' and t['Requirements'] for t in vv)
for ref,t in zip(rows('../verification/traceability.csv'),vv):
    assert (ref['ID'],ref['Stimulus if separate'],ref['Test and required evidence'])==(t['ID'],t['Method'],t['Acceptance and evidence'])
links=set(r['ID'] for r in vv+rows('brief/Risks.csv'))
assert all(set(re.findall(r'[KLV]\d{2}',a['Risk and tests']))<=links for a in acts)
print('Pre-read, reviewer pairings, votes, individual findings, assignments and verification references match.')
book='L3_register.xlsx'
with zipfile.ZipFile(book) as z: assert z.testzip() is None
w=openpyxl.load_workbook(book,data_only=True)
assert len(w.sheetnames)==23
for s in list(w)[1:]:
    assert s.auto_filter.ref and s.freeze_panes=='B5'
    assert w['Start'].cell(w.sheetnames.index(s.title)+4,2).value==s.max_row-4
    assert not any(c.data_type=='e' for row in s for c in row)
for sheet,data in [('Findings',findings),('Votes',votes),('Actions',[list(x.values()) for x in acts])]:
    assert data==[[x if x is not None else '' for x in rr] for rr in list(w[sheet].values)[4:]]
pdf=fitz.open('L3_TDR.pdf')
assert len(pdf)==len(pdf.get_toc())==18
for p in pdf:
    for x0,y0,x1,y1,*_ in p.get_text('words'):
        assert x0>=0 and x1<=p.rect.width and y0>=0 and y1<=p.rect.height
def compact(t):
    return ''.join(t.split())
for j,f in enumerate(findings):
    p=compact(pdf[6+j//4].get_text())
    assert all(compact(f[k]) in p for k in (0,3,4,5,6,7)),f[0]
for j,a in enumerate(acts):
    p=compact(pdf[15+j//5].get_text())
    assert all(compact(a[k]) in p for k in list(a)[:8]),a['ID']
print('Workbook rows, PDF boundaries, all 36 findings with evidence and all 15 actions verified.')
cases=rows('decisions/Order_check.csv')
assert len({r['Head to tail'] for r in cases})==91
coverage=[]
for r in cases:
    order=r['Head to tail']
    assert Counter(order)=={'H':12,'L':2}
    ref=budget.screen(order,.4)
    other=min(budget.screen(order[:i]+'-'+order[i+1:],.4)['useful_W'] for i in range(14))
    assert abs(ref['useful_W']-float(r['Base W']))<.00051
    assert abs(other-float(r['Worst remaining W']))<.00051
    assert abs(ref['tail_rise_mV']-float(r['Rise mV']))<.0000051
    coverage.append((ref['useful_W']>=1500,other>=1500))
assert Counter(coverage)=={(True,True):20,(True,False):67,(False,False):4}
assert model.proof(0,10e-6/(1/20000+1/2e6),0)
assert math.isclose(model.energy(.18,47.52,46),12.794,abs_tol=.0005)
assert abs(float(rows('decisions/Self_clearance.csv')[0]['Gap mm'])+2.853)<.0001
print('Cross-checked 91 rosters and 1,274 omissions in the original dispatch model. Sense proof, recharge energy and overlap confirmed.')
