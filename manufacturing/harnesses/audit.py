"""Check both ends, grouped interfaces, envelopes and displayed span IDs without CAD imports."""
from stock import *
from collections import defaultdict, Counter
from subprocess import check_output
import re, hashlib
def ends():
    pins={r['Ref']+'.'+r['Pin']:r['Net'] for r in rows(I/'Pins.csv')}
    pads={r['PCB']+'.'+r['End']:r for r in rows(D/'Copper.csv')}
    dm={p['alias']:p['function'].replace('+','_P').replace('-','_N') for p in rows(R/'studies/dock-interface/Continuity.csv')}
    ac={p['Ref']+'.'+p['Pin']:p['Net'] for p in rows(R/'studies/inverter-interface/Common.csv')}
    for e,net in ac.items():
        if e.startswith(('J401.','J402.','J404.','J405.')):assert pins[e]==net.removeprefix('NTS_'),(e,net)
    detail=[];by_location=defaultdict(set)
    used=rows(D/'Ends.csv')
    assert len({p['Label'] for p in used})==len(used)
    for p in used:
        e=p['Location'];s=e.split('.');k='.'.join(s[-2:]);q='.'.join(s[-3:])
        net=p['Circuit'];basis=[];actual=''
        by_location[e].add(net)
        if k in pins:
            assert pins[k]==net
            basis.append('I1.Pins')
        if q in pads:
            pad=pads[q];actual=pad['Physical_net']
            if pad['PCB']=='Tail':assert actual==net
            else:assert pad['Interface_net']==net
            basis.append(pad['PCB']+'.kicad_pcb')
        if s[-2] in ('J105A','J105B','J106','J107'):
            alias=s[-1];nom=dm[alias]
            basis.append('DM-02')
            if alias in ['S7','S9']:
                family=nom.split('_')[0]
                allowed=[family+'_'+n for n in ['F_A','F_B','after_S01','after_S02','IN','OUT']]
                assert net in allowed,(e,net)
            elif net in ['TEE_P','TEE_N']:assert alias==('P1' if net=='TEE_P' else 'P2')
            else:assert nom==net
        if s[-2] in ('J1801','J1802','J3801'):
            assert dm['CLK.'+s[-1]]==net
            basis.append('DM-02')
        if k in ac:
            basis.append('Inverter.Common')
        if s[-2]=='L501':
            assert net=={'SW':'SW1','IN':'L_IN'}[s[-1]]
            basis.append('W01.L501 RFQ')
        if '.H01.' in e:
            if s[-1] in ('FUSE_OUT','FORCE'):
                assert k in ('P.FUSE_OUT','N.FORCE') and net=='PORT_'+s[-2]
            else:
                assert s[-1] in ['K','J','V','TH','TL'] and net=='SEN_'+s[-1]+'_'+s[-2]
            basis.append('Rev D 04-07')
        assert basis,(k,p)
        detail.append([p['ID'],e,net,actual,' + '.join(basis)])
    out('Provenance','End Location Circuit Copper Evidence',detail)
    aliases=[]
    for e,nets in by_location.items():
        if len(nets)==1:continue
        st,jack,pin=e.split('.')
        assert jack in ['J105A','J105B']
        idx=int(st[1:])
        if pin in ('P1','P2'):
            assert jack=='J105A' and nets==({'TEE_P','SRC_SUM'} if pin=='P1' else {'TEE_N','BUS_RET'})
            kind='protected trunk tap'
        else:
            assert pin in ('S7','S9')
            fam='HEALTH' if pin=='S7' else 'DOCK'
            pos=idx-(jack=='J105A')
            suffix=['F_A','after_S01','after_S02','F_B'][pos]
            assert nets=={fam+'_'+suffix,fam+('_IN' if jack=='J105A' else '_OUT')}
            kind='series contact boundary'
        aliases.append([e,*sorted(nets),kind])
    assert len(aliases)==18
    out('Aliases','Location Alias1 Alias2 Reason',sorted(aliases))
    conn=rows(D/'Connections.csv')
    seen=set()
    for r in conn:
        edge=tuple(sorted([r['From'],r['To']]))
        assert edge not in seen and edge[0]!=edge[1]
        seen.add(edge)
    # Account for all applicable parent records, including a merged B0022.
    for b in rows(I/'Bindings.csv')+rows(I/'Breakout.csv'):
        if b['Scope'] not in ['station','head','N3']:continue
        key='T19' if b['ID']=='B0022' else b['ID']
        matches=[x for x in conn if x['Span']==key or x['Span'].endswith('-'+key)]
        assert len(matches)==(3 if b['Scope']=='station' else 1),b
    # No complete route through a station's safety contacts may appear on
    # the cut list. Each other trunk conductor must have one direct span.
    for st in ('S01','S02','S03'):
        trunk={r['From'].split('.')[-1] for r in conn if r['Evidence']=='trunk' and r['From'].startswith(st+'.')}
        assert trunk==set('P1 P2 P3 P4 S1 S2 S3 S4 S5 S6 S8 S10'.split())
    assert len(rows(D/'Provenance.csv'))==1354

def can():
    targets=[]
    for pose in ['Packed','Deployed']:
        inventory=rows(K/(pose+'.csv'))
        pads={r['ref']:r for r in rows(K/'Lands.csv') if r['board']=='Control'}
        for i in range(3):
            shift=[86*i,0,0] if pose=='Deployed' else [24+86*i,6,6]
            unit='Source'+str(i+1)
            b=next(p for p in inventory if p['key']=='MECH_Trunk022' and p['unit']==unit)
            for key in ('J7402','J7403'):
                p=pads[key];end='S0'+str(i+1)+'.Control.'+key+'.1'
                edge=next(r for r in rows(D/'Connections.csv') if r['To']==end)
                assert '30 mm target' in edge['Detail'] and p['face']=='F.Cu'
                center=[8+float(p['u']),25+float(p['v']),13.95]
                half=[float(p['width'])/2,float(p['depth'])/2,0]
                gaps=[]
                for n,k in enumerate('xyz'):
                    lo,hi=(float(b[k+m])-shift[n] for m in '01')
                    gaps.append(max(0,center[n]-half[n]-hi,lo-center[n]-half[n]))
                lower=math.hypot(*gaps)
                assert lower>30
                targets.append([pose,edge['Span'],end,b['key'],*[round(x,3) for x in gaps],round(lower,5),round(lower-30,5),'relocate tap or qualify longer branch'])
    out('CAN','Pose Span Pad Bundle GapX_mm GapY_mm GapZ_mm Lower_bound_mm Excess_mm Action',targets)
def printed():
    txt=check_output(['pdftotext','-layout',str(D/'Harness.pdf'),'-'],text=True)
    pages=txt.rstrip('\n\f').split('\f')
    assert len(pages)==34
    ids=[p['Span'] for p in rows(D/'Connections.csv')]
    result=[]
    for i,t in enumerate(pages):
        assert 'HOLD' in t and 'NO POWER' in t
        if i<10 or i==33:continue
        col=[s.split()[0] for s in t.splitlines() if s.split() and s.split()[0] in ids]
        assert col==ids[(i-10)*31:(i-9)*31]
        result.append([i+1,len(col),col[0],col[-1]])
    out('DrawingCheck','Page Rows First Last',result)
if __name__=='__main__':
    ends();can();printed()
    for p in rows(D/'Inputs.csv'):
        assert hashlib.sha256((R/p['Path']).read_bytes()).hexdigest()==p['SHA256'],p['Path']
