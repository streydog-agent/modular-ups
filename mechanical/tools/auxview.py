"""Loose horizontal comparison of the three allocation studies at one scale."""
import sys
from pathlib import Path
from assemble import D,App,V,Piece,bounds,apply,write,export,verify,build
from auxiliary import TEE,FAN,HEAD,head,tee,fan

def review():
    stock=[]
    tee(stock)
    fan(stock)
    head(stock)
    # Rigid transforms only. The head turns onto its back. The roof
    # insert turns over to expose the component side and its narrow leg.
    moves={
        TEE:App.Placement(V(-37.5,-8.5,-19.5),App.Rotation()),
        FAN:App.Placement(V(10,9,81),App.Rotation(V(1,1,0),180)),
        HEAD:App.Placement(V(-9,-112,-55.25),App.Rotation(V(0,1,0),90))}
    return [Piece(p.family,p.title,p.key,p.title,p.color,apply(p.shape,moves[p.family]),p.part)
            for p in stock]

def run(mode,temp):
    if mode in ('build','mesh'):
        parts=review()
        if mode=='build':
            info=[[p.unit,p.family,p.key,p.title,p.part,*bounds(p.shape),len(p.shape.Solids),
                   round(p.shape.Volume,6),p.color,'HOLD'] for p in parts]
            write(D/'Auxiliary.csv','unit deck key title item x0 y0 z0 x1 y1 z1 solids volume_mm3 rgb release',info)
            export('Auxiliary',parts)
        build.mesh('Auxiliary',parts,Path(temp))
    else:
        assert mode in ('record','verify')
        verify('Auxiliary',regenerate=mode=='record')

if __name__=='__main__':run(*sys.argv[1:])
