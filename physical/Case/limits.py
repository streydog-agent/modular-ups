"""Reproducible simultaneous tolerance, installation and closure screens."""
from math import atan,pi,tan,sin,sqrt,radians,cos,ceil,prod
from tempfile import TemporaryDirectory
from pathlib import Path
from datum import HERE,L,D,H,SHELF,TRAY,METAL,rows,csv,sys
from pan import ROOT
from mass import TOTAL
from locks import WALL_BORE,HEAD,MOUTH,RELEASE,AXIS_Z,SEAT_Z
from spines import BEAM_Z

# All entries are total growth per span, in mm, after pressure setup.
BUDGET={
    'Form and trim':(.55,.55,.65),
    'Assembly and joints':(.35,.35,.25),
    'Doubler bond':(0.,0.,.12),
    'Thermal':(.65,.55,.20),
    'Wall or floor bow':(.90,1.,.50),
    'Lid outward':(0.,0.,.65),
    'Finish and projections':(.15,.15,.15),
    'Set and wear':(.20,.20,.28),
    'Measurement reserve':(.20,.20,.20),
}


def dimensions(path):
    base=L,D,H-ROOT
    reserve=tuple(sum(z) for z in zip(*BUDGET.values()))
    assert all(abs(a-3.)<1.e-6 for a in reserve)
    maximum=tuple(x+round(y,3) for x,y in zip(base,reserve))
    for old,thermal in zip(base,BUDGET['Thermal']):
        assert old*24.e-6*60.<thermal
    assert prod(maximum)<20.e6 and prod((427.,358.,131.))>20.e6
    with (path/'Outside.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['Condition','X_mm','Y_mm','Z_mm','X_in','Y_in','Z_in','Envelope_L'])
        for tag,a in (('Nominal',base),*BUDGET.items(),('Maximum',maximum),('Rejected',(427.,358.,131.))):
            writer.writerow([tag,*a,*[round(x/25.4,6) for x in a],round(prod(a)/1.e6,7) if min(a)>10. else ''])
    print('External maximum mm',maximum,'volume L',round(prod(maximum)/1.e6,7))
    print('Available Z at 20 L',20.e6/maximum[0]/maximum[1]-maximum[2])


def lid_motion():
    # Navier solution for uniform self weight on an unperforated, simply
    # supported cover. Real windows and edge restraint still require test.
    rigidity=68000.*METAL**3/(12.*(1.-.33**2))
    load=2.70e-6*9.81*METAL
    sag=16.*load/pi**6/rigidity*sum(sin(pi*m/2)*sin(pi*n/2)/(m*n*((m/L)**2+(n/D)**2)**2)
                            for m in range(1,65,2) for n in range(1,65,2))
    assert sag*2.<BUDGET['Lid outward'][2]
    # Additional rise at closure comes from loaded rail bias, lead seats
    # and the cover itself. Reject simultaneous excursion through either.
    gap=H-METAL-max(BEAM_Z,TRAY+30.75)
    residual=gap-.75-.65-.30
    print('Cover uncut self-weight',round(sag,4),'mm/g. Top running margin',round(residual,4))
    assert residual>.1
    assert SHELF-88.70-.35-.30>.5


def fasteners():
    reg=rows(HERE/'Compliance.csv')
    trial,=[r for r in reg if r['Member']=='Tray' and r['Grid_mm']=='8.0'
              and float(r['Composite'])==.75 and float(r['Mass_kg'])==TOTAL and r['Lift_g']=='2.0']
    measured=float(trial['PeakReaction_N'])
    rise=float(trial['Max_mm'])
    assert rise<.75
    F=150.  # Screen one local carrier screw at the rounded design load.
    assert measured<F
    angle=(HEAD-MOUTH)/2./1.10
    d=4.675
    de=3.30
    mu=.20
    ramp=F*(angle+mu)/(1.-mu*angle)
    thread=d/2.*tan(atan(.5/(d*pi))+atan(mu/cos(radians(30.))))
    # Thread plus maximum transient friction at conical head.
    contact=F*sqrt(1.+angle**2)/(1.-mu*angle)
    torque=ramp*thread+mu*contact*HEAD/2.
    normal=32.*F*8.35/(pi*de**3)+4.*ramp/(pi*de**2)
    shear=16.*torque/(pi*de**3)
    stress=1.5*sqrt(normal**2+3.*shear**2)
    pressure=F/(HEAD*(1.2-.35))
    print('Lock reaction, thread thrust, bore bearing MPa',*[round(x,3) for x in (measured,ramp,pressure)])
    print('Nm, finger N at 27 mm, neck MPa',*[round(x,3) for x in (torque/1000.,torque/27.,stress)])
    assert stress<725.
    # At bias an otherwise flat body sits above zero by the two free
    # recovery increments. The pilot taper captures a positive offset.
    fit=rows(HERE/'BearingFit.csv')
    both=[max(float(r['ShimPlusRecovery_mm']) for r in fit
              if (r['Ref'].startswith(('OEM','Dock')) or '_Top' in r['Ref'])==upper)
          for upper in (False,True)]
    pilot=(WALL_BORE-MOUTH)/2.-(AXIS_Z-SEAT_Z)
    mismatch=sum(both)+2.*.04+.10-pilot
    travel=RELEASE/.50
    print('Pilot lift, initial extra press mm, turns',round(pilot,3),round(mismatch,4),travel)
    assert mismatch<.11
    load=TOTAL*9.81
    for force,width in ((load,50.),(2.*load,25.)):
        value=6.*force*13.5/(width*3.**2)
        print('Hand N, contact width, root stress MPa',*[round(x,2) for x in (force,width,value)])
    assert 6.*load*13.5/(50.*3.**2)<55.<6.*2.*load*13.5/(25.*3.**2)


if __name__=='__main__':
    if '--write' in sys.argv:
        dimensions(HERE)
    else:
        with TemporaryDirectory() as d:
            dimensions(Path(d))
            assert (Path(d)/'Outside.csv').read_bytes()==(HERE/'Outside.csv').read_bytes()
    lid_motion()
    fasteners()
