"""Independent native KiCad extraction, net cross-probe, variant and failure tests for R1."""
from common import *
from collections import Counter,defaultdict
import subprocess, tempfile, shutil, xml.etree.ElementTree as ET,math,itertools
import pcbnew as k
hist={(p['board'],p['reference']):p for p in rows(P/'review/Index.csv') if p['board'] in ('Power','Control')}
variant={'JP602','R535','R546','R8405','R8408'}
native=[];points=[];index=[];delta=[];nets=[];mapping={};fitted=set();population=[];paths=[];coords={};librows=[];clearances=[]
l32={p['Ref']:p for p in rows(ROOT/'l32/electrical/population.csv')}
library=ROOT/'studies/board-rules'
def role(board,r):
    if r.startswith('J'):return 'External land / hand operation'
    if r.startswith('TP'):return 'Guarded fixture land'
    return {'R501':'Kelvin shunt / 1 W only','R580':'Reservoir damping / unqualified','U701':'Cold controller','U702':'V5 buck','U703':'V3V3 buck','U704':'V5 window','U714':'V3V3 window','U707':'Isolated CAN FD','U711':'Contact readback','U712':'Veto readback','U611':'Proof gate','U604':'Independent watchdog','U605':'Command expiry','Q7801':'Brake FET','U7821':'Brake gate'}.get(r,'Local guard' if board=='Power' else 'Supervision and conversion')
def process(board,r,value,fp):
    if r in variant:return 'OPEN','omit'
    if r.startswith(('J','H','TP')):return 'LAND','no component'
    if r=='R501':return 'FAIL 2 W','WSK25125L000DEA'
    if r=='C502':return 'fixture control','APL90A821LH080'
    if r.startswith(('U','X','D','Q','FB')) and not any(x in value for x in ['HOLD',' / ','SELECT']):return 'verify package and suffix',value
    if r=='R580':return 'verify pulse and ESL',value
    return 'missing specific order code','-'
