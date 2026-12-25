#!/usr/bin/python3
"""Verify the delivered native artifacts independently of their generator."""
from pathlib import Path
import csv, itertools, json, os, re, subprocess, tempfile
import xml.etree.ElementTree as ET
from collections import Counter
import pcbnew as k

here=Path(__file__).resolve().parent
os.chdir(here)
src=here.parent.parent/'l32/electrical'

def readcsv(path):
    with path.open() as f:return list(csv.DictReader(f))

def writecsv(path,head,rows):
    with Path(path).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(head.split())
        w.writerows(rows)

def native(project):
    with tempfile.TemporaryDirectory() as temp:
        erc,drc,xml=(Path(temp)/f for f in ['erc.json','drc.json','net.xml'])
        for cmd in [
            ['sch','erc','--format','json','--exit-code-violations','-o',erc,project+'.kicad_sch'],
            ['pcb','drc','--all-track-errors','--schematic-parity','--format','json','--exit-code-violations','-o',drc,project+'.kicad_pcb'],
            ['sch','export','netlist','--format','kicadxml','-o',xml,project+'.kicad_sch'],
        ]:subprocess.run(['kicad-cli',*cmd],check=True)
        e=json.loads(erc.read_text())
        d=json.loads(drc.read_text())
        assert sum(len(p['violations']) for p in e['sheets'])==0
        assert len(d['unconnected_items'])==len(d['violations'])==len(d['schematic_parity'])==0
        return ET.parse(xml)

def compare(doc,board,guard):
    page='M12' if guard else 'M13'
    def keep(row):
        return row['Sheet']==page and row['Ref'] not in ['U630','U635','U636','TP630']
    srcpins={(r['Ref'],r['Pin']):(r['Function'],r['Net']) for r in readcsv(src/'intended_nets.csv') if keep(r)}
    srcparts={r['Ref']:r['Value'] for r in readcsv(src/'population.csv') if keep(r)}
    path='placement.csv' if guard else 'Interlock_placement.csv'
    placed={r['Ref']:r for r in readcsv(here/path)}
    sch={(n.get('ref'),n.get('pin')):(n.get('pinfunction'),net.get('name')) for net in doc.findall('./nets/net') for n in net.findall('node')}
    comps={item.get('ref'):item.findtext('value') for item in doc.findall('./components/comp')}
    pcb={(f.GetReference(),p.GetNumber()):(p.GetPinFunction(),p.GetNetname()) for f in board.GetFootprints() for p in f.Pads()}
    assert sch==pcb and len(sch)==(186 if guard else 78)
    assert len(srcparts)==(47 if guard else 11) and len(srcpins)==(163 if guard else 61)
    ids=range(1201,1224) if guard else range(1301,1318)
    assert {part for part,pin in sch if part not in srcparts}=={'TP'+str(n) for n in ids}
    assert {ref:comps[ref] for ref in srcparts}==srcparts
    for (ref,pin),(fn,net) in srcpins.items():
        expected=net if net!='NC' else f'unconnected-({ref}-{fn}-Pad{pin})'
        assert sch[ref,pin]==(fn,expected),(ref,pin,fn,net)
    for f in board.GetFootprints():
        row=placed[f.GetReference()]
        assert f.GetFPIDAsString()==row['Footprint'] and f.GetValue()==row['Value']
        assert abs(f.GetPosition().x/1e6-100-float(row['u_mm']))<1e-5
        assert abs(f.GetPosition().y/1e6-50-float(row['v_mm']))<1e-5
    assert len(placed)==(70 if guard else 28) and board.GetCopperLayerCount()==4
    assert {z.GetNetname() for z in board.Zones() if z.IsFilled()}==({'PGND','V5','V3V3'} if guard else {'PGND','V3V3'})
    return {(ref,int(pin)):net for (ref,pin),(fn,net) in sch.items()},comps,len(srcpins)

def thresholds(vals):
    def R(n):
        a,b,c=re.fullmatch(r'(\d+)([Rk])(\d*)',vals['R'+str(n)].split()[0]).groups()
        return float(a+'.'+c)*(1000 if b=='k' else 1)
    def C(n):
        a,b,c=re.fullmatch(r'(\d+)([nu])(\d*)',vals['C'+str(n)].split()[0]).groups()
        return float(a+'.'+c)*(1e-9 if b=='n' else 1e-6)
    def tap(top):return R(top+1)/(R(top)+R(top+1))
    ref=2.5
    gain=100*0.002
    bias=ref*tap(533)
    peak=(ref*tap(535)-bias)/gain
    reverse=(ref*tap(537)-bias)/gain
    rms=ref*tap(546)/(gain*tap(544))
    kw=R(541)/(R(539)+R(540))
    power=lambda v:v*(ref*tap(542)*(1+kw)-kw*v-bias)/gain
    assert 7.08<peak<7.09 and -.751<reverse<-.749 and 5.26<rms<5.27
    assert 220<power(47.9)<240
    return {
        'assumed_shunt_ohm':.002,'assumed_gain_V_per_V':100,'assumed_reference_V':ref,
        'bias_V':bias,'peak_A':round(peak,5),'reverse_A':round(reverse,5),'rms_A':round(rms,5),
        'kelvin_RC_us':round((R(530)+R(531))*C(530)*1e6,4),
        'power_RC_ms':round(R(541)*C(537)*1000/(1+kw),5),
        'power_W_by_OUT_K_V':{str(v):round(power(v),4) for v in [46,47.9,48,50.5]}
    }

