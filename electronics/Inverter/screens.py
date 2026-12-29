"""Conditional input ripple and protected outlet loss, not measured device limits."""
from math import sqrt
from schedule import csvfile


def table(title,rows):
    return csvfile(title+",Decision", [[f"{v:.6f}" for v in vs]+["HOLD"] for vs in rows])


def run():
    ac=[]
    for v in (116.4,120.,123.6):
        for cord in (0.,.030,.060):
            # ABB 4 W at 6 A as equivalent resistance plus both wire legs.
            r=4/36+cord
            current=450/v
            protected=(v-current*r)*current
            needed=v*(v-sqrt(v**2-4*r*450))/(2*r)
            ac.append([v,cord,r,current,protected,needed,450-protected])
    assert abs(ac[0][4]-448.339356)<.00001 and all(row[4]<450<row[5] for row in ac)
    dc=[]
    for v in (45.,48.,50.):
        for efficiency in (.91,.85):
            # Compare a flat input with full 2f transfer at unity power factor.
            mean=450/efficiency/v
            rms=mean*sqrt(1.5)
            peak=2*mean
            link_screen=20*.75*.9
            dc.append([v,efficiency,mean,rms,peak,link_screen,link_screen-rms])
    assert dc[1][-1]<0 and dc[-2][-1]>0
    return {
        "Outlet.csv":table("Source_V,Cord_ohm,Series_ohm,OEM_A,Outlet_from_450_W,OEM_for_450_W,Loss_W",ac),
        "Input.csv":table("DC_V,Efficiency,Average_A,Full_2f_rms_A,Full_2f_peak_A,Trial_A,Trial_minus_rms_A",dc),
    }
