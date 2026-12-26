#!/usr/bin/python3
"""Native DRC, ERC, source-to-pad checks and reservoir path evidence."""
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import subprocess
import json
import csv
from feeder import mesh

import pcbnew as pcb

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CARD = HERE / 'Power.kicad_pcb'
REMOVED_LANDS = {'J555','J558','J559','J556','J557'}
OMITTED = REMOVED_LANDS | {'C503'}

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
    assert len(b.GetFootprints())==82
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
        if ref=='C502':
            assert fp.GetLayer()==pcb.B_Cu
        for pad in fp.Pads():
            pin=pad.GetNumber()
            if not pin:continue
            n=pad.GetNetname().lstrip('/')
            pads[ref,pin]=n
            u,v=pcb.ToMM(pad.GetPosition())
            if ref in legs:
                assert abs(u-legs[ref]-2.54*(int(pin)-2))<1e-6 and abs(v-24.35)<1e-6
            if ref=='C502':
                assert u==4 and v==45.5-10*(int(pin)-1)
                assert fp.GetValue()=='APL90A821LH080'
                assert str(fp.GetFPID().GetLibItemName())=='CP_APL90_LH_Formed_P10'
                assert pcb.ToMM(pad.GetSize())==(2.8,2.8)
                assert abs(pcb.ToMM(pad.GetDrillSize().x)-1.4)<1e-6
                assert pad.GetShape()==(pcb.PAD_SHAPE_RECT if pin=='1' else pcb.PAD_SHAPE_CIRCLE)
                assert n==('HV_LOCAL' if pin=='1' else 'PGND')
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
    assert len(models)==63 and len(set(models))==15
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
                prior_numbered_pads=len(before),eliminated_lands=sorted(REMOVED_LANDS),removed_parts=["C503"],via_count=via_ct,
                track_segments=len(tracks)-via_ct,filled_zones=len(zones),layers=b.GetCopperLayerCount(),
                ERC=0,DRC=0,unconnected=0,schematic_parity=0,source_map='PASS',release='HOLD')

if __name__=='__main__':
    data=review()
    finest=mesh()[-1]
    data['C502']=dict(part='APL90A821LH080',uF=820,V=80,feeder_100C_mohm=round(finest['R_mohm'],6),
                      feeder_L_nH_proxy=round(finest['L_nH_proxy'],6),qualified=False)
    (HERE/'checks.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(data,indent=2))