def audit(name):
    target=OUT/name
    with tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/name;shutil.copytree(target,src)
        def run(*args):
            return subprocess.run(['kicad-cli',*args],cwd=src,capture_output=True,text=True,check=True)
        sch=name+'.kicad_sch';pcb=name+'.kicad_pcb'
        run('sch','erc','--exit-code-violations','-o','erc',sch)
        run('pcb','drc','--schematic-parity','--exit-code-violations','-o','drc',pcb)
        run('sch','export','netlist','--format','kicadxml','-o','net.xml',sch)
        xml=ET.parse(src/'net.xml')
        pins={(n.get('ref'),n.get('pin')):group.get('name') for group in xml.findall('./nets/net') for n in group.findall('node')}
        assert len(pins)==sum(len(group.findall('node')) for group in xml.findall('./nets/net'))
        types={p.get('ref'):(p.findtext('value'),p.findtext('footprint')) for p in xml.findall('./components/comp')}
        b=k.LoadBoard(str(src/pcb))
        cfg=json.loads((src/(name+'.kicad_pro')).read_text())['board']['design_settings']
        assert not cfg['drc_exclusions']
        fo=sorted(b.GetFootprints(),key=lambda f:f.GetReference())
        assert len(fo)==len(set(f.GetReference() for f in fo))
        oldrefs={r for bd,r in hist if bd==name}
        assert oldrefs<={f.GetReference() for f in fo}
        off=(100,50) if name=='Control' else (0,0)
        def local(v):return [round(a-u,5) for a,u in zip(k.ToMM(v),off)]
        layers=b.GetCopperLayerCount()
        assert layers=={'Power':4,'Control':6}[name]
        pads={};byname=defaultdict(set);num=0
        for f in fo:
            r=f.GetReference();val=f.GetValue();fp=f.GetFPIDAsString();side=f.GetLayerName();x,y=local(f.GetPosition());a=round(f.GetOrientationDegrees(),4)
            old=hist.get((name,r),{})
            if r in types:assert types[r]==(val,fp),(r,types[r],val,fp)
            assert f.IsDNP()==(r in variant),r
            if f.IsDNP():fitted.add(r)
            pr=[];one=[]
            for pad in sorted(f.Pads(),key=lambda p:int(p.GetNumber() or 0)):
                i=pad.GetNumber()
                if not i:continue
                n=pad.GetNetname();num+=1
                u,v=local(pad.GetPosition());bx=pad.GetBoundingBox()
                w,h=[round(d,5) for d in k.ToMM(bx.GetSize())]
                points.append((name,r,i,n.lstrip('/'),pad.GetPinFunction(),pad.GetPinType(),side,u,v,w,h,'HOLD'))
                if (r,i) in pads:assert pads[r,i]==n
                pads[r,i]=n;pr.append(i+'='+n)
                key=r+'.'+i
                mapping[key]=n.lstrip('/');coords[key]=(u,v,w,h)
                byname[n.lstrip('/')].add(key)
                if i=='1':one.append(f'{u}/{v}')
            if old:
                assert (float(old['anchor_x_mm']),float(old['anchor_y_mm']),old['side'])==(x,y,side),(r,x,y,side)
                legacy={a.split('=',1)[0]:a.split('=',1)[1] for a in old['pins'].split()}
                if r=='C502':legacy['1']='/CAP_P'
                assert legacy=={a.split('=',1)[0]:a.split('=',1)[1] for a in pr},(r,legacy,pr)
            parent=old.get('prior_card','R1')
            claim=l32.get(r,{})
            sh=old.get('reference_in_L32',claim.get('Sheet','local'))
            func=old.get('role') if old and r not in ('TP1202','TP1203','R501') else role(name,r)
            index.append((name,r,parent,val,func,fp.split(':')[1],side,x,y,a,sh,old.get('L32_value',claim.get('Value','')),' '.join(pr),int(f.IsDNP()),'HOLD'))
            before=(old.get('value',''),old.get('package',''),old.get('pins',''))
            after=(val,fp.split(':')[1],' '.join(pr))
            if not old or before!=after:
                action='add' if not old else 'change'
                delta.append((name,r,action,*before,*after,'HOLD'))
            stage,mpn=process(name,r,val,fp)
            count=int(stage not in ('LAND','OPEN'))
            population.append((name,r,val,fp,mpn,stage,0,count,3*count,0,'HOLD'))
            librows.append((name,r,side,a,fp,' '.join(one) or '-',mpn,stage,'PENDING','HOLD'))
            if count:
                assert len(f.Models())==1,(r,len(f.Models()))
                assert (src/f.Models()[0].m_Filename.removeprefix('${KIPRJMOD}/')).is_file(),r
            if r=='U501':assert (x,y,side)==(43,12,'B.Cu')
        assert pads==pins,(set(pads.items())^set(pins.items()))
        vias=Counter();segs=Counter();length=defaultdict(float);minw=defaultdict(list)
        for t in b.GetTracks():
            net=t.GetNetname().lstrip('/')
            if t.GetClass()=='PCB_VIA':
                span=b.GetLayerName(t.TopLayer())+'-'+b.GetLayerName(t.BottomLayer())
                vias[span]+=1
                clearances.append((name,net,span,*local(t.GetPosition()),k.ToMM(t.GetWidth(k.F_Cu)),k.ToMM(t.GetDrill()),'HOLD'))
            else:
                key=(net,b.GetLayerName(t.GetLayer()))
                segs[key]+=1;length[key]+=k.ToMM(t.GetLength());minw[key].append(k.ToMM(t.GetWidth()))
        for (n,l),ct in sorted(segs.items()):
            paths.append((name,n,l,ct,round(length[n,l],4),min(minw[n,l]),'HOLD'))
        for n,ps in sorted(byname.items()):nets.append((name,n,len(ps),' '.join(sorted(ps))))
        native.append([name,k.GetBuildVersion().split()[0],layers,len(fo),len(pads),num,sum(segs.values()),sum(vias.values()),vias['F.Cu-In2.Cu'],vias['In3.Cu-B.Cu'],0,0,0,0,'HOLD'])
        assert len(fo)>len(oldrefs)
        assert not set(r for r,i in pads)&{'R8400','R502','C503'}
