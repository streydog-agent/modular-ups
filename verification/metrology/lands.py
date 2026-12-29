"""Check actual pad positions on the two old PCBs, both generated revisions and the head land."""
import argparse
import csv
import io
import math
from pathlib import Path
import re
import sys
import shutil
import tempfile
from peer import original

HERE = Path(__file__).resolve().parent
EL = HERE.parents[1]/'electronics'
ASM = EL/'distribution/Assembly'
sys.path.insert(0,str(ASM))
import build
import native

LIB = EL/'distribution/SharedStation/Metrology.pretty'
Q01 = 'CSS4J_4026_K_Q01'
HEAD = 'CSS4J_4026_2m_Head_M1'
# local x/y on the PCB, top face, looking down at the component
GEOM = {1:(-4.025,.85,2.55,5.6), 2:(-4.025,-3.2,2.55,.9),
        3:(4.025,-3.2,2.55,.9), 4:(4.025,.85,2.55,5.6)}
NETS = {'R591':'L_IN B1_K A1_K L1_IN', 'R592':'L_IN B2_K A2_K L2_IN',
        'R501':'LV_FAST CSB1 CSA1 L_IN'}
TARGET = {'R591':'R572.1 R571.1', 'R592':'R672.1 R671.1', 'R501':'R8210.1 R8211.1'}


def geometry(block):
    pattern = (r'\(pad "(\d)" smd rect\s+\(at ([-.\d]+) ([-.\d]+)[^)]*\)'
               r'\s+\(size ([.\d]+) ([.\d]+)\)')
    points = re.findall(pattern,block)
    assert len(points)==4
    return {int(k):tuple(map(float,n)) for k,*n in points}


def same_side(pts, force, sense):
    x,y,*_ = pts[force]
    a,b,*_ = pts[sense]
    return x==a and math.isclose(abs(y-b),4.05)


def check_head():
    shape=geometry((LIB/(HEAD+'.kicad_mod')).read_text())
    assert shape == {1:GEOM[1],2:GEOM[2],3:GEOM[4],4:GEOM[3]}
    net = {int(r['pin']):r['net'].split('/')[-1] for r in build.read(EL/'distribution/Pins.csv')
           if r['project']=='SharedHead' and r['ref']=='R2501'}
    assert net == {1:'RUN_SW',2:'AUX_KP',3:'RUN_DS',4:'AUX_KN'}
    assert same_side(shape,1,2) and same_side(shape,3,4)
    assert GEOM[3][3] == .9 and shape[3][3]==5.6


