"""Intermediate indexed triangles for lighting studies. STEP stays authoritative."""
from datum import *
from sources import files,imported,targets,digest
from collections import defaultdict
import struct,json


def shell(file,model):
    with open(file,'wb') as f:
        for key,obj in model.items.items():
            if obj.role=='hide' or obj.role=='inside':
                continue
            vs,faces=obj.shape.tessellate(.08)
            f.write((json.dumps([obj.ref,obj.part,obj.color,obj.material,len(vs),len(faces)])+'\n').encode())
            f.write(b''.join(struct.pack('<3f',*v) for v in vs))
            f.write(b''.join(struct.pack('<3I',*v) for v in faces))


def register(path):
    path.mkdir(exist_ok=True,parents=True)
    for name,p in files().items():
        key=path/(name+'.source')
        src=digest(p)
        if name in ('Power','Control') and (STATION/(name+'Colours.csv')).exists():
            src+=' '+digest(STATION/(name+'Colours.csv'))
        if p.suffix=='.gz':
            src+=' '+digest(p.parent/('Parts.csv' if name=='Harness' else p.parent.parent.name+'Parts.csv'))
        elif p.with_name('Parts.csv').is_file():
            src+=' '+digest(p.with_name('Parts.csv'))
        out=path/(name+'.tri')
        if key.exists() and key.read_text()==src and out.exists():
            continue
        shell(out,imported(name))
        key.write_text(src)
        print(name,out.stat().st_size,flush=True)
        imported.cache_clear()


def fixture(path,allrows):
    books={}
    for state,items in allrows.items():
        books[state]=[]
        for it,key,f,layer in items:
            books[state].append((it,key,numbers(f),layer))
    (path/'Views.json').write_text(json.dumps(books,indent=1))


if __name__=='__main__':
    path=Path(sys.argv[1])
    register(path)
    fixture(path,{state:targets(state) for state in ('Packed','Deployed')})
