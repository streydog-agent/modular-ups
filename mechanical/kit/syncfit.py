"""L3.2 allocations in mating coordinates (mm). Spring array shown compressed.
Stroke, force, creepage, IP and terminal bending require independent proof.
"""
from base import Part,V
NAMES=('CLK5_ISO','CLK_A','CLK_B','CLK_R_ISO')
def port(a,g,x,ref,side,cover=False):
    # +1 for A and tail, -1 for B and head. Shared assembly axes.
    def start(d,w):return x+d if side>0 else x-d-w
    if cover:
        a.box(g,'Clock | insulating blank','dark',start(.08,3.92),17,31,3.92,15,19,.55)
        return
    a.box(g,ref+' | isolated clock cassette','blue',start(.52,3.48),17,31,3.48,15,19,.45)
    outer=Part.makeBox(.5,15,19,V(start(.02,.5),17,31))
    inner=Part.makeBox(.9,12.4,16.4,V(start(.02,.5)-.2,18.3,32.3))
    a.add(g,ref+' | independent seal allowance','ink',outer.cut(inner))
    for k,net in enumerate(NAMES):
        if ref=='J1803' and k in (0,3):continue
        a.cyl(g,ref+'.'+str(k+1)+' | '+net,'gold',start(0,.52),24.5,34.5+k*4,1.15,.52,'x')
