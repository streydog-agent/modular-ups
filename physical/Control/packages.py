"""Build board-local copies. Only STEP and silkscreen are board-specific."""
from pathlib import Path
import json
import re
import sys
from substrate import as_mm, k, stock_file, HERE, CIRCUIT, MOUNT
from assembly import allowance


def items(text):
    """Yield top-level S-expressions with original spelling and punctuation."""
    depth=0
    for m in re.finditer(r'"(?:\\.|[^"\\])*"|[()]',text):
        if m[0]=='(':
            if depth==1:
                a=m.start()
            depth+=1
        if m[0]==')':
            depth-=1
            if depth==1:
                yield text[a:m.end()]
    assert depth==0


def local(raw,step):
    data=[s for s in items(raw) if not (s.startswith('(model ') or
          (s.startswith('(fp_') and re.search(r'\(layer\s+"[FB]\.SilkS"\)',s)))]
    if step:
        f=chr(36)+'{KIPRJMOD}/Shapes/'+step+'.step'
        data.append(f'(model "{f}" (offset (xyz 0 0 0))(scale (xyz 1 1 1))(rotate (xyz 0 0 0)))')
    head=raw[:raw.index(data[0])].rstrip()
    final=head+'\n  '+'\n  '.join(data)+'\n)\n'
    original=lambda text:[s for s in items(text) if s.startswith('(pad ')]
    assert original(raw)==original(final) and original(raw)
    return final


def measure(lid,ref):
    lib,name=lid.split(':')
    f=k.FootprintLoad(str(stock_file(lid).parent),name)
    body=[g.GetBoundingBox() for g in f.GraphicalItems()
          if g.GetLayer()==k.F_Fab and isinstance(g,k.PCB_SHAPE)]
    x,y,u,v=min(g.GetX() for g in body),min(g.GetY() for g in body),\
            max(g.GetRight() for g in body),max(g.GetBottom() for g in body)
    pins=[]
    for pad in f.Pads():
        if pad.GetNumber():
            w,h=as_mm(pad.GetSize())
            if round(pad.GetOrientationDegrees()/90)%2:
                w,h=h,w
            a,b=as_mm(pad.GetPosition())
            pins.append((int(pad.GetNumber()),a,-b,w,h))
    return {'name':name,'lib':lib,'ref':ref,'allow':allowance(ref,lid,'FIT')[0],
            'fab':[d/1e6 for d in (x,y,u,v)],'pins':sorted(pins)}


def prepare(folder,*,write=False,models=True,measurements=False):
    folder=Path(folder)
    by_land={x['Footprint']:ref for ref,x in CIRCUIT.items() if x['Population']=='FIT'}
    result=[]
    for lid in sorted({MOUNT}|{r['Footprint'] for r in CIRCUIT.values()}):
        lib,name=lid.split(':')
        step=name if lid in by_land and models else None
        if lid in by_land and measurements:
            result.append(measure(lid,by_land[lid]))
        raw=stock_file(lid).read_text()
        target=folder/(lib+'.pretty')/(name+'.kicad_mod')
        data=local(raw,step)
        if write:
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(data)
        if not measurements:
            assert data==target.read_text(),target
            if step:
                assert (folder/'Shapes'/(name+'.step')).is_file(),name
    return result


if __name__=='__main__':
    measured='--measure' in sys.argv
    specs=prepare(HERE,write='--write' in sys.argv,measurements=measured)
    if measured:
        print(json.dumps(specs))
