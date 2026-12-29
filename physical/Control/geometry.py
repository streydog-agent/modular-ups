"""Measurements on the reload of actual board geometry, in local mm."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
import math
from pathlib import Path
import sys

from substrate import F,B,I,k,point,as_mm


def shapes(pcb):
    """Outer mask apertures, expressed as rounded rectangles."""
    pads=[]
    for fp in pcb.GetFootprints():
        for pad in fp.Pads():
            layers=[l for l in (k.F_Mask,k.B_Mask) if pad.IsOnLayer(l)]
            if not layers:
                continue
            mask=max(pad.GetSolderMaskExpansion(l) for l in layers)/1e6
            x,y=point(pad.GetPosition())
            w,h=as_mm(pad.GetSize())
            if round(pad.GetOrientationDegrees()/90)%2:
                w,h=h,w
            r=0
            if pad.GetShape()==k.PAD_SHAPE_ROUNDRECT:
                r=pad.GetRoundRectCornerRadius()/1e6
            if pad.GetShape() in (k.PAD_SHAPE_CIRCLE,k.PAD_SHAPE_OVAL):
                r=min(w,h)/2
            x0,y0=w/2+mask,h/2+mask
            r=min(x0,y0,max(0,r+mask))
            pads.append((fp.GetReference()+'.'+pad.GetNumber(),x,y,x0-r,y0-r,r))
    return pads


def mask_gaps(pcb):
    """Minimum annulus-to-opening gap for every via including on its own net."""
    pads=shapes(pcb)
    result=[]
    for v in pcb.GetTracks():
        if not isinstance(v,k.PCB_VIA):
            continue
        x,y=point(v.GetPosition())
        rv=v.GetWidth(F)/2e6
        d,ref=min((math.hypot(max(0,abs(x-u)-a),max(0,abs(y-t)-b))-r-rv,ref)
                  for ref,u,t,a,b,r in pads)
        result.append((round(d,6),ref,v.GetNetname(),(x,y),v.GetDrillValue()/1e6))
    return sorted(result)


if __name__=='__main__':
    pcb=k.LoadBoard(str(Path(sys.argv[1]).resolve()))
    q=mask_gaps(pcb)
    print(len(q),'vias, minimum annulus to mask aperture',q[0][0],'mm')
    for row in q:
        if row[0]<.15:
            print(*row)
