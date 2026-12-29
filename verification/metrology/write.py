"""Rebuild only the explicit station M1 pages, their wiring and population overlay."""
import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from materials import WSK, footprint
from circuit import EXTERNAL, LOCAL, KELVIN, PROJ, EL, ROOT, pages, path
from pack import BASE, REMOVED, COMMON, PAGES
from capture import eff, label, read, rows, segment, sync, uid, xy
from peer import M1, original, original_rows

ASSEMBLY=PROJ.parent/'Assembly'
BEGIN='(text "11     /     M1'
END='(text "09     /     B1'
TAPS={'R8400': (248.92,187.96,4,'POST_KP','POST_KN'),
      'R501': (539.75,193.04,3,'CSB1','CSA1'),
      'R502': (438.15,233.68,4,'OUT_KP','OUT_KN')}


def terminals(source,root):
    """Explicit four-terminal pin numbers on the three existing topology symbols."""
    for ref,(x,y,second,plus,minus) in TAPS.items():
        k='M1.'+ref
        lib=f' (symbol "S_{ref}_1_1"\n'
        assert source.count(lib)==1
        tags=''
        for sense,side,name in ((2,-1,plus),(second,1,minus)):
            lib+=(f' (pin passive line(at {xy(side*2.54,5.08)} 270)(length 3.81)'
                  f'(name "{name}"(effects(font(size 1.26 1.26))))'
                  f'(number "{sense}"(effects(font(size 1.08 1.08)))))\n')
            tags+=f'(pin "{sense}"(uuid "{uid(k+"."+name)}"))'
        base=f' (symbol "S_{ref}_1_1"\n'
        if lib not in source:
            assert source.split(base)[1].startswith(' (pin passive line(at -7.62')
            source=source.replace(base,lib)
        force=source.split(lib)[1].splitlines()[:2]
        names=('I1','I2') if ref=='R501' else ('I2','I1')
        for i,(line,name) in enumerate(zip(force,names),1):
            match=lib+'\n'.join(force)
            force[i-1]=line.replace(f'(name "{i}"',f'(name "{name}"')
            assert f'(name "{name}"' in force[i-1]
            source=source.replace(match,lib+'\n'.join(force))
        if not root:
            continue
        start=f'(symbol(lib_id "SharedStation:S_{ref}")'
        orig=next(t for t in source.splitlines() if t.startswith(start))
        assert f'(at {xy(x,y)} 0)' in orig
        if tags not in orig:
            updated=orig.replace('(instances(',tags+'(instances(')
            # Reference above the upward sense departures. Leave force labels intact.
            updated=updated.replace(f'(property "Reference" "{ref}"(at {x} {y-4.7625:g} ',
                                    f'(property "Reference" "{ref}"(at {xy(x,y-9.525)} ')
            if xy(x,y-9.525) not in updated:
                updated=updated.replace(f'{x} {y-4.7625:.4f} ',xy(x,y-9.525)+' ')
            assert xy(x,y-9.525) in updated and tags in updated
            source=source.replace(orig,updated)
    return source


