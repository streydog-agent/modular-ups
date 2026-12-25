#!/usr/bin/python3
"""Native DRC, ERC, source-to-pad checks and passive network sensitivities."""
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import subprocess
import json
import csv
from math import pi, sqrt
from itertools import product

import pcbnew as pcb

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CARD = HERE / 'Power.kicad_pcb'
OMITTED = {'J555','J558','J559','J556','J557'}

from audit_capture import expected
from models import model_name

def run(*args):
    subprocess.run(['kicad-cli',*args],cwd=HERE,check=True,stdout=subprocess.DEVNULL)

def netlist(source,xml):
    run('sch','export','netlist','--format','kicadxml','-o',xml,source)
    result={}
    for net in ET.parse(xml).findall('./nets/net'):
        for node in net.findall('node'):
            key=node.get('ref'),node.get('pin')
            assert key not in result
            result[key]=net.get('name').lstrip('/')
    return result

def review():
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        run('sch','erc','--severity-all','--exit-code-violations','--format','json',
            '-o',d/'e.json',CARD.with_suffix('.kicad_sch'))
        run('pcb','drc','--severity-all','--all-track-errors','--schematic-parity',
            '--exit-code-violations','--format','json','-o',d/'d.json',CARD)
        er=json.loads((d/'e.json').read_text())
        dr=json.loads((d/'d.json').read_text())
        assert all(not sh['violations'] for sh in er['sheets'])
        for k in ('violations','schematic_parity','unconnected_items'):
            assert not dr[k],k
        root=CARD.with_suffix('.kicad_sch')
        now=netlist(root,d/'n.xml')
        before={}
        for old in ['BoostLeg','BulkBank']:
            was=netlist(REPO/'boards/power'/(old+'.kicad_sch'),d/'old.xml')
            assert not was.keys() & before.keys()
            before.update(was)
        assert {r for r,p in before.keys()-now.keys()}==OMITTED
        assert all(now[k]==n for k,n in before.items() if k[0] not in OMITTED)
        assert now==expected()

    config=json.loads(CARD.with_suffix('.kicad_pro').read_text())
    ds=config['board']['design_settings']
    assert not ds['drc_exclusions'] and ds['rules']['min_clearance']==.20
    assert ds['rules']['min_hole_clearance']==.30 and ds['rules']['min_track_width']==.20
    b=pcb.LoadBoard(str(CARD))
    assert b.GetCopperLayerCount()==4
    assert len(b.GetFootprints())==83
    assert abs(pcb.ToMM(b.GetDesignSettings().GetBoardThickness())-1.6)<1e-6
    pads={}
    terminals=[]
    models=[]
    legs={'Q502':59.5,'Q503':43.5,'D503':27.5,'D504':11.5}
    for fp in b.GetFootprints():
        ref=fp.GetReference()
        shape=model_name(ref,str(fp.GetFPID().GetLibItemName()))
        if shape:
            filename=shape+'.step'
            assert [m.m_Filename for m in fp.Models()]==['${KIPRJMOD}/Shapes/'+filename]
            assert (HERE/'Shapes'/filename).is_file()
            models.append(shape)
        else:
            assert not fp.Models()
        if ref in legs:
            assert fp.GetFPID().GetLibItemName()=='TO-220-3_Horizontal_TabUp_D140' and fp.GetLayer()==pcb.F_Cu
        if ref in ('C502','C503'):
            assert fp.GetLayer()==pcb.B_Cu
        for pad in fp.Pads():
            pin=pad.GetNumber()
            if not pin:continue
            n=pad.GetNetname().lstrip('/')
            pads[ref,pin]=n
            u,v=pcb.ToMM(pad.GetPosition())
            if ref in legs:
                assert abs(u-legs[ref]-2.54*(int(pin)-2))<1e-6 and abs(v-24.35)<1e-6
            if ref in ('C502','C503'):
                assert u==19 and v==(30.5 if ref=='C502' else 45.5)+5*(int(pin)-1)
            if ref in legs:
                assert abs(pcb.ToMM(pad.GetDrillSize().x)-1.40)<1e-6
            if ref=='U501':
                assert fp.GetLayer()==pcb.B_Cu and fp.GetFPID().GetLibItemName()=='PHP0048C'
            if ref.startswith('J'):
                front=int(ref[1:])<570
                assert pad.IsOnLayer(pcb.F_Cu if front else pcb.B_Cu)
                assert not pad.IsOnLayer(pcb.F_Paste) and not pad.IsOnLayer(pcb.B_Paste)
                terminals.append([ref,pin,n,u,v,round(77-u,4),round(107+v,4),90.5 if front else 88.9,'HOLD'])
    assert pads==now
    assert len(models)==64 and len(set(models))==15
    tracks=list(b.GetTracks())
    via_ct=sum(t.GetClass()=='PCB_VIA' for t in tracks)
    zones=list(b.Zones())
    assert all(z.GetFilledPolysList(z.GetLayer()).OutlineCount()>0 for z in zones)
    with (HERE/'interfaces.csv').open('w') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow('reference,pin,net,u_mm,v_mm,source_x_mm,source_y_mm,source_z_mm,release'.split(','))
        w.writerows(sorted(terminals))
    return dict(kicad=dr['kicad_version'],footprints=len(b.GetFootprints()),numbered_pads=len(pads),
                models_placed=len(models),model_types=len(set(models)),
                prior_numbered_pads=len(before),eliminated_lands=sorted(OMITTED),via_count=via_ct,
                track_segments=len(tracks)-via_ct,filled_zones=len(zones),layers=b.GetCopperLayerCount(),
                ERC=0,DRC=0,unconnected=0,schematic_parity=0,source_map='PASS',release='HOLD')

def sharing():
    """Series ESR/ESL model. Extra 15 mm of supply and return to the more remote can."""
    rows=[]
    for width,f,esr,skew in product((3.,5.,7.5),(120,90000,100000,1000000),(.02,.033,.095),
                                   ('matched','lower_near','lower_far')):
        m=width*1e-3
        rho=1.724e-8*(1+.00393*80) # 100 °C copper
        r=rho*.030/(70e-6*m)
        inductance=4e-7*pi*.27e-3*.015/m
        j=2j*pi*f
        mismatch={'matched':0,'lower_near':.10,'lower_far':-.10}[skew]
        near=esr*(1-mismatch)+1/(j*470e-6)+j*1e-8
        far=esr*(1+mismatch)+1/(j*470e-6)+j*1e-8+r+j*inductance
        a,b=abs(far/(near+far)),abs(near/(near+far))
        rows.append(dict(width_mm=width,hz=f,can_esr_mohm=round(esr*1000,1),esr_corner=skew,
                         extra_loop_mohm=round(1000*r,6),extra_loop_nH=round(1e9*inductance,6),
                         C502_ratio=round(a,6),C503_ratio=round(b,6),meets_52=max(a,b)<=.52,
                         qualified=False))
    with (HERE/'sharing.csv').open('w') as stream:
        w=csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    return {c:{'max_ratio':max(max(r['C502_ratio'],r['C503_ratio']) for r in rows if r['esr_corner']==c),
               'above_52_percent':sum(not r['meets_52'] for r in rows if r['esr_corner']==c)}
            for c in ['matched','lower_near','lower_far']}

if __name__=='__main__':
    data=review()
    data['sharing_screen']=sharing()
    (HERE/'checks.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(data,indent=2))
