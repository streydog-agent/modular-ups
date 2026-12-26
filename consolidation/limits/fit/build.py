"""Place Control C in the APL90 station and check nominal interference in FreeCAD."""
from pathlib import Path
import os, sys, csv, json, time, subprocess, shutil, hashlib
from collections import Counter
HERE=Path(__file__).resolve().parent
M=HERE.parents[1]/'mechanical'
TMP=Path.cwd()
assert HERE==TMP.parent
sys.path.insert(0,str(M))
# Redirect the mechanical study's table writer before importing the scene.
import screen
screen.D=TMP
import fit
from fit import App,Gui,Part,palette,bb
os.chdir(TMP)
fit.D=TMP

def table(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))

board=json.loads((TMP/'control.json').read_text())
placement={r['Ref']:r for r in table(HERE.parent/'Control/placement.csv')}
old=fit.boards['Control']
assert sorted(board['outline'])==sorted(old['outline'])
parts={p['ref']:p for p in board['parts']}
oldrefs=json.loads((TMP/'baseline.json').read_text())
assert old['pads']==board['pads']
assert {p['ref'] for p in old['parts'] if p['dnp']} == set(board['dnp'])
for p in old['parts']:
    assert all(p[k]==parts[p['ref']][k] for k in ('value','package','origin','angle','face','box')), p['ref']
new=set(parts)-set(oldrefs)
removed=set(oldrefs)-set(parts)
dnps=set(board['dnp'])
# Preserve copper for DNP footprints but omit their bodies and terminals.
board['parts']=[p for ref,p in parts.items() if ref not in dnps]
fit.boards['Control']=board
fit.backface.load=lambda:placement
fit.fixed()
fit.mount()
cards={name:fit.laminate(name) for name in ('Control','Power')}
fit.devices()
fit.links.build(fit.pin,fit.add)
paths=fit.sense.build(fit.boards,fit.pin,fit.add)
trials,hits=fit.collision()
for file in ['Inventory.csv','Interference.csv']:
    shutil.copyfile(TMP/file,HERE/file)
assert not hits,hits
fit.pose_table(cards)
fit.loom.test(paths,fit.pieces,bb)

def unchanged(rows):
    return Counter(tuple(r.items()) for r in rows if r['group']!='Control')
inventory=table(TMP/'Inventory.csv')
baseline=unchanged(table(M/'Inventory.csv'))
assert unchanged(inventory)==baseline,(unchanged(inventory)-baseline,baseline-unchanged(inventory))
assert (TMP/'SignalPaths.csv').read_bytes()==(M/'SignalPaths.csv').read_bytes()
print('Verified external inventory',sum(baseline.values()),'and 13 routes',flush=True)
# Check the complete height allowance on both faces, including unfilled sites.
from control_bounds import separation
def bounds(row):
    return [float(row[k]) for k in ('x0','y0','z0','x1','y1','z1')]
obstacles=[(r['reference'],bounds(r)) for r in inventory
           if r['group']!='Control' and r['kind'] not in ('pair','signal')]
obstacles.extend((r['reference'],bounds(r)) for r in table(TMP/'SignalRegions.csv'))
obstacles.extend((r['case'],bounds(r)) for r in table(M/'TerminalTrials.csv') if 'local edge' in r['trial'])
bodies={r['reference'].split()[0] for r in inventory
        if r['group']=='Control' and r['kind']=='component'}
assert not bodies&dnps
checks=[]
for ref,p in parts.items():
    h=float(placement[ref]['allowance_mm'])
    if not h or ref.startswith('TP'):continue
    assert ref in bodies|dnps,ref
    x,y,w,d=p['box']
    z0,z1=(13.92-h,13.92) if p['face']=='F.Cu' else (15.6,15.6+h)
    envelope=[8+x-w/2,25+y-d/2,z0,8+x+w/2,25+y+d/2,z1]
    gap,nearest=min((separation(envelope,box),label) for label,box in obstacles)
    checks.append([ref,p['face'],'new' if ref in new else 'retained','DNP' if ref in dnps else 'fitted',
                   *[round(v,5) for v in envelope],nearest,round(gap,5),round(gap-.5,5),'HOLD'])
