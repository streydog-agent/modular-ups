"""Read back or regenerate the B1 subset of the native SharedStation project."""
import argparse
import json
from collections import Counter
from sheets import EL, G, PROJ, ROOT, SHARED, PICKUPS, pages, path
from capture import eff, label, read, rows, segment, sync, uid, xy


ASSEMBLY = PROJ.parent / 'Assembly'
START = '(text "09     /     B1'
END = '(sheet_instances(path "/"(page "1")))'
FUSE = '0451.375MRL'


def panel(all_pages):
    out = []

    def note(x,y,text,size=2.2,bold=False,color='24 57 83'):
        out.append(f'(text "{text}"(exclude_from_sim no)(at {xy(x,y)} 0)' +
                   eff(size,'left',bold,color) + f'(uuid "{uid("B1.note."+xy(x,y))}"))')

    teal, red = '10 105 112', '159 67 21'
    note(609,21,'09     /     B1     •     Power and Control',3.1,True,teal)
    note(609,33,'Guarded two-phase stage     /     One identical set per station',1.94)
    captions = [
        'U501, directly mounted L501/L502 and compensation',
        'Series current vetoes and analog reset',
        'F90010, independent logic, first timed dump',
        'F90011, independent logic, second timed dump',
        'Local storage, independent terminal checks and drains',
    ]
    for i,s in enumerate(all_pages):
        name, x, y = s.name, 514*1.27, (46+i*60)*1.27
        scope = sorted(s.scope)
        h = max(26, 4*(len(scope)+1))*1.27
        message = (f'(sheet(at {xy(x,y)})(size {xy(145,h)})(exclude_from_sim no)(in_bom yes)(on_board no)(dnp no)'
                   f'(stroke(width 0.4)(type default)(color {teal} 1))(fill(color 0 0 0 0))(uuid "{path(name)}")'
                   f'(property "Sheetname" "{name}"(at {xy(x,y-3.81)} 0){eff(2.1,"left",True)})'
                   f'(property "Sheetfile" "{name}.kicad_sch"(at {xy(x,y+h+2.54)} 0){eff(1.5,"left",hide=True)})')
        for j,net in enumerate(scope):
            v = y+5.08*(j+1)
            k = 'B1.root.'+name+'.'+net
            message += f'(pin "{net}" passive(at {xy(x,v)} 180){eff(1.42,"left")}(uuid "{uid(k)}"))'
            out.append(segment(x-5.08,v,x,v,k+'.wire'))
            out.append(label(net,x-5.08,v,False,k+'.label',size=1.42))
        out.append(message+f'(instances(project "SharedStation"(path "/{ROOT}"(page "{i+5}")))))')
        note(x+42,y+.40*h,'0'+str(i+5)+'    /    '+name,2.50,True,teal)
        note(x+42,y+.65*h,captions[i],1.70)
    note(17,428,'10     /     Read the functional overview with its component sheets',3.1,True,teal)
    note(17,446,'X9632 is expanded on BridgeCore. BridgeHalt independently inhibits each low-side driver and resets the existing command. Clock and permission checks are still required.')
    note(17,458,'X9602 and X9612 use BridgeGuardA. X9603 and X9613 use BridgeGuardB. The two channels have separate retained nodes, pickups, launch pairs and trip memory.')
    note(17,470,'HV_LOCAL is upstream of D504 and both damping paths. CAP_P is a separate energy island. BridgeStores implements the direct contacts and guards on the actual terminals.')
    note(17,484,'Keep the four shared rails and permanent P2. Both inductors stay on Power. Keep the same two PCB assignments. Connect no legacy P4 return or switched negative.',2.2,True)
    note(17,512,'DESIGN HOLD    /    0 J    /    Coordination and verification only',3.1,True,red)
    note(17,528,'Use the B1 register over the old board inputs for every changed position. The new protection, discharge and clamp paths require routing and independent verification.')
    note(17,540,'Keep every inhibit open. The absence of an alarm cannot prove isolation, an intact return, current arrest or the discharge of any individual capacitor.')
    return '\n'.join(out)+'\n'


