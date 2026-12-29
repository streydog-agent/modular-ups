"""Sensitivity cases at the DC input and the two shared factory receptacles."""
from math import sqrt
from schedule import csvfile


def table(title,rows):
    return csvfile(title+",Decision", [[f"{v:.6f}" for v in vs]+["HOLD"] for vs in rows])


def run():
    ac=[]
    for v in (116.4,120.,123.6):
        # AC boundary at the appliance. No downstream kit wiring. Test
        # sharing, poor aggregate power factor and two full-nameplate loads.
        for a,b,pf in ((450,0,1),(225,225,1),(225,225,.8),(450,450,1)):
            watts=a+b
            va=watts/pf
            ac.append([v,a,b,pf,watts,va,va/v,450-watts])
    assert ac[4][6]==ac[5][6]==3.75 and ac[6][5:7]==[562.5,4.6875]
    assert ac[7][-1]==-450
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
        "Outlet.csv":table("Factory_V,Socket_A_W,Socket_B_W,Combined_PF,Combined_W,Combined_VA,Combined_rms_A,Nameplate_minus_load_W",ac),
        "Input.csv":table("DC_V,Efficiency,Average_A,Full_2f_rms_A,Full_2f_peak_A,Trial_A,Trial_minus_rms_A",dc),
    }
