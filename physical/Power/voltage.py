"""Symmetric voltage monitor cells. Via-free local feedback, short bypasses."""
from board import *


def install(d):
    # Keep all four amplifier input and feedback layouts identical.
    # The last cell rotates 180 degrees with the sign of its force port.
    for k in range(4):
        u=f'U{310+k}'
        x,y=xy(d.f[u].GetPosition())
        sign=-1 if k==3 else 1

        def p(a,b):
            return round(x+sign*a,5), round(y+sign*b,5)

        def line(net,w,*points):
            d.track(net,B,w,*(p(*q) for q in points))

        def via(a,b):
            d.via('PGND',*p(a,b))

        line(f'MID_{k}',.24,(-1.2,-6.2875),(-1.2,-4.6125))
        for a in (-3.15,-1.2):
            line(f'DIV_{k}',.22,(a,-2.8),(a,-.95))
        line(f'DIV_{k}',.22,(-3.28,-.95),(-1.1,-.95))
        line(f'BUF_{k}',.22,(1.30,-.95),(-.60,.95),(-.60,3.3))
        line('V3V3',.35,(1.1375,.95),(3.65,.95))
        if k==1:
            # Keep clear of the directly opposing U415 output and sense vias.
            via(-6.,-2.15)
            line('PGND',.28,(-4.8,-2.8),(-4.8,-.95))
            line('PGND',.28,(-4.8,-2.15),(-6.,-2.15))
            line('PGND',.28,(-1.1375,0),(-3.85,0),(-4.8,-.95))
        else:
            via(-4.8,.2)
            line('PGND',.28,(-4.8,-2.8),(-4.8,.2))
            line('PGND',.28,(-4.8,.2),(-1.1375,.2))
        if k==3:
            via(4.9,-2.25)
            line('PGND',.32,(3.65,-.60),(4.9,-1.85),(4.9,-2.25))
        else:
            via(4.9,-.6)
            line('PGND',.32,(3.65,-.60),(4.9,-.6))
    # Orthogonal approach at the paired wire row.
    d.track('V3V3',F,.36,'J7809.1','C305.1')
    d.track('MR_OK',F,.24,'J583.1','R5812.1')
