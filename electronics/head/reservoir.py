"""Conditional #9 bank and brake volume option. No populated hardware change.

The bounded bays distinguish component projections, RFQs and unavailable
thermal or service paths. Switch and resistor changes require #14 and #60.
"""
from itertools import combinations,product
from math import pi, exp
from capture import read
from fit import HERE,coordinates,packed,intersects
from cards import layout
from compact import TOLL
from budget import VERIFY

H19,H20,H21=('MECH_Bank0'+str(i) for i in (19,20,21))


def layout_bank():
    d={}
    def add(k,v,role,x,y,z,w,h,t):
        assert k not in d
        d[k]=(host,v,role,coordinates((x,y,z,x+w,y+h,z+t)))
    # Main application needs a true holder and isolation at both ends.
    # The dimensions below are hard targets, not catalogue footprint claims.
    host=H19
    for j in range(6):
        add('F'+str(2111+j),'0314010.MXP','RFQ clips and isolation',-61.8,
            163.6+(j%3)*7.35,76.8+(j//3)*9.4,45,7.1,8.8)
        add('R'+str(2111+j),'RC0603FR-0710ML','permanent 10M across can',
            -70.2+j%2*3.9,164+j//2*6.,84.,3.2,1.8,1.3)
    add('R2104','RC0603FR-071ML','main 1M',-69,181.8,84.,3.2,1.8,1.3)
    # Mount the brake group above the fuses on individually insulated standoffs.
    host=H20
    for j in range(4):
        add('R'+str(5020+j),'5R6 sealed pulse RFQ','include insulation and ends',
            -71.,189+j*9,87.6,52.,8.4,7.5)
    for j in range(2):
        add('F'+str(5010+j),'RFQ','brake or sense DC fuse incl ends',-71,189+9*j,77.,45,8.5,9.)
    add('Bridge','RFQ','sensor laminate',-71.,207,80.8,61,18,1.2)
    add('Tab','RFQ','same laminate extension',-25.5,189,80.8,15.5,18,1.2)
    add('Q5010',TOLL,'TOLL switch instead of IPP023',-24.6,189.7,82,13.5,11.8,3.15)
    add('U5012','UCC27511DBVR','brake gate and clamp RFQ',-24.6,202.2,82,13,11,3)
    add('U90014','RFQ','actual brake proof',-41.,208.,82.,15,10,5.)
    add('U5010','REF5025EIDR','independent reference',-70.5,208.,82.,8,6,2.5)
    add('U5011','TLV3201AIDBVR','independent window',-61.5,208.,82.,5,5,2.)
    for j,part in enumerate(('92k','92k','10k','732k')):
        add('R'+str((5010,5011,5012,5018)[j]),part,'selected divider or feedback',
            -70.5+5.95*j,215.,82.,5.4,3.,1.7)
    for j,part in enumerate(('4R7','2R2','DNP','10k')):
        add('R'+str(5014+j),part,'R5016 remains OPEN',-25.+3.65*j,214.,82.,3.25,1.8,1.3)
    for j,part in enumerate(('100n','100n','1u','2u2','2u2')):
        add('C'+str(5011+j),part,'verify native bypass or B01',-70.5+4.9*j,220.,82.,4.3,2.55,1.85)
    add('Cutout','RFQ','independent thermal interruption',-40.5,219.,82.,22.,5,4.)
    # Store and bleed co-located, keep both isolated from SYS12 accessories.
    host=H21
    add('Board','RFQ','discharge laminate',-71.2,229.7,89.15,61.4,26.6,1.)
    for j in range(2):
        add('C'+str(92001+j),'EEU-FS1E122','1200 µF radial and bends',-71,230+j*12.5,77.,24.,11.3,11.3)
        add('R'+str(92001+j),'CRCW25127K50FKEG','7k5 local release',-23.,247.0+4.8*j,86.9,8,4.3,1.9)
    add('K2102','NC force and mirror RFQ','main sink ≥0.37 A',-46.,246.5,76.85,20.,10.,12.)
    add('R2103','LTO100F150R0FTE3','150 Ω plus lead bends',-45.5,229.6,80.,29.,16.5,5.7)
    add('Plate','RFQ','insulation and copper',-46.,229.6,77.,31.,16.5,3.)
    add('U90013','RFQ','drain and voltage proofs',-25.5,246.6,77.,15,10,5)
    for j in range(6):
        add('K'+str(2111+j),'AQY410EHAX','one NC drain only, no mirror',
            -71+(j%3)*9.4,230+(j//3)*13,90.15,9.1,12,5.25)
        for i in range(4):
            add('R'+str(2131+j)+'.'+str(i+1),'249R RFQ','2010 hot pulse, verify land',
                -42.+i*7.95,230.+j*4.3,90.15,7.5,3.9,2.)
    for k in range(6):
        add('LED'+str(k+1),'RFQ','isolated drive ballast near U90013',
            -25.2+4.4*(k%3),246.85+2.85*(k//3),84.,3.9,2.2,1.65)
    # Anything following the native BP must be assigned or explicitly
    # excluded as a boundary, screw or B01 deletion.
    prior=read(HERE.parent/'interfaces/Envelopes.csv')
    for r in prior:
        if r['Assembly'] not in ('Bank','Brake') or not int(r['Compact_qty']) or not float(r['Unit_box_cm3']):continue
        if r['Ref'] in ('R5013',*(f'C210{j}' for j in range(1,7))):continue
        assert r['Ref'] in d or r['Ref']+'.1' in d,r['Ref']
    return d


def positions():
    d=layout_bank()
    old=layout()[1]
    for (k,(*_,b)),(i,(*_,a)) in combinations(d.items(),2):
        assert not intersects(a,b),(k,i)
    for k,(host,part,desc,b) in sorted(d.items()):
        for j,(*_,a) in old.items():assert not intersects(a,b),(k,j)
        yield k,host,part,desc,*b,*packed(b)


def brake():
    # Kanthal A-1 sheet, 20°C nominal round wire. RFQ sealed noninductive
    # element. No calculated wire temperature is a permitted terminal limit.
    for diameter,working,margin in product((.45,.50,.55),(4,3,2),(1.,.9)):
        area=pi*diameter**2*.25
        length=5.6*area/1.45
        mass=7.10*area*length
        hottest=100*(1/.95)/(1/.95+(working-1)/1.05)
        need=hottest/(mass*margin*.46)
        amps=47.60/(5.6*1.05/working+.030)
        peak=52.5**2/(5.6*.95)
        yield (diameter,working,margin,length*1000,mass,1000*area*length,amps,peak,hottest,need,
               'adiabatic_only' if amps>=21.9 and need<=85. else 'refuse')
        # No strength claim. A real resistor includes ceramic core, sealed
        # enclosure, lead-outs, end insulation, retention, and fuse safety.


def drains():
    for n,lim,closed in product((4,3),(.98,1.02),(0.,50.)):
        r=n*249*lim+closed
        i=52.5/r
        v_end=52.5*exp(-59.98/(r*.009792))
        yield n,lim,closed,r,i,i*i*249*lim,i*i*closed,v_end,(
            'decay_only' if v_end<.4 and i<=.13 else 'refuse')


def fusing():
    for h,n,rms in product((1.,1.5),(5,6),(2.,4.,6.)):
        z=h*10.5
        yield n,h,rms,z/n,rms**2*z*.001,16.-z/n,52.5/(z*2.e-3)


def tables():
    yield 'BankTrial','ID Host Part Role X0 Y0 Z0 X1 Y1 Z1 PackX0 PackY0 PackZ0 PackX1 PackY1 PackZ1',positions()
    yield 'StopHeat','Wire_mm Live Effective L_mm Mass_g Wire_mm3 At47V6_A Peak_W Worst_J Rise_K Screen',brake()
    yield 'Drain','Live Ratio NC_ohm Sum_ohm Peak_A Per_W Switch_W V60 Screen',drains()
    yield 'BankFuse','Cans Hot RMS_A Parallel_mohm Per_W Left16_mohm TwoFuse_A',fusing()
