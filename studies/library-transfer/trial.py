"""Independent L01 refill and a local PGND stitch experiment. Scratch only."""
import json
import os
import shutil
import subprocess
import sys
from native import BOARDS, SRC, OUT, cli, k, table, read_gbr, stencil
from cam import read_nc
from physical import FACES, N, pieces, gap, mm

R1 = SRC/'source-integration'
FROM = (5.55,23.05)
TO = (5.85,23.75)
PATH = ((4.85,22.4),(4.85,22.45),(5.85,23.45),TO)


def crosscheck():
    cam = OUT/'Power/cam'
    flashes,_ = read_gbr(cam/'Power-F_Mask.gbr','Soldermask,Top','Power')
    item, = [r for r in flashes if r[0]=='J7822']
    assert stencil(item)==('J7822',4850000,22400000,2000000,1000000)
    assert item[-1].startswith('RoundRect,0.250000X')
    func='Plated,1,4,PTH'
    assert read_nc(cam/'Power-PTH.drl',func).count((func,400,5550,23050))==1


def zones(pcb):
    data={}
    for z in pcb.Zones():
        if z.GetIsRuleArea(): continue
        for layer in pcb.GetEnabledLayers().Seq():
            if not z.IsOnLayer(layer) or not z.HasFilledPolysForLayer(layer): continue
            pl=z.GetFilledPolysList(layer)
            key=(z.m_Uuid.AsString(),pcb.GetLayerName(layer),z.GetNetname())
            data[key]=pl.Area()/N**2
    return data


def refill(out,b,temp):
    path=temp/b/(b+'.kicad_pcb')
    pcb=k.LoadBoard(str(path))
    current=zones(pcb)
    pcb.BuildConnectivity()
    k.ZONE_FILLER(pcb).Fill(pcb.Zones())
    updated=zones(pcb)
    assert current.keys()==updated.keys()
    for key in sorted(current):
        out['Refill'].append([b,*key,round(current[key],5),round(updated[key],5),
                              round(updated[key]-current[key],5),'HOLD'])
    return updated


def geometry(pcb,point,out):
    def vector(pt):
        return k.VECTOR2I(*(round(v*N) for v in pt))
    def selected():
        return [t for t in pcb.GetTracks() if t.GetClass()=='PCB_VIA' and t.GetPosition()==vector(point)]
    via, = selected()
    assert via.GetDrillValue()==400000 and via.GetWidth(k.F_Cu)==800000 and via.GetNetname()=='/PGND'
    center=via.GetPosition()
    for side,cu,mask,paste in FACES:
        clearances=[]
        for f in pcb.GetFootprints():
            for p in f.Pads():
                if p.IsOnLayer(mask):
                    for part in pieces(p,mask):
                        dist=gap((center.x,center.y,400000,400000,200000),part)
                        clearances.append((dist,f.GetReference()+'.'+p.GetNumber()))
        nearest,land=min(clearances)
        if side=='F':
            target=next(v for v,ref in clearances if ref=='J7822.1')
            if point==FROM: assert mm(target)==-.05
            else: assert target>=650000
        if point==TO: assert nearest>125000
        out['Stitch'].append([*point,side,land,mm(nearest),mm(nearest-125000),mm(nearest-325000),
                              mm(target) if side=='F' else '', 'HOLD'])
    return via


