"""L01. Transform isolated copies only. KiCad 9, UTF-8. No CAM output."""
from collections import Counter
from copy import deepcopy
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PCBA = ROOT/'manufacturing/pcba'
sys.path.insert(0, str(PCBA))
from boards import BOARDS, SRC, OUT, digest, table, write
from cam import read_gbr, stencil
import pcbnew as k

NAME = 'MUPS_L01'
PRETTY = NAME + '.pretty'
SYMS = NAME + '.kicad_sym'
I1 = SRC/'interfaces'
WIRE = ROOT/'manufacturing/harnesses'
BUY = ROOT/'manufacturing/purchasing'
q = lambda x: json.dumps(x, ensure_ascii=False)


def parse(path):
    # Retain quoted tokens, written precision, punctuation and escapes in this dialect.
    tree = []
    stack = [tree]
    for tok in re.finditer(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+', path.read_text()):
        s = tok.group()
        if s == '(':
            stack[-1].append([])
            stack.append(stack[-1][-1])
        elif s == ')':
            stack.pop()
        else:
            stack[-1].append(s)
    assert stack == [tree] and len(tree) == 1
    return tree[0]


def dump(tree):
    if isinstance(tree, str):
        return tree
    return '(' + ' '.join(dump(x) for x in tree) + ')'


def emit(path, tree):
    path.write_text('(' + '\n'.join(dump(x) for x in tree) + '\n)\n')


def children(tree, key):
    return [a for a in tree if isinstance(a,list) and a[0]==key]


def get(tree, key):
    a, = children(tree,key)
    return a


def props(tree):
    return {json.loads(p[1]):p for p in children(tree,'property')}


def value(tree, key):
    return json.loads(props(tree)[key][2])


def without_paste(fp):
    pads = children(fp,'pad')
    assert len(pads)==2 and {p[1] for p in pads}=={'"1"','"2"'}
    for p in pads:
        ls = get(p,'layers')
        ls[:] = [layer for layer in ls if layer not in ('"F.Paste"','"B.Paste"')]
        assert any('Mask' in layer for layer in ls)


def symbol(definition, name, row, fp, item):
    sym = deepcopy(definition)
    sym[1] = q(name)
    for sub in children(sym,'symbol'):
        suffix = re.search(r'_\d+_\d+$', json.loads(sub[1]))[0]
        sub[1] = q(name+suffix)
    fields = props(sym)
    fields['Footprint'][2] = q(NAME+':'+fp)
    fields['Value'][2] = q(row['value'])
    fields['Reference'][2] = q(re.sub(r'\d+$','',row['reference']))
    if 'ki_fp_filters' in fields:
        fields['ki_fp_filters'][2] = q(fp)
    for key, text in [('L01 site',name),('Disposition','HOLD / '+row['status']),
                      ('Candidate only',row['candidate']),('P01 ID',item.get('id','')),
                      ('Role',row['role'])]:
        if text:
            field = ['property',q(key),q(text),['at','0','0','0'],
                     ['effects',['font',['size','1','1']],['hide','yes']]]
            sym.insert(sym.index(children(sym,'symbol')[0]) if children(sym,'symbol') else len(sym),field)
    return sym


def land(board, project, row, placed, output, sources):
    lib,part = row['footprint'].split(':')
    rel = Path(lib+'.pretty')/(part+'.kicad_mod')
    src = project/rel if (project/rel).is_file() else PCBA/'KiCad/footprints'/rel
    fp = [s for s in parse(src) if not(isinstance(s,list) and s[0]=='model')]
    models = deepcopy(children(placed,'model'))
    for model in models:
        if '${KIPRJMOD}' in model[1]:
            sub = project.relative_to(ROOT).as_posix()
            model[1] = model[1].replace('${KIPRJMOD}', '${MUPS_ROOT}/'+sub)
            assert Path(json.loads(model[1]).replace('${MUPS_ROOT}',str(ROOT))).is_file()
    placed[:] = [s for s in placed if not(isinstance(s,list) and s[0]=='model')] + models
    fp += models
    tag = hashlib.sha256(dump(models).encode()).hexdigest()[:8]
    name = board+'_'+part+'_'+tag
    if row['status']=='DNP':
        name += '_OPEN'
        without_paste(fp)
        get(fp,"attr").append("dnp")
        without_paste(placed)
    fp[1] = q(name)
    props(fp)['Value'][2] = q(name)
    placed[1] = q(NAME+':'+name)
    if name not in sources:
        emit(output/PRETTY/(name+'.kicad_mod'),fp)
        sources[name] = (str(src.relative_to(ROOT)), ' '.join(json.loads(m[1]) for m in models))
    else:
        assert parse(output/PRETTY/(name+'.kicad_mod')) == fp
    return name


def rule_deck(board, project):
    settings = json.loads((project/(board+'.kicad_pro')).read_text())['board']['design_settings']
    assert not settings['drc_exclusions']
    r = settings['rules']
    pairs = [('track_width','min_track_width'),('clearance','min_clearance'),
             ('hole_size','min_through_hole_diameter'),('hole_clearance','min_hole_clearance'),
             ('hole_to_hole','min_hole_to_hole'),('annular_width','min_via_annular_width'),
             ('via_diameter','min_via_diameter'),('edge_clearance','min_copper_edge_clearance')]
    rules = ['(version 1)', '# L01 '+board+' / HOLD. Use only with matching project settings.']
    for name, param in pairs:
        floor = r[param]
        # Catch-all pair rules can override a zone's larger local clearance on refill.
        if name=='clearance' and board!='Carrier':
            assert floor>0
            continue
        if board == 'Carrier' and name in ['track_width','clearance']:
            assert floor==0
            floor = 0.20
        assert floor>0
        rules.append(f'(rule "L01 {board} {name}" (constraint {name} (min {floor}mm)))')
    if board=='Supervisor':
        rules.append("""(rule "L01 Supervisor retained fill" (condition "A.Type == 'Zone' || B.Type == 'Zone'") (constraint clearance (min 0.200mm)))""")
    return '\n'.join(rules)+'\n'


def tables(output):
    for name,lib,ext in [('fp','fp',PRETTY),('sym','sym',SYMS)]:
        (output/(name+'-lib-table')).write_text(
            '('+lib+'_lib_table (version 7)\n  (lib (name "'+NAME+'") (type "KiCad") '
            '(uri "${MUPS_ROOT}/studies/library-transfer/L01/'+ext+'") (options "") '
            '(descr "MUPS L01 integrated design review / HOLD")))\n')


def build(output, temp):
    """Emit libraries and transient transfer witnesses. Never edit a source file."""
    output.mkdir()
    (output/PRETTY).mkdir()
    (output/'rules').mkdir()
    tables(output)
    items = {r['id']:r for r in table(BUY/'Allocation.csv')}
    sources,used,devices = {},Counter(),{}
    symbols = ['kicad_symbol_lib',['version','20241209'],['generator',q('MUPS_L01')]]
    for board,(rev,d,*_) in BOARDS.items():
        print('Mapping',board,flush=True)
        project = SRC/d
        target = temp/board
        target.mkdir()
        sch = parse(project/(board+'.kicad_sch'))
        pcb = parse(project/(board+'.kicad_pcb'))
        cache = get(sch,'lib_symbols')
        library = {s[1]:s for s in children(cache,'symbol')}
        cache[:] = ['lib_symbols']
        instances = {value(s,'Reference'):s for s in children(sch,'symbol')}
        placements = {value(f,'Reference'):f for f in children(pcb,'footprint')}
        schedule = {r['reference']:r for r in table(OUT/board/'Assembly.csv')}
        assert placements.keys()==schedule.keys()=={r for r in instances if not r.startswith('#')}
        markers = set()
        for ref,s in instances.items():
            if not ref.startswith('#'):
                continue
            old = get(s,'lib_id')[1]
            assert old=='"power:PWR_FLAG"'
            name = 'PWR_FLAG'
            if old not in markers:
                markers.add(old)
                flag = deepcopy(library[old])
                flag[1] = q(name)
                symbols.append(flag)
                flag = deepcopy(flag)
                flag[1] = q(NAME+':'+name)
                cache.append(flag)
            get(s,'lib_id')[1] = q(NAME+':'+name)
        for ref,row in schedule.items():
            assert row['release']=='HOLD' and row['revision']==rev
            s,f = instances[ref],placements[ref]
            item = items.get('I.U2501' if board=='Carrier' and ref=='U2501' else f'P.{board}.{ref}',{})
            assert bool(item)==(row['status']=='FIT')
            if item:
                assert (item['candidate'],item['assembly'],item['release_qty'],item['kit'],item['instrument'])==(
                    row['candidate'],board,'0',row['compact_review'],row['instrument_review'])
            assert row['footprint']==json.loads(f[1])==value(s,'Footprint')
            name = f'{board}_{rev.replace(".","_")}_{ref}'
            old = get(s,'lib_id')[1]
            key = land(board,project,row,f,output,sources)
            used[key]+=1
            assert (get(s,'dnp')[1]=='yes')==(row['status']=='DNP')
            sym = symbol(library[old],name,row,key,item)
            symbols.append(sym)
            cached = deepcopy(sym)
            cached[1] = get(s,'lib_id')[1] = q(NAME+':'+name)
            props(s)['Footprint'][2] = q(NAME+':'+key)
            get(sym,'in_bom')[1] = get(cached,'in_bom')[1] = get(s,'in_bom')[1]
            cache.append(cached)
            devices[board,ref] = row | dict(symbol=name,land=key,old=json.loads(old),item=item)
        emit(target/(board+'.kicad_sch'),sch)
        emit(target/(board+'.kicad_pcb'),pcb)
        shutil.copy(project/(board+'.kicad_pro'),target)
        rule = output/'rules'/(board+'.kicad_dru')
        rule.write_text(rule_deck(board,project))
        shutil.copy(rule,target)
        for tab in ('sym-lib-table','fp-lib-table'):
            # Resolve the library under test, not any installed or previously generated copy.
            (target/tab).write_text((output/tab).read_text().replace(
                '${MUPS_ROOT}/studies/library-transfer/L01',output.as_posix()))
    emit(output/SYMS,symbols)
    write(output/'Origins.csv','land parent_file model_uri uses release',
          [(key,*sources[key],n,'HOLD') for key,n in sorted(used.items())])
    return devices


def cli(cwd,*args):
    proc = subprocess.run(['kicad-cli',*args],cwd=cwd,capture_output=True,text=True)
    if proc.returncode:
        raise RuntimeError(f'{args} {proc.stdout} {proc.stderr}')
    return proc.stdout


def native(board, directory, devices):
    here = directory/board
    sch = board+'.kicad_sch'
    cli(here,'sch','erc','--severity-all','--format','json','-o','erc.json',sch)
    cli(here,'pcb','drc','--severity-all','--all-track-errors','--schematic-parity','--format','json',
        '-o','drc.json',board+'.kicad_pcb')
    erc,drc = [json.loads((here/(s+'.json')).read_text()) for s in ['erc','drc']]
    errors = [r for sheet in erc['sheets'] for r in sheet['violations']]
    for key,rows in [('erc',errors)]+[(s,drc[s]) for s in ('violations','schematic_parity','unconnected_items')]:
        assert not rows, (board,key,len(rows),rows[:2])
    cli(here,'sch','export','netlist','--format','kicadxml','-o','transferred.xml',sch)
    def read_net(path,after):
        xml = ET.parse(path)
        sites = {}
        for c in xml.findall('components/comp'):
            ref = c.get('ref')
            site = devices[board,ref]
            lib = c.find('libsource')
            assert lib.get('lib')+':'+lib.get('part')==(NAME+':'+site['symbol'] if after else site['old'])
            assert c.findtext('footprint')==(NAME+':'+site['land'] if after else site['footprint'])
            sites[ref] = (c.findtext('value'),c.find('property[@name="dnp"]') is not None)
        nets = sorted((n.get('ref'),n.get('pin'),net.get('name'),n.get('pinfunction',''),n.get('pintype',''))
                      for net in xml.findall('nets/net') for n in net.findall('node'))
        return sites,nets
    before = read_net(OUT/board/'Circuit.xml',False)
    after = read_net(here/'transferred.xml',True)
    assert before==after,(board,'netlist')
    print(board,len(after[0]),len(after[1]),'native transfer OK',flush=True)
    return after