def guard_logic(pin):
    # Zero propagation delay with valid supplies. Direct OR and preset storage
    # are deliberately checked at separate steps.
    def U(n,i):return pin['U'+str(n),i]
    assert [U(534,i) for i in range(1,6)]==['V3V3','PGND','BR_CLEAR','BR_PRE_N','BR_LATCH']
    rows=[]
    for peak,rev,power,hot,ok,edge,q in itertools.product([0,1],repeat=7):
        s=dict(BR_PEAK=peak,BR_REVERSE=rev,BR_POWER=power,BR_HOT=hot,POWER_OK=ok,
               BR_LATCH=q,BR_CLEAR=edge,V3V3=1,PGND=0)
        def gate(no,a,b,out,inv=False):
            v=s[U(no,a)] or s[U(no,b)]
            s[U(no,out)]=1-v if inv else v
        gate(537,1,2,3)
        gate(537,4,5,6)
        gate(537,9,10,8)
        gate(537,12,13,11)
        direct=s['BRANCH_TRIP']
        gate(538,2,3,1,True)
        gate(538,5,6,4,True)
        fault=peak or rev or power or hot
        assert direct==(fault or q) and s['BR_PRE_N']==(ok and not fault)
        qnew=1 if not s[U(534,4)] else s[U(534,2)] if edge else q
        s[U(534,5)]=qnew
        gate(537,12,13,11)
        assert s['BRANCH_TRIP']==(fault or not ok or (q and not edge))
        rows.append([peak,rev,power,hot,ok,edge,q,direct,s['BR_PRE_N'],qnew,s['BRANCH_TRIP']])
    writecsv('logic.csv','peak reverse power hot power_ok clear_edge old_q direct_with_old_q pre_n new_q settled_trip',rows)
    return len(rows)

def interlock_logic(pin):
    def U(n,i):return pin['U'+str(n),i]
    assert [U(631,i) for i in range(1,6)]==['HELD_CLR_N','CK_READY','PWM_REQ','V3V3','CLK_HELD']
    rows=[]
    for clear,ok,edge,clk,hard,bad,fast,branch,loss,held in itertools.product([0,1],repeat=10):
        s=dict(BR_CLEAR=clear,POWER_OK=ok,PWM_REQ=edge,CLK_OK=clk,HARD_OK=hard,
               CLK_BAD=bad,FAST_TRIP=fast,BRANCH_TRIP=branch,INPUT_LOSS=loss,
               CLK_HELD=held,V3V3=1,PGND=0)
        def gate(n,a,b,y):
            left=s[U(n,a)];right=s[U(n,b)]
            s[U(n,y)]=(left and right) if n==632 else (left or right)
        s[U(633,4)]=1-s[U(633,2)]
        gate(632,1,2,3)
        gate(632,4,5,6)
        def merge():
            gate(632,9,10,8)
            gate(634,1,2,3)
            gate(634,4,5,6)
            gate(634,9,10,8)
            return s['FAST_PLUS']
        prior=merge()
        new=0 if not s[U(631,1)] else s[U(631,2)] if edge else held
        s[U(631,5)]=new
        trip=merge()
        independent=fast or branch or loss
        assert prior==(independent or (held and bad))
        assert new==(0 if clear or not ok else (clk and hard) if edge else held)
        assert trip==(independent or (new and bad))
        rows.append([clear,ok,edge,clk,hard,bad,fast,branch,loss,held,prior,new,s['CK_LOST'],trip])
    writecsv('Interlock_logic.csv','BR_CLEAR POWER_OK PWM_REQ_rise CLK_OK HARD_OK CLK_BAD FAST_TRIP BRANCH_TRIP INPUT_LOSS old_Q trip_with_old_Q new_Q CK_LOST FAST_PLUS',rows)
    return len(rows)