screen.rows('Bounds.csv','ref,side,change,status,x0,y0,z0,x1,y1,z1,nearest_external,nominal_mm,after_0.5_mm,release',checks)
shutil.copyfile(TMP/'Bounds.csv',HERE/'Bounds.csv')
assert {r[0] for r in checks if r[3]=='fitted'}==bodies
assert not [r for r in checks if r[-3]<-1e-6],[r for r in checks if r[-3]<-1e-6]
screen.rows('Changes.csv','reference,value,change,population,release',
    [[ref,(parts.get(ref) or oldrefs[ref])['value'],
      'added' if ref in new else 'removed' if ref in removed else 'updated',
      'absent' if ref in removed else 'DNP' if ref in dnps else 'bare pad' if ref.startswith('TP') else 'fitted','HOLD']
      for ref in sorted(new|removed|dnps|{r for r in set(parts)&set(oldrefs)
                 if any(parts[r][k]!=oldrefs[r][k] for k in ['value','origin','angle','face','package'])})])
screen.rows('PadAccess.csv','board,reference,pin,net,x_mm,y_mm,z_mm,width_mm,depth_mm,drill_mm,release',
            [r+['NO LEAD'] for r in fit.exits if r[0]=='Control' and r[1] in new and r[1].startswith('TP')])

def save(name):
    doc=App.newDocument(name)
    doc.Label=('Control C rear components' if name=='Control' else 'Station with Control C and KEMET APL90 Power')+' / HOLD'
    groups={}
    n=solids=0
    for card,label,c,s,kind in fit.pieces:
        if name=='Control' and card!='Control':continue
        ref=label.split()[0].split('.')[0]
        family=card
        if name=='Control':
            family='Current sensing' if ref in new else placement.get(ref,{}).get('origin','Board')
        if family not in groups:
            group=doc.addObject('App::Part','Group')
            group.Label=family
            groups[family]=group
        part=doc.addObject('Part::Feature','Item')
        groups[family].addObject(part)
        part.Label=label
        part.Shape=s
        part.addProperty('App::PropertyString','Role','Study').Role=kind
        part.ViewObject.ShapeColor=tuple(int(palette[c][i:i+2],16)/255 for i in (0,2,4))
        part.ViewObject.DisplayMode='Shaded'
        part.ViewObject.LineWidth=1.
        n+=1
        solids+=len(s.Solids)
    for family in ('Housing','Cooling','Dock','Reserved'):
        if family in groups:groups[family].Visibility=False
    doc.recompute()
    view=Gui.activeDocument().activeView()
    if name=='Control':view.viewTop()
    else:view.viewAxonometric()
    for _ in range(60):
        Gui.updateGui()
        time.sleep(.01)
    view.fitAll()
    doc.saveAs(str(TMP/(name+'.FCStd')))
    App.closeDocument(doc.Name)
    subprocess.run([sys.executable,'-B',str(M/'reload_model.py'),name,str(n)],check=True)
    shutil.copyfile(TMP/(name+'.FCStd'),HERE/(name+'.FCStd'))
    return n,solids

control=save('Control')
source=save('Source')
screen.rows('Audit.csv','item,result',[
    ['KiCad SHA256',board['sha256']],['Power SHA256',hashlib.sha256((M.parent/'power/Power.kicad_pcb').read_bytes()).hexdigest()],
    ['Footprints',len(parts)],['Bare DNP sites',len(dnps)],
    ['New references',len(new)],['Removed references',len(removed)],['Installed bodies',len(bodies)],
    ['APL90 non-Control inventory entries matched',sum(baseline.values())],
    ['Retained interboard routes',len(paths)],['Intersection candidates',trials],['Hits over 1e-5 mm3',len(hits)],
    ['Package envelopes checked',len(checks)],['Minimum new package to external envelope mm',min(r[-3] for r in checks if r[2]=='new')],
    ['Control features',control[0]],['Control solids',control[1]],['Control reload','PASS'],
    ['Source features',source[0]],['Source solids',source[1]],['Source reload','PASS'],['Release','HOLD']])
for file in ['PadAccess.csv','Changes.csv','Audit.csv','HarnessClearance.csv']:
    shutil.copyfile(TMP/file,HERE/file)
print('Completed',control,source,flush=True)