def panel(all_pages):
    out=[]
    teal='10 105 112'
    def note(x,y,text,size=2.,bold=False):
        out.append(f'(text "{text}"(exclude_from_sim no)(at {xy(x,y)} 0)' +
                   eff(size,'left',bold,teal) + f'(uuid "{uid("M1.panel."+xy(x,y))}"))')
    note(437,428,'11     /     M1     •     Current pickups and latched inhibit',3.10,True)
    for ref,(x,y,_,plus,minus) in TAPS.items():
        for side,net in ((-1,plus),(1,minus)):
            out.append(label(net,x+2.54*side,y-5.08,side>0,'M1.'+ref+'.'+net+'.label',size=1.27))
    for i,s in enumerate(all_pages):
        name,x,y=s.name,(392+138*(i%2))*1.27,(347+48*(i//2))*1.27
        scope=sorted(s.scope)
        h=max(32,4*(1+len(scope)))*1.27
        assert y+h < 556
        msg=(f'(sheet(at {xy(x,y)})(size {xy(130,h)})(exclude_from_sim no)(in_bom yes)(on_board no)(dnp no)'
             f'(stroke(width 0.4)(type default)(color {teal} 1))(fill(color 0 0 0 0))(uuid "{path(name)}")'
             f'(property "Sheetname" "{name}"(at {xy(x,y-3.81)} 0){eff(2.1,"left",True)})'
             f'(property "Sheetfile" "{name}.kicad_sch"(at {xy(x,y+h+2.54)} 0){eff(1.5,"left",hide=True)})')
        for j,net in enumerate(scope):
            v=y+5.08*(j+1)
            k='M1.root.'+name+'.'+net
            msg+=f'(pin "{net}" passive(at {xy(x,v)} 180){eff(1.42,"left")}(uuid "{uid(k)}"))'
            out.extend((segment(x-5.08,v,x,v,k+'.wire'),label(net,x-5.08,v,False,k+'.label',size=1.42)))
        out.append(msg+f'(instances(project "SharedStation"(path "/{ROOT}"(page "{i+10}")))))')
        note(x+49,y+.50*h,f'{i+10}    /    {name}',2.65,True)
    return '\n'.join(out)+'\n'


def native(all_pages,project):
    # The four retired children and their parents only exist together in Git.
    # Rebuild against that source even in write mode. Never add old pages back.
    for file in ['SharedStation.kicad_pro','SharedStation.kicad_sch','SharedStation.kicad_sym',
                 *(s.name+'.kicad_sch' for s in all_pages)]:
        (project/file).write_bytes(original('distribution/SharedStation/'+file))
    for s in all_pages:
        sync(project/(s.name+'.kicad_sch'),s.schematic().replace('IO1_','M1_'),False)
    pro=project/'SharedStation.kicad_pro'
    obj=json.loads(pro.read_text())
    fixed=[row for row in obj['sheets'] if not row[1].startswith('Sense')]
    assert len(fixed)==9 and fixed[0][0]==ROOT
    obj['sheets']=fixed+[[path(s.name),s.name] for s in all_pages]
    sync(pro,json.dumps(obj,indent=2)+'\n',False)
    root=project/'SharedStation.kicad_sch'
    prior=terminals(root.read_text(),True).replace('(rev "S4 / B1")','(rev "S4 / B1 / M1")')
    assert prior.count(END)==1
    sync(root,prior.split(END)[0].split(BEGIN)[0]+panel(all_pages)+prior[prior.index(END):],False)
    library=project/'SharedStation.kicad_sym'
    old=terminals(library.read_text(),False)
    b=old.index('(symbol "BR1_')
    before=old[:b].split('(symbol "M1_')[0]
    sync(library,before+''.join(s.library().replace('IO1_','M1_') for s in all_pages)+old[b:],False)


def ordered(s,item):
    def full(net):
        if net=='-':
            return 'NC'
        if net in s.globals:
            return net
        if net in s.scope:
            return '/'+net
        return '/'+s.name+'/'+net
    return ' '.join(pin+'='+full(net) for pin,_,net,_ in item.pin)


def registers(all_pages,write):
    parts,pins,delta=[],[],[]
    old={r['reference']:(r['board'],r['value']) for r in read(EL/'Parts.csv')}
    old.update({r['Ref']:('B1',r['Value']) for r in read(PROJ/'BridgeParts.csv')})
    old.update({r['Ref']:(r['Assembly'],r['MPN']) for r in original_rows('interfaces/Parts.csv')
                if r['Ref'] in ('R401','U307',*REMOVED)})
    cross=Counter()
    for s in all_pages:
        for ref,i in s.items.items():
            count=int(i.kind=='BUY')
            assert i.kind in ('ALIAS','BUY') and i.mpn,ref
            source,prior=old.get(ref,('',''))
            assert source==BASE.get(ref,''),ref
            action='SUPERSEDE' if source else 'ADD' if count else i.kind
            parts.append((ref,i.mpn,count,i.package,'HOLD',i.role,s.name,i.value,i.package,i.source))
            pins.append((s.name,ref,ordered(s,i)))
            delta.append((s.side[ref],ref,source,prior,action,i.mpn,3*count,s.name,i.role,'HOLD'))
        cross.update(set(net for item in s.items.values() for _,_,net,_ in item.pin if net in s.globals))
    for ref,(source,role) in REMOVED.items():
        assert old[ref][0]==source
        delta.append(('Control',ref,source,old[ref][1],'DNP','DNP',0,PAGES[1],role,'HOLD'))
    assert {k for k,v in cross.items() if v==1}==EXTERNAL and set(cross)==LOCAL|EXTERNAL|COMMON
    assert len(set(r[1] for r in delta))==len(delta)
    sync(PROJ/'SenseParts.csv',rows('Ref Candidate_MPN Units_per_station Grade_or_task Status Role Sheet Value Package Source'.split(),parts),write)
    sync(PROJ/'SensePins.csv',rows(('Sheet','Ref','Pin_order'),pins),write)
    sync(ASSEMBLY/'SenseDelta.csv',rows('Board Ref Input Old_value Action MPN Compact_qty Sheet Role Status'.split(),sorted(delta)),write)
    print(f'M1 / K1    {len(parts)} entries, {sum(t[2] for t in parts)} packages per station and {sum(len(t[2].split()) for t in pins)} terminals. HOLD.')


def run(write=False):
    if not __debug__:
        raise SystemExit('Assertions are required')
    for m,(name,*_) in WSK.items():
        sync(PROJ/'Metrology.pretty'/(name+'.kicad_mod'),footprint(m),write)
    items=pages()
    registers(items,write)
    with TemporaryDirectory() as tmp:
        native(items,Path(tmp))
    print('Historical M1/K1 pages and interface register at', M1[:7])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true',help='Regenerate the M1 station subset')
    run(parser.parse_args().write)