def copper(board,guard):
    runs=Counter()
    vias=Counter()
    segments=Counter()
    for item in board.GetTracks():
        n=item.GetNetname()
        if item.Type()==k.PCB_VIA_T:vias[n]+=1
        else:
            segments[n]+=1
            runs[n,item.GetLayer()]+=item.GetLength()/1e6
    nets=sorted(segments)
    result={'segments':sum(segments.values()),'vias':sum(vias.values()),'routed_nets':len(nets)}
    if guard:
        for n in ['OUT_KP','OUT_KN','BR_IN_P','BR_IN_N','BR_I','BR_FAST_IN']:
            assert vias[n]==0 and runs[n,k.B_Cu]==0
        def leg(sign):
            return runs['OUT_K'+sign,k.F_Cu]+runs['BR_IN_'+sign,k.F_Cu]
        assert abs(leg('P')-leg('N'))<.15
        result.update(kelvin_positive_segments_mm=round(leg('P'),4),kelvin_negative_segments_mm=round(leg('N'),4))
    writecsv('copper.csv' if guard else 'Interlock_copper.csv','Net Segments Front_mm Back_mm Through_vias',
             [[n,segments[n],round(runs[n,k.F_Cu],4),round(runs[n,k.B_Cu],4),vias[n]] for n in nets])
    return result


def sequences():
    """Link truth tables at the fixture boundary. Model edges, never delays."""
    guard={}
    for row in readcsv(here/'logic.csv'):
        a=list(map(int,row.values()))
        guard[tuple(a[:7])]=a[-2:]
    history={}
    for row in readcsv(here/'Interlock_logic.csv'):
        a=list(map(int,row.values()))
        history[tuple(a[:10])]=a[-3:]
    # The tests intentionally allow missing upstream safeguards. A lost trip
    # shows where a separate history latch or independent block is required.
    observations=[]
    def run(name,steps):
        q=held=last_clear=last_req=0
        for i,(clear,ok,req,clk,bad,hot,loss,expected) in enumerate(steps):
            edge=int(clear>last_clear)
            rise=int(req>last_req)
            q,trip=guard[0,0,0,hot,ok,edge,q]
            held,lost,plus=history[clear,ok,rise,clk,1,bad,0,trip,loss,held]
            last_clear,last_req=clear,req
            assert (trip,held,plus)==expected,(name,i,trip,held,plus)
            observations.append([name,i,clear,ok,req,clk,bad,hot,loss,trip,held,lost,plus])
    # POWER_OK=0 here represents a supervisor output with logic supply intact.
    arm=[
        (0,0,0,0,1,0,0,(1,0,1)),
        (0,1,0,1,0,0,0,(1,0,1)),
        (1,1,0,1,0,0,0,(0,0,0)),
        (0,1,0,1,0,0,0,(0,0,0)),
        (0,1,1,1,0,0,0,(0,1,0)),
    ]
    run('rms_fault_sticks',arm+[
        (0,1,1,1,0,1,0,(1,1,1)),
        (0,1,0,1,0,0,0,(1,1,1)),
    ])
    run('clock_loss_then_relock',arm+[
        (0,1,1,0,1,0,0,(0,1,1)),
        (0,1,0,0,1,0,0,(0,1,1)),
        (0,1,0,1,0,0,0,(0,1,0)),
    ])
    run('repeated_request_erases_clock_loss',arm+[
        (0,1,0,0,1,0,0,(0,1,1)),
        (0,1,1,0,1,0,0,(0,0,0)),
    ])
    run('source_loss_pulse',arm+[
        (0,1,1,1,0,0,1,(0,1,1)),
        (0,1,0,1,0,0,0,(0,1,0)),
    ])
    run('supervisor_low',arm+[
        (0,0,1,1,0,0,0,(1,0,1)),
        (0,1,0,1,0,0,0,(1,0,1)),
    ])
    run('stuck_clear_fault_dominates',arm[:2]+[
        (1,1,0,1,0,1,0,(1,0,1)),
        (1,1,0,1,0,0,0,(1,0,1)),
    ])
    writecsv('sequences.csv','case step BR_CLEAR POWER_OK PWM_REQ CLK_OK CLK_BAD BR_HOT INPUT_LOSS BRANCH_TRIP CLK_HELD CK_LOST FAST_PLUS',observations)
    return len(observations)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Verification requires assertions')
    results={}
    for project in ['guard','Interlock']:
        guard=project=='guard'
        doc=native(project)
        board=k.LoadBoard(str(here/(project+'.kicad_pcb')))
        pin,vals,src_count=compare(doc,board,guard)
        result={'KiCad':k.GetBuildVersion(),'ERC':0,'DRC':0,'unconnected':0,'schematic_parity':0,
                'source_pins':src_count,'total_native_pins':len(pin),'logic_cases':(guard_logic if guard else interlock_logic)(pin),
                'layout':copper(board,guard)}
        if guard:result['ideal_nominal']=thresholds(vals)
        results[project]=result
    results['paired_logic_steps']=sequences()
    Path('checks.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results,indent=2))