def board(project, board_name, revision, raw):
    body=(project/(board_name+'.kicad_pcb')).read_text()
    blocks = {native.REF.search(m[0])[1]:m[0] for m in native.FEATURE.finditer(body)
              if m[1]=='footprint'}
    land = Q01
    library = (project/'WireHands.pretty'/(land+'.kicad_mod')).read_text()
    assert library==native.shunts.AUTHORITY.read_text()
    for ref in (('R591','R592') if board_name=='Power' else ('R501',)):
        block = blocks[ref]
        assert 'WireHands:'+land in block
        geom = geometry(block)
        assert geom==geometry(library)
        assert geom==GEOM
        x,y,*angle = map(float,re.search(r'\(at ([-\d. ]+)\)',block)[1].split())
        theta = math.radians(angle[0] if angle else 0)
        nets = {}
        for pin in re.findall(r'^\t\t\(pad .*?^\t\t\)',block,re.S|re.M):
            nets[int(re.search(r'pad "(\d)"',pin)[1])]=re.search(r'\(net \d+ "/?([^"]+)"',pin)[1]
        assert [nets[i] for i in range(1,5)]==NETS[ref].split()
        for i,(u,v,w,h) in sorted(geom.items()):
            a=round(x+u*math.cos(theta)+v*math.sin(theta)-(100 if board_name=='Control' else 0),4)
            b=round(y-u*math.sin(theta)+v*math.cos(theta)-(50 if board_name=='Control' else 0),4)
            assert raw[ref,i]==(nets[i],a,b)
            yield 'Pads',(board_name,revision,ref,i,nets[i],u,v,w,h,a,b)
        force = ref=='R501' and revision=='input'
        for r,net in zip(TARGET[ref].split(),(nets[1],nets[4]) if force else (nets[2],nets[3])):
            assert re.search(r'\(net \d+ "/?'+net+r'"\)',blocks[r.split('.')[0]])
        for swap in (False,True):
            trial = {**geom,2:geom[3],3:geom[2]} if swap else geom
            pos = same_side(trial,1,2)
            neg = same_side(trial,4,3)
            assert pos==neg== (not swap)
            for current in (-1,1):
                indicated = current*5*(1 if pos else -1)
                assert (indicated*current>0) != swap
                yield 'Sign',(board_name,revision,ref,'swap' if swap else 'as drawn',current,current*5,
                              indicated,TARGET[ref],'force 1−4' if force else '2−3',
                              'reject swap' if swap else 'reject force tap' if force else 'check installed')
    if board_name=='Power':
        for label,x in zip(('R671','R672'),(52.58,49.7)):
            assert '(at '+str(x)+' 8.05 ' in blocks[label]
        # Check the exact physical controller pins and the boost direction.
        for terminal,net in [(1,'CSA2_PROT'),(2,'CSB2_PROT'),(35,'CSB_PROT'),(36,'CSA_PROT'),(44,'AGND')]:
            pad=blocks['U501'].split(f'(pad "{terminal}" ',1)[1].split('\n\t\t)',1)[0]
            assert re.search(r'\(net \d+ "/'+net+r'"\)',pad),terminal


def diagram():
    # Both panels use actual local pad coordinates, same 35 px/mm scale.
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="540" viewBox="0 0 1120 540">',
         '<rect width="1120" height="540" fill="#f4f7f9"/>',
         '<g font-family="DejaVu Sans, sans-serif" text-anchor="middle" fill="#16304a">']
    def line(x,y,label,size=16,weight='normal',color='#16304a'):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{label}</text>')
    line(560,41,'CSS4J 5 mΩ   /   R501, R591 and R592',27,'bold')
    line(560,69,'Top view in footprint coordinates   •   +1 A into force pad 1, out of force pad 4')
    for ok,x in ((False,285),(True,835)):
        color = '#096a62' if ok else '#ae3e24'
        line(x,114,'Q01   /   RETAIN' if ok else 'SWAPPED   /   REJECT',21,'bold',color)
        pads = geometry(native.shunts.AUTHORITY.read_text())
        if not ok:
            pads[2],pads[3]=pads[3],pads[2]
        for k,(u,v,w,h) in pads.items():
            a,b = x+35*u,298+35*v
            fill = color if k in (2,3) else '#233e55'
            out.append(f'<rect x="{a-17.5*w:g}" y="{b-17.5*h:g}" width="{35*w:g}" height="{35*h:g}" fill="{fill}"/>')
            line(a,b+6,{1:'1  F+',4:'4  F−',2:'2  K+',3:'3  K−'}[k],17,'bold','#fff')
            if k in (2,3):
                line(a,159,'High side' if u<0 else 'Low side',14)
        out.append(f'<path d="M{x-95} 326 h170 v-11 l19 15 -19 15 v-11 h-170z" fill="#5a7183"/>')
        line(x,304,'+1 A',18,'bold')
        line(x,378,'V(2) − V(3)',15)
        line(x,405,'+5 mV' if ok else '−5 mV',22,'bold',color)
        line(x,461,'Source to CSB, winding to CSA' if ok else 'Unusable in boost',18,'bold',color)
    line(560,509,'R2501 uses the 2 mΩ head map. Its force pads are 1 and 3. Do not substitute the station land.',16)
    return '\n'.join(out+['</g>','</svg>',''])


