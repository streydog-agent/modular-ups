"""Group assembly sections and tessellate views for Blender."""
from collections import defaultdict
import json
import struct


def outline(boxes):
    return [round(max(b[k+3] for b in boxes)-min(b[k] for b in boxes),5) for k in (0,1,2)]
def records(name,parts):
    cards=defaultdict(list)
    for p in parts:cards[(p.unit,p.family)].append(p)
    return cards
def mesh(name,parts,path):
    # Intermediate triangles for the illustrations. Preserve unit and deck names.
    with open(path/(name+'.tri'),'wb') as f:
        for p in parts:
            v,tri=p.shape.tessellate(.08)
            f.write((json.dumps([p.unit,p.family,p.key,p.title,p.color,len(v),len(tri)])+'\n').encode())
            f.write(b''.join(struct.pack('fff',*xyz) for xyz in v))
            f.write(b''.join(struct.pack('III',*ix) for ix in tri))
