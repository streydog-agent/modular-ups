"""Small deterministic KiCad 9 writer for off-board capture sheets.

All electrical assignments live in the individual designs. Coordinates here
are mm. This is deliberately a schematic writer, never a footprint or layout
generator. Library entries and instances derive from the same ordered pins.
"""
import csv
from dataclasses import dataclass
import io
from pathlib import Path
import re
from uuid import uuid5, NAMESPACE_URL


def uid(s):
    return str(uuid5(NAMESPACE_URL, 'modular-ups/head/IO1/' + s))


def read(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def rows(cols, data):
    stream = io.StringIO()
    writer = csv.writer(stream,lineterminator='\n')
    writer.writerow(cols)
    writer.writerows(data)
    return stream.getvalue()


def sync(path, content, write):
    if write:
        path.write_text(content,encoding='utf-8')
    elif path.read_text(encoding='utf-8') != content:
        raise SystemExit(f'{path} differs from capture. Inspect before --write.')


def num(x):
    return f'{x:.4f}'.rstrip('0').rstrip('.') if abs(x) > 1e-8 else '0'


def xy(x,y):
    return num(x)+' '+num(y)


def eff(size, side='', bold=False, color='', hide=False):
    return ('(effects(font(size '+xy(size,size)+')'+('(bold yes)' if bold else '')+
            ('(color '+color+' 1)' if color else '')+')'+('(justify '+side+')' if side else '')+
            ('(hide yes)' if hide else '')+')')


def prop(k,v,x,y,size=1.3,bold=False,hide=False):
    assert '"' not in v
    return f'(property "{k}" "{v}"(at {xy(x,y)} 0){eff(size,bold=bold,hide=hide)})'


def segment(x,y,u,v,k):
    return f'(wire(pts(xy {xy(x,y)})(xy {xy(u,v)}))(stroke(width 0)(type default))(uuid "{uid(k)}"))'


def label(net,x,y,right,k,kind='label',size=1.35):
    shape = '(shape passive)' if kind!='label' else ''
    return (f'({kind} "{net}"{shape}(at {xy(x,y)} {0 if right else 180})' +
            eff(size,'left' if right else 'right')+f'(uuid "{uid(k)}"))')


@dataclass
class Item:
    ref: str
    value: str
    mpn: str
    package: str
    role: str
    pin: list
    source: str = ''
    dnp: bool = False
    kind: str = 'BUY'
    count: int = 1
    layout: str = ''


class Sheet:
    def __init__(self, proj, name, parent, title, rev, paper='A2', ports=(), globals_=()):
        self.proj = proj
        self.name = name
        self.cwd = parent
        self.lib, self.out, self.items = {}, [], {}
        self.ports = set(ports)
        self.globals = set(globals_)
        self.head = (f'(kicad_sch(version 20250114)(generator "eeschema")(uuid "{uid(name)}")(paper "{paper}")'
                     f'(title_block(title "{title}")(rev "{rev}")(company "Modular UPS")'
                     '(comment 1 "HOLD    /    0 J    /    Design review only"))')

    def text(self,x,y,s,size=1.84,em=False,color='25 48 76'):
        assert '"' not in s
        e = eff(size,'left',em,color)
        key = uid(self.name+'-text-'+xy(x,y))
        self.out.append(f'(text "{s}"(exclude_from_sim no)(at {xy(x,y)} 0){e}(uuid "{key}"))')

    def band(self,x,y,length,s):
        self.text(x,y,s,2.55,True,'11 99 104')
        k = uid(self.name+'-rule-'+xy(x,y))
        self.out.append(f'(polyline(pts(xy {xy(x,y+4)})(xy {xy(x+length,y+4)}))'
                        f'(stroke(width 0.4)(type default)(color 11 99 104 1))(fill(type none))(uuid "{k}"))')

    def part(self,x,y,item,width=14):
        x, y = 1.27*round(x/1.27), 1.27*round(y/1.27)
        r = item.ref
        assert r not in self.items
        self.items[r] = item
        prefix = re.match('[A-Z]+',r)[0]
        key = ('OV1_' if self.name=='HeadOV' else 'IO1_')+r
        simple = item.layout in ('R','C','NO','NC','F','D','JMP')
        length = 3.81
        pins = item.pin
        side = (len(pins)+1)//2
        sym = []
        h = 1.27 if simple else 2.54*side
        w = 3.81 if simple else 1.27*round(width/1.27)
        ht = h+2.8
        def line(*points):
            coords = ''.join('(xy '+xy(*p)+')' for p in points)
            return '(polyline(pts'+coords+')(stroke(width 0.35)(type default))(fill(type none)))'
        body = f'(rectangle(start {xy(-w,h)})(end {xy(w,-h)})(stroke(width 0.25)(type default))(fill(type background)))'
        typ = item.layout
        if typ == 'C':
            body = line((-w,0),(-1,0))+line((1,0),(w,0))+line((-1,-2),(-1,2))+line((1,-2),(1,2))
        if typ in ('NO','NC','JMP'):
            body = line((-w,0),(-2.54,0),(2.54,0 if typ=='NC' else 2.54))+line((2.54,0),(w,0))
        if typ == 'F':
            body += line((-w,0),(w,0))
        if typ == 'D':  # Cathode, anode
            body = (line((-w,0),(-2,0))+line((w,0),(2,0))+line((-2,0),(2,-2),(2,2),(-2,0))
                    +line((-2,2),(-2,-2)))
        if typ == 'ISO':
            for k in range(-int(h/3),int(h/3)+1):
                body += line((0,3*k-0.75),(0,3*k+0.75))
        bom = 'no' if item.kind in ('PORT','ALIAS') else 'yes'
        header = ('(pin_names '+('(hide yes)' if simple else '(offset 0.65)')+')'
                  +('(pin_numbers(hide yes))' if simple else '')+
                  f'(exclude_from_sim no)(in_bom {bom})(on_board no)')
        def fields(x0,y0,sgn):
            return (prop('Reference',r if sgn<0 else prefix,x0,y0+sgn*ht,1.48,True)+
                    prop('Value',item.value,x0,y0-sgn*ht,1.33)+
                    ''.join(prop(a,b,x0,y0,hide=True) for a,b in (
                        ('Footprint',''),('Datasheet',item.source),('MPN',item.mpn),
                        ('Package',item.package),('Role',item.role),('Status','DNP' if item.dnp else 'HOLD'))))
        symbol = (f'(symbol(lib_id "{self.proj}:{key}")(at {xy(x,y)} 0)(unit 1)'
                  f'(exclude_from_sim no)(in_bom {bom})(on_board no)(dnp {"yes" if item.dnp else "no"})'
                  f'(uuid "{uid(self.name+r)}")'+fields(x,y,-1))
        for i,(number,pname,net,kind) in enumerate(pins):
            right = i >= side
            pos = len(pins)-1-i if right else i
            sy = 0 if simple else 2.54*(side-1)-5.08*pos
            sx = (w+length)*(1 if right else -1)
            sym.append(f'(pin {kind} line(at {xy(sx,sy)} {180 if right else 0})(length {num(length)})'
                       f'(name "{pname}"{eff(1.24)})(number "{number}"{eff(1.12)}))')
            p = self.name+'-'+r+'-'+number
            symbol += f'(pin "{number}"(uuid "{uid(p)}"))'
            u,v = x+sx,y-sy
            if net == '-':
                self.out.append(f'(no_connect(at {xy(u,v)})(uuid "{uid(p+"nc")}"))')
                continue
            end = u+(2.54 if right else -2.54)
            self.out.append(segment(u,v,end,v,p+'wire'))
            access = 'label'
            if net in self.ports:
                self.ports.remove(net)
                access = 'hierarchical_label'
            if net in self.globals:
                access = 'global_label'
            self.out.append(label(net,end,v,right,p+'net',access))
        symbol += f'(instances(project "{self.proj}"(path "{self.cwd}"(reference "{r}")(unit 1)))))'
        self.out.append(symbol)
        self.lib[key] = (header+fields(0,0,1)+f'(symbol "{key}_0_1"{body})'
                         + f'(symbol "{key}_1_1"' + ''.join(sym)+'))')

    def schematic(self,root=False):
        assert not self.ports,self.ports
        libs = [f'(symbol "{self.proj}:{key}"'+val for key,val in self.lib.items()]
        end = '(sheet_instances(path "/"(page "1")))' if root else ''
        return '\n'.join([self.head,'(lib_symbols',*libs,')',*self.out,end+'(embedded_fonts no))'])+'\n'

    def library(self):
        return ''.join(f'(symbol "{key}"'+val+'\n' for key,val in self.lib.items())


def pins(names, nets, inputs=(), outputs=(), ids=()):
    names = names.split() if isinstance(names,str) else list(names)
    nets = nets.split() if isinstance(nets,str) else list(nets)
    numbers = [str(j+1) for j in range(len(nets))] if not ids else list(map(str,ids))
    assert len(names)==len(nets)==len(numbers), (names,nets,numbers)
    return [(num,name,net,'input' if j+1 in inputs else 'output' if j+1 in outputs else 'passive')
            for j,(num,name,net) in enumerate(zip(numbers,names,nets))]