def move(temp,out,baseline):
    crosscheck()
    work=temp/'trial'
    dest=work/'Power'
    shutil.copytree(temp/'Power',dest)
    path=dest/'Power.kicad_pcb'
    pcb=k.LoadBoard(str(path))
    via=geometry(pcb,FROM,out)
    via.SetPosition(k.VECTOR2I(5850000,23750000))
    for start,end in zip(PATH,PATH[1:]):
        t=k.PCB_TRACK(pcb)
        t.SetLayer(k.F_Cu)
        t.SetNet(via.GetNet())
        t.SetWidth(450000)
        t.SetStart(k.VECTOR2I(*(round(v*N) for v in start)))
        t.SetEnd(k.VECTOR2I(*(round(v*N) for v in end)))
        pcb.Add(t)
    pcb.BuildConnectivity()
    k.ZONE_FILLER(pcb).Fill(pcb.Zones())
    k.SaveBoard(str(path),pcb)
    shutil.copy(temp/'Power/Power.kicad_pro',dest)
    reread=k.LoadBoard(str(path))
    assert len(reread.GetTracks())==179+791+3
    geometry(reread,TO,out)
    changed=zones(reread)
    assert changed.keys()==baseline.keys()
    for key in sorted(changed):
        out['Plane'].append([*key,round(baseline[key],6),round(changed[key],6),
                             round(changed[key]-baseline[key],6),'HOLD'])
    cli(dest,'pcb','drc','--format','json','--severity-all','--all-track-errors','--schematic-parity',
        '-o','move.json',path.name)
    check=json.loads((dest/'move.json').read_text())
    for section in ('violations','unconnected_items','schematic_parity'):
        assert not check[section],check[section][:2]
    subprocess.run([sys.executable,'-B',R1/'feeder.py'],cwd=work,env=os.environ|{'R1_OUT':str(work)},
                   stdout=subprocess.PIPE,check=True)
    for source,point in [(R1,FROM),(work,TO)]:
        details=table(source/'Sharing.csv')
        for r in table(source/'Feeder.csv'):
            group=[r[k] for k in ('grid_mm','plating_mm','omitted_each_trio')]
            rows=[line for line in details if list(line.values())[:3]==group]
            parts=[]
            for net in ('HV_LOCAL','CAP_P','PGND'):
                value,={s['section_mohm'] for s in rows if s['net']==net}
                parts.append(value)
            stitch,=[s for s in rows if (float(s['u_mm']),float(s['v_mm']))==point]
            out['Compare'].append([*point,*group,*parts,r['copper_mohm'],stitch['at6p024_A'],stitch['at27_A'],
                                   max(float(s['at27_A']) for s in rows),0,0,0,'HOLD'])


HEADERS={
 'Refill':'board zone layer net saved_mm2 refill_mm2 change_mm2 release',
 'Plane':'zone layer net control_mm2 moved_mm2 change_mm2 release',
 'Stitch':'u v face nearest_mask hole_gap trial_hole_gap trial_ring_gap J7822_hole_gap release',
 'Compare':'u v grid_mm wall_mm omitted_each_trio HV_mOhm CAP_mOhm PGND_mOhm total_mOhm via_A_6p024 via_A_27 highest_A_27 DRC parity unconnected release',
}


def supervisor(temp,out):
    """Challenge a plain R0 refill and test a scoped clearance. Never persist any plots."""
    from hashlib import sha256
    from boards import copper
    b='Supervisor'
    original=SRC/'controller'
    archive=OUT/b/'cam'
    path=b+'.kicad_pcb'
    pro=b+'.kicad_pro'
    def plotted(folder):
        def commands(file):
            text='\n'.join(line for line in file.read_text().splitlines()
                           if 'TF.CreationDate,' not in line and not line.startswith('G04 Created by KiCad'))
            return sha256(text.encode()).hexdigest()
        return {layer:commands(folder/(b+'-'+layer.replace('.','_')+'.gbr')) for layer in copper(b)}
    known=plotted(archive)
    for mode in ['saved','plain-refill','L01-refill']:
        folder=temp/('witness-'+mode)
        folder.mkdir()
        for item in [path,pro]:
            shutil.copy(original/item,folder)
        if mode=='L01-refill':
            shutil.copy(temp/b/(b+'.kicad_dru'),folder)
        if mode!='saved':
            pcb=k.LoadBoard(str(folder/path))
            old=zones(pcb)
            pcb.BuildConnectivity()
            k.ZONE_FILLER(pcb).Fill(pcb.Zones())
            new=zones(pcb)
            for key in sorted(new):
                out['Supervisor'].append([mode,*key,round(old[key],5),round(new[key],5),
                                         round(new[key]-old[key],5),'HOLD'])
            k.SaveBoard(str(folder/path),pcb)
            shutil.copy(original/pro,folder)
        cli(folder,'pcb','export','gerbers','--no-protel-ext','--subtract-soldermask','-l',','.join(copper(b)),
            '-o',str(folder)+'/',path)
        actual=plotted(folder)
        for layer in known:
            out['Copper'].append([mode,layer,known[layer],actual[layer],int(known[layer]==actual[layer]),'HOLD'])
        print('R0',mode,'copper changes',[layer for layer in actual if actual[layer]!=known[layer]],flush=True)


HEADERS.update({
 'Supervisor':'mode zone layer net saved_mm2 refill_mm2 change_mm2 release',
 'Copper':'mode layer held_commands_sha256 witness_commands_sha256 match release',
})
