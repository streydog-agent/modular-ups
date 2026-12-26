"""Finished dimensions, cut-length reach and arithmetic worst-corner gauges."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'compact-kit'))
from model import *
def test_case():
    dims=[float(rows(D/'PackedAudit.csv')[0][k]) for k in ('width','depth','height')]
    result=[]
    def record(title,extra,context):
        lengths=[a+b for a,b in zip(dims,extra)]
        volume=math.prod(lengths)*1e-6
        result.append([title,*lengths,round(volume,9),round(20-volume,9),'under' if volume<20 else 'reject',context,'HOLD'])
    record('Nominal CAD',[0]*3,'K01 represented scope only')
    record('Loaded gauge',[.6]*3,'matched set, all labels and deflection included')
    record('Additional 0.10',[.7]*3,'instrument or creep sensitivity')
    record('Additional 0.15',[.75]*3,'instrument or creep sensitivity')
    build=[('X','outer rail width after finish',1,.10),('X','registration overhang each edge',2,.10),
           ('X','shell bow each end',2,.25),('Y','tub depth',1,.10),('Y','clip thickness each end',2,.10),
           ('Y','clip stack and bow each end',2,.30),('Z','floor tub lip lid rib',5,.10),
           ('Z','seal seated high',1,.15),('Z','bed residual error',5,.03),
           ('Z','roof bow',1,.35),('Z','bottom bow',1,.20)]
    write(T/'CaseBudget.csv','axis feature count adverse_mm subtotal_mm status',
          [[a,f,q,v,round(q*v,5),'HOLD'] for a,f,q,v in build])
    deviation=[round(sum(q*v for a,_,q,v in build if a==axis),5) for axis in 'XYZ']
    assert deviation==[.8,.9,1.35]
    record('Independent outer stack',deviation,'K01 loose arithmetic stack')

    for name,key in [('Mixed','Interleave'),('Shelf','Alternates')]:
        v=rows(T/(key+'.csv'))[-1]
        inc=int(v['extra_height']) if key=='Interleave' else int(v['clear_z'])+7
        record(name+' nominal',[0,0,inc],'guarded storage study')
        record(name+' loaded',[.6,.6,.6+inc],'guarded storage study')
    assert result[1][6]=='under' and result[3][6]=='reject'
    write(T/'Case.csv','configuration width depth height litres margin_L screen basis status',result)

def stacks():
    findings=[]
    def stage(feature,gap,err,unit,detail):
        findings.append([feature,round(gap,5),round(err,5),round(gap-err,5),unit,
                         'positive' if gap-err>1e-5 else 'reject',detail,'HOLD'])
    for row in rows(R/'studies/dock-datums/Stacks.csv'):
        stage(row['check'],float(row['available']),float(row['demand']),row['units'],'DM-01 / M01')
    for name,g,t,detail in [('A-guard lock to tub',1.5,1.25,'0.30 socket + 0.45 chain + 0.15 end + 0.15 tub + 0.20 flex'),
        ('Tail lid to tub',3,1.55,'0.30 socket + 3 x 0.30 pitch + 0.15 cap + 0.20 flex'),
        ('J101 shield to tub',2,1.10,'0.30 socket + 0.25 body + 0.10 guard + 0.15 tub + 0.30 flex'),
        ('Head sliding shutter to source projection',1.5,1.50,'0.25 wall + 0.15 face + 0.10 guard + 2 x 0.30 sockets + 0.40 flex, bounding planes'),
        ('S21 rear to J7401 edge',1.7,.55,'0.25 body + 0.15 seat + 0.15 solder'),
        ('Source or head foot in pocket',.3,.35,'0.075 foot + 0.05 wall + 0.10 location + 0.125 set drift'),
        ('Selected foot and pocket',.3,.2,'match gauge 0.05 foot + 0.05 inner + 0.10 registration'),
        ('C14 ledge under tray',6,.75,'0.25 guide play + 0.20 edge + 0.30 displacement'),
        ('Module top to tray',2,1.6,'0.50 free span + 0.20 seating + 0.30 assembly + 0.60 sag'),
        ('Inverter shield to rim',.5,.90,'0.25 radial + 0.20 location + 0.10 shield + 0.20 transient + 0.15 rotation'),
        ('Inverter foot in socket',.25,.2,'0.075 foot + 0.025 bore + 0.10 location'),
        ('A02 screw to opposite face',.5,.45,'0.15 screw + 0.10 plate + 0.10 flange + 0.10 bridge'),
        ('A02 engaged vs one diameter trial',3.5,4.45,'4.0 trial engagement + 0.45 high stack. No thread approval'),
        ('A04 clearance radial',.35,.175,'0.025 hole + 0.10 tool axis + 0.05 placement'),
        ('Case guide clearance',.25,.35,'0.10 guide + 0.10 wall + 0.15 bow'),
        ('Harness shelf per side',.5,.35,'0.10 wall + 0.10 profile + 0.15 bow'),
        ('Lid over inverter',4,1.5,'0.50 carrier + 0.20 locator + 0.20 lid + 0.60 bow'),
        ('Packed coil self clearance',.748855,.45,'0.15 OD + 0.30 mutual displacement'),
        ('Packed opposite cable proximity',2.120757,.45,'0.15 OD + 0.30 mutual displacement'),
        ('Grip brake at 19 deg',.872319,.70,'0.10 profile each + 0.30 pivot + 0.20 elastic'),
        ('Open throat to 25 mm post at 19 deg',1.157656,.9,'0.25 fit + 0.30 pivot + 0.20 sheath + 0.15 centring'),
        ('Hinge flex take-up',0,6.474451,'No qualified slack loop or keeper clearance'),
        ('Control and driver tab finish',.05,.016,'two max 8 micron outward films against a 50 micron finish budget. No dielectric credit')]:
        stage(name,g,t,'mm',detail)
    for i,(low,high) in enumerate(((124,153.95),(154.75,184.45),(185.25,219)),1):
        p=[r for r in rows(D/'Packed.csv') if r['unit']=='Harness'+str(i)]
        lo=min(float(r['z0']) for r in p);hi=max(float(r['z1']) for r in p)
        stage('H01-'+str(i)+' lower',lo-low,.7,'mm','0.075 radius + 0.15 route + 0.475 vertical build')
        stage('H01-'+str(i)+' upper',high-hi,.7,'mm','0.075 radius + 0.15 route + 0.475 vertical build')
    for f,lo,hi,emin,emax in [('D17',100*(1-2.12/2.47),100*(1-1.84/2.63),15,30),
        ('S20 or H20',100*(1-.47/.57),100*(1-.43/.63),15,30),
        ('L01',100*(1-2.15/2.55),100*(1-1.85/2.65),15,30),
        ('S26',100*(1-1.1/1.22),100*(1-.9/1.32),15,30)]:
        stage(f+' low squeeze',lo,emin,'percentage points','unqualified trial range, 15 to 30 percent')
        stage(f+' upper squeeze',emax,hi,'percentage points','unqualified trial range, 15 to 30 percent')
    for x in rows(T/'Corner.csv'):
        if x['test'] in ('cover A','head shield to station','tail plate','inverter guard'):
            name={'cover A':'A-guard lock to tub','head shield to station':'Head sliding shutter to source projection',
                  'tail plate':'Tail lid to tub','inverter guard':'Inverter shield to rim'}[x['test']]
            assert float(x['seated_gap_mm'])==next(f[1] for f in findings if f[0]==name)
    write(T/'Stacks.csv','feature available demand margin unit screen basis release',findings)
def reach():
    # Jacket length at each actual cut tolerance. No post force or access assumed.
    loom={p['ID']:p for p in rows(R/'manufacturing/harnesses/Cuts.csv') if p['ID'].startswith('LOOM-')}
    data=[]
    for i in range(6):
        pole='N' if i%2 else 'P';sign=1 if pole=='N' else -1
        line=loom['LOOM-'+pole];tol=float(line['Tolerance_mm'])
        shift=97+(i-2.5)*5;u=186+(i-2.5)*98
        port=V(43+86*(i//2)+8*sign,-34,50)
        offset=App.Rotation(harness.Z,shift).multVec(V(114 if sign==1 else 131,22*sign,0))
        ref=sum(e.Length for e in harness._stored(sign,0))
        assert abs(ref-float(line['Target_mm']))<.001
        for delta in (-tol,0,tol):
            lo=380.;hi=730.;target=ref+delta
            for j in range(30):
                y=(lo+hi)/2
                tip=V(u,-y,11)
                wires=harness._bench(tip+offset,shift,port)
                length=sum(e.Length for e in wires)
                if length<target:lo=y
                else:hi=y
            assert abs(length-target)<1e-5
            radius=harness._min_r(wires);axis=float(line['R_axis_mm'])
            data.append(['H01-'+str(1+i//2),pole,delta,round(length,5),shift,u,round(-y,4),round(radius,4),
                         round(radius-axis,4),'HOLD'])
    write(T/'Reach.csv','loom pole delta_mm axis_mm yaw_deg jaw_x jaw_y radius_mm margin_mm status',data)
if __name__=='__main__':
    test_case();stacks();reach()
    import packing_check
    packing_check.OUT=T
    packing_check.swept();packing_check.travel()