def native(all_pages, write):
    root = PROJ/'SharedStation.kicad_sch'
    library = PROJ/'SharedStation.kicad_sym'
    pro = PROJ/'SharedStation.kicad_pro'
    for s in all_pages:
        sync(PROJ/(s.name+'.kicad_sch'),s.schematic().replace('IO1_','BR1_'),write)
    project = json.loads(pro.read_text())
    sheets = [x for x in project['sheets'] if not x[1].startswith('Bridge')]
    assert [t[1] for t in sheets[:4]] == ['SharedStation','StartTap','TapSense','TapPermit']
    assert sheets[0][0] == ROOT and [t[1] for t in sheets[4:]] == ['SensePeak','SenseHalt','SensePack','SenseProof']
    project['sheets'] = sheets[:4] + [[path(s.name),s.name] for s in all_pages] + sheets[4:]
    sync(pro,json.dumps(project,indent=2)+'\n',write)
    prior = root.read_text()
    assert prior.count(END) == 1
    prefix = prior.split(END)[0].split(START)[0]
    prefix = prefix.replace('(paper "A2")','(paper "A1")').replace('(rev "S2")','(rev "S4 / B1")')
    assert '(paper "A1")' in prefix
    head = []
    for line in prefix.splitlines():
        if line.startswith(('(symbol(lib_id "SharedStation:S_F90010"', '(symbol(lib_id "SharedStation:S_F90011"')):
            line = line.replace('"Value" "TBD"','"Value" "'+FUSE+'"')
            assert '"Value" "'+FUSE+'"' in line
        head.append(line)
    assert sum(1 for line in head if FUSE in line) == 2
    sync(root,'\n'.join(head)+'\n'+panel(all_pages)+prior[prior.index(END):],write)
    old = library.read_text().rstrip()
    assert old.endswith(')')
    prefix = old[:-1].split('(symbol "BR1_')[0]
    sync(library,prefix+''.join(s.library().replace('IO1_','BR1_') for s in all_pages)+')\n',write)


def ordered(s,item):
    def full(net):
        if net == '-':
            return 'NC'
        if net in SHARED:
            return net
        if net in s.scope:
            return '/'+net
        return '/'+s.name+'/'+net
    return ' '.join(pin+'='+full(net) for pin,_,net,_ in item.pin)


def registers(all_pages,write):
    parts, pins, delta = [], [], []
    old = {r['reference']:(r['board'],r['value']) for r in read(EL/'Parts.csv')}
    for r in read(EL/'interfaces/Parts.csv'):
        old.setdefault(r['Ref'],(r['Assembly'],r['MPN']))
    on_existing_lands = {'C516','C616','R528','R628','C517','C520','C8223'}
    branch_count = Counter()
    for s in all_pages:
        assert not s.ports
        for ref,i in s.items.items():
            count = int(i.kind=='BUY')
            assert i.kind in ('PORT','ALIAS','BUY') and i.mpn
            parts.append((ref,i.mpn,count,i.package,'HOLD',i.role,s.name,i.value,i.package,i.source))
            pins.append((s.name,ref,ordered(s,i)))
            board = s.side[ref]
            source, value = old.get(ref,('',''))
            assert not source or source == board, (ref,board,source)
            action = ('SUPERSEDE' if source else 'ADD') if count else i.kind
            if ref in on_existing_lands:
                assert source==board
                action = 'RETUNE'
            delta.append((board,ref,source,value,action,i.mpn,3*count,s.name,i.role,'HOLD'))
        branch_count.update(set(net for item in s.items.values() for _,_,net,_ in item.pin if net in SHARED))
    assert set(branch_count)==SHARED
    assert {net for net,count in branch_count.items() if count==1} == set(PICKUPS.values())
    for ref in ('F90010','F90011'):
        source,value = old[ref]
        delta.append((source,ref,source,value,'SUPERSEDE',FUSE,3,'SharedStation','SYS5 takeoff, verify selectivity','HOLD'))
    for ref in ('R7804','R7814','R90161','R90168','R90184'):
        source, value = old[ref]
        note = ('No legacy clear pull-up to either external release edge' if source=='Power' else
                'Remove pull-up from five volts. Trips now use separate V3V3 receiver bias')
        delta.append((source,ref,source,value,'DNP','',0,'Assembly',note,'HOLD'))
    assert len(set(row[1] for row in delta)) == len(delta)
    sync(PROJ/'BridgeParts.csv',rows('Ref Candidate_MPN Units_per_station Grade_or_task Status Role Sheet Value Package Source'.split(),parts),write)
    sync(PROJ/'BridgePins.csv',rows(('Sheet','Ref','Pin_order'),pins),write)
    sync(ASSEMBLY/'BridgeDelta.csv',rows('Board Ref Input Old_value Action MPN Compact_qty Sheet Role Status'.split(),sorted(delta)),write)
    print(f'B1: {len(parts)} positions, {sum(item[2] for item in parts)} physical packages per station, '
          f'{sum(len(item[2].split()) for item in pins)} child pins. HOLD.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true',help='Update B1 pages, entries and tables')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    items = pages()
    registers(items,args.write)
    native(items,args.write)


if __name__=='__main__':
    main()
