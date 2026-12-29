"""Loose lead clearance, assembled battery lock and tangents for packaging."""
from solid import *
from datums import HERE
import boot,shields,keeper
from io import StringIO
import sys


OUT=HERE/'Throat.csv'


def record():
    f=StringIO()
    table=csv.writer(f,lineterminator='\n')
    table.writerow(('Frame','Name','Use','X0','Y0','Z0','X1','Y1','Z1','TX','TY','TZ','Stroke','Note','State'))
    def row(frame,name,use,s,axis=O,stroke=0.,note=''):
        box=s if isinstance(s,tuple) else bounds(s)
        table.writerow((frame,name,use,*[round(q,7)+0. for q in (*box,*axis,stroke)],note,HOLD))
    lead=shields.plug()
    loose=shields.plug(keeper.RETRACTION)
    cap=shields.lead_cap()
    row('Plug','Plug','solid',lead.shape,note='As supplied in Plug.step.gz, both screw heads at bearing')
    row('Plug','LeadGuard','solid',cap.shape,note='Fit in transit. Same axes as Plug.')
    full=combine(lead.shape,loose.shape,cap.shape)
    row('Plug','Pouch','reserve',full,note='Both screw travel extremes and guard. Add cable and handling clearance.')
    s=bounds(full)
    assert (s[3]-s[0])<50.051 and (s[4]-s[1])<35.401 and (s[5]-s[2])<29.
    local=V(boot.U.z,0,boot.W.z)
    for i,y in enumerate(keeper.EDGE,1):
        keys=['BootLock'+str(i)+v for v in ('Screw','Tip')]
        shape=combine(*(lead.items[k].shape for k in keys))
        moved=combine(*(loose.items[k].shape for k in keys))
        calc=shift(shape,local*keeper.RETRACTION)
        assert max(abs(a-b) for a,b in zip(bounds(moved),bounds(calc)))<1.e-5
        row('Plug','BootLock'+str(i),'motion',combine(shape,moved),local,keeper.RETRACTION,
            'Tip and screw move together. Captive ring is fixed. Add handling clearance.')
        row('Station','Seat'+str(i),'motion',orient(shape,*boot.BASIS),Z,keeper.RETRACTION,
            'M2 captive seated, then unseat along +Z at X40.5 Y'+str(y))
    for i,(y,z) in enumerate(boot.BATTERY,1):
        start=V(-43.6,y,-.715)
        segment=cyl(6.80,start,-35.*X)
        row('Plug','JBAT1.'+str(i),'tangent',segment,-X,35.,
            'Diameter 6.80. Trial straight length for lift check. R42 minimum external bend.')
        row('Station','JBAT1.'+str(i),'tangent',orient(segment,*boot.BASIS),-boot.U,35.,
            'Trial installed clearance for external composite cable. See Boot.csv for centre and twist.')
    row('Station','Crown','solid',orient(lead.shape,*boot.BASIS),
        note='Mated, locks down. External wires excluded.')
    pull=orient(loose.shape,*boot.BASIS)
    out=shift(pull,-boot.DRAW*boot.U)
    row('Station','Unseat','motion',combine(pull,out),-boot.U,boot.DRAW,
        'Fixture draw 11.45 ±0.15 with locks and pawl clear. Lift at guide release for handling. Leads excluded.')
    row('Station','Lift','motion',combine(out,shift(out,25.*Z)),Z,25.,
        'After full unseat stroke. Excludes leads.')
    row('Station','InletGuard','solid',shields.station_cap().shape,
        note='Stowed. Release both short screws 2.65 before guard withdrawal.')
    row('Station','Throat','cut',(8.75,75.,85.10,62.50,103.20,86.30),
        note='Enclosing main hood cut, inside corner R0.70. Verify local return edges on Station.step.gz.')
    row('Station','Lock ears','cut',(24.40,70.95,85.10,43.85,107.25,86.30),
        note='Overlapping hand slot, inside corner R0.62.')
    row('Station','Release','cut',(67.60,85.8,85.10,76.40,92.4,86.30),
        note='Insulated release access, inside corner R1.25.')
    drop=boot.release_travel(10.)
    tool=cyl(2.50,(10.35,89.1,6.15-drop),7.10*Z)
    row('Station','Release tool','motion',orient(tool,*boot.BASIS),-boot.W,drop,
        'Diameter 2.50 release-tool tip, lever travel to 10 degrees. Check actual loaded latch.')
    return f.getvalue()


if __name__=='__main__':
    data=record()
    if '--write' in sys.argv:
        OUT.write_text(data)
    assert data==OUT.read_text()
    print('Verified',len(data.splitlines())-1,'battery clearance entries')