def validate(m):
    def expect(r,*expected):
        assert [m[r+'.'+str(i)] for i in range(1,len(expected)+1)]==list(expected),r
    assert fitted==variant
    expect('U8103','AUX_SW','PGND','AUX_FB','AUX_RUN','V5')
    expect('R501','LV_FAST','CSB1','CSA1','L_IN')
    expect('R529','AGND','PGND')
    assert [r for r in m if m[r]=='PWM_DRV' and r!='U617.8']==['JP602.1']
    expect('JP602','PWM_DRV','EN_PWM');expect('R8309','EN_PWM','PGND');expect('R607','EN_PWM','PGND')
    assert m['C502.1']=='CAP_P' and m['C502.2']=='PGND'
    assert {r for r,v in m.items() if v=='CAP_P'}=={'C502.1','R580.4','J7825.1','J7827.1'} and m['R580.1']=='HV_LOCAL'
    for i in [2,3]:assert m['R580.'+str(i)].startswith('unconnected-')
    assert m['U501.6']=='HV_LOCAL' and m['D503.2']=='HV_LOCAL'
    for r in [*range(504,510),524]:expect('C'+str(r),'HV_LOCAL','PGND')
    for i in rows(P/'review/Harness.csv'):assert m[i['Control']+'.1']==m[i['Power']+'.1']==i['Signal']
    for i in rows(OUT/'U701.csv'):
        n=m['U701.'+i['Pin']]
        assert i['Net']==('NC' if n.startswith('unconnected-') else n)
    for i in rows(P/'limits/Wiring/Endpoints.csv'):
        if i['Endpoint'].startswith('Control '):expect(i['Endpoint'].split()[1],i['Net'])
    expect('U707','V3V3','FDCAN_TX','FDCAN_RX','PGND','AUX_R','CANL','CANH','CAN_5V')
    for rail,r in [('V5','U702'),('V3V3','U703')]:
        expect(r,'FB_'+rail,'RET10','RET10','PGND','SW_'+rail,'BST_'+rail)
    for i,g in [(7800,'A'),(7810,'B')]:
        expect('U'+str(i+1),'FAST_'+g,'PGND','TAP_'+g,'REF_'+g,'OVP5_'+g)
        expect('U'+str(i+3),'FAST_'+g,'HOLD_'+g,'PGND','OVP_'+g,'OVP5_'+g)
        expect('U'+str(i+4),'CLR_'+g+'_N','OVP_'+g,'PGND','HOLD_'+g,'OVP5_'+g)
    expect('Q7801','PGND','PGND','PGND','DUMP_G','DUMP_D')
    expect('R7824','OVP_B','PGND')
    expect('J7826','PGND');expect('J7828','PGND')
    expect('U7821','RET10','G_H','G_L','PGND','PGND','OVP_B')
    for k,n in [('U611.1','EXT_OK'),('U611.2','WD_ALIVE'),('U611.4','CMD_ALIVE'),('U611.5','POWER_OK'),('U611.6','HARD_OK'),('U611.8','POWER_OK'),('U611.9','RAILS_OK'),('U611.10','CLK_RST_N'),('U611.12','RET_OK'),('U611.13','RAILS_OK')]:assert m[k]==n
    for n in ('R501.2','R501.3','R580.2','R580.3'):
        assert all(abs(a-b)<.00001 for a,b in zip(sorted(coords[n][-2:]),[.76,1.7]))
    # No additional two-terminal bond between the analog and power domains.
    assert [k[:-2] for k,v in m.items() if k.endswith('.1') and {v,m.get(k[:-1]+'2')}=={'AGND','PGND'}]==['R529']
def main():
    for name in ['Power','Control']:audit(name)
    assert len(index)==len(set(x[1] for x in index))
    validate(mapping)
    faults=[]
    for pin,bad in [('R501.2','LV_FAST'),('R580.4','HV_LOCAL'),('C502.1','PGND'),('U707.5','PGND'),('U701.42','PACK_PWM'),('U8103.1','BAT_RAW'),('U611.9','V3V3'),('JP602.2','PWM_DRV'),('J579.1','CSB1'),('U7813.1','PGND'),('U7821.6','PGND')]:
        try:validate(dict(mapping,**{pin:bad}))
        except AssertionError:faults.append([pin,bad,'REJECT','HOLD'])
        else:raise AssertionError(pin)
    write(OUT/'Negative.csv','pin mutation result release',faults)
    write(OUT/'Native.csv','PCB KiCad Layers Footprints NumberedPins PhysicalPads Segments Vias BlindTop BlindBottom ERC DRC Unconnected Parity Release',native)
    write(OUT/'Index.csv',' '.join(next(iter(hist.values()))),index)
    write(OUT/'Pins.csv','board reference pin net role kind face u_mm v_mm dx_mm dy_mm release',points)
    write(OUT/'Delta.csv','board reference action oldValue oldPackage oldPins value package pins release',delta)
    write(OUT/'Population.csv','board reference value footprint candidate action instrument_active single_review compact_review expansion_active release',population)
    write(OUT/'Nets.csv','PCB Signal Count Pins',nets)
    write(OUT/'Routes.csv','board net layer segments sum_mm min_width_mm release',paths)
    write(OUT/'Vias.csv','board net span u_mm v_mm diameter_mm hole_mm release',clearances)
    write(OUT/'Library.csv','board reference face rotation footprint pin1_uv_mm candidate basis independent_signature release',librows)
    # Exercise the existing phase pin contract without touching its published source table.
    d=P/'phase'
    code=replace((d/'verify.py').read_text(),"(D.parent/'review'/'Nets.csv')",f"Path({str(OUT/'Nets.csv')!r})")
    ns={'__file__':str(d/'verify.py'),'__name__':'phase'}
    exec(compile(code,'phase/verify.py','exec'),ns);ns['validate'](True)
    print(native)
if __name__=='__main__':main()