def control_pickup(source):
    # Only the old R501 departures are needed here. The central assembly
    # generator now deliberately emits schematic-only Control and Power.
    ids = {net:int(code) for code,net in re.findall(r'^\t\(net (\d+) "(.*?)"\)$',source,re.M)}
    def change(match):
        block = match.group()
        ref = native.REF.search(block)[1] if match[1]=='footprint' else ''
        return native.shunts.modify(block,match[1],ids,ref)
    modified = native.FEATURE.sub(change,source).rstrip()[:-1]
    return modified+''.join(native.shunts.routes(ids,native.segment))+')\n'


def distributed():
    """The new 1 mΩ devices keep Q01 polarity but have different locations."""
    path = EL.parent/'physical/Power/Power.kicad_pcb'
    blocks = {native.REF.search(m[0])[1]:m[0] for m in native.FEATURE.finditer(path.read_text())
              if m[1]=='footprint'}
    def net(ref, number):
        pad = blocks[ref].split(f'(pad "{number}" ',1)[1].split('\n\t\t)',1)[0]
        return re.search(r'\(net \d+ "([^"]+)"\)',pad)[1]
    for i, tag, ch, a, b in ((1,570,'',36,35),(2,670,'2',1,2)):
        ref = 'R'+str(590+i)
        assert geometry(blocks[ref])==GEOM and '"CSS4J-4026R-1L00F"' in blocks[ref]
        assert net(ref,1)=='L_IN' and net(ref,4)==f'/Boost/L{i}_IN'
        assert net(ref,2)==net(f'R{tag+2}',1)==f'B{i}_K'
        assert net(ref,3)==net(f'R{tag+1}',1)==f'A{i}_K'
        assert net(f'R{tag+2}',2)==net('U501',b)==f'/Boost/CSB{ch}_PROT'
        assert net(f'R{tag+1}',2)==net('U501',a)==f'/Boost/CSA{ch}_PROT'
    print('Distributed Power Q01 pickup polarity agrees at both LM5170 channels.')


def replay(write=False):
    check_head()
    raw={(r['reference'],int(r['pin'])):(r['net'].lstrip('/'),float(r['u_mm']),float(r['v_mm']))
         for r in build.read(EL/'Pins.csv') if r['reference'] in NETS and r['board'] in ('Power','Control')}
    reports={'Pads':['board revision ref pin net local_x_mm local_y_mm size_x_mm size_y_mm board_u_mm board_v_mm'.split()],
             'Sign':['board revision ref pads trial_A V14_mV V23_mV inputs amplifier_pickup disposition'.split()]}
    omitted=build.changes({(a,b):(c,d,e) for a,b,c,d,e in build.inventory()})
    with tempfile.TemporaryDirectory() as tmp:
        for name in ('Power','Control'):
            dest = Path(tmp)/name
            shutil.copytree(EL/name/'WireHands.pretty', dest/'WireHands.pretty')
            file = name+'.kicad_pcb'
            old = (EL/name/file).read_text()
            assert old == original(name+'/'+file).decode('utf-8')
            trial = control_pickup(old) if name=='Control' else native.layout(old,name,set(omitted[name]))
            (dest/file).write_text(trial)
            for proj,status in ((EL/name,'input'),(dest,'M1')):
                for title,row in board(proj,name,status,raw):
                    reports[title].append(row)
    distributed()
    files={'Polarity.svg':diagram()}
    for name,data in reports.items():
        stream=io.StringIO()
        csv.writer(stream,lineterminator='\n').writerows(data)
        files[name+'.csv']=stream.getvalue()
    for filename,content in files.items():
        if write:
            (HERE/filename).write_text(content,encoding='utf8')
        else:
            assert (HERE/filename).read_text(encoding='utf8')==content,filename
    print('24 PCB pad positions, 24 signed vectors including rejected swaps, separate R2501 head assignments checked. HOLD.')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    parser=argparse.ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group()
    action.add_argument('--check',action='store_true')
    action.add_argument('--write',action='store_true')
    replay(parser.parse_args().write)
