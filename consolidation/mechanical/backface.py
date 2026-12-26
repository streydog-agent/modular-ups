"""Control B.Cu study bodies and simplified terminations in installed coordinates."""
from pathlib import Path
import csv
from base import Part, V

# Nominal mold/body sizes in the unrotated KiCad package orientation.  The
# entire footprint is screened separately with the placement height allowance.
PACKAGES={
    'D_PowerDI-123':(2.75,1.80),
    'L_Bourns-SRN4018':(4.,4.),
    'SOT-23-5':(1.6,2.9),'SOT-23-6':(1.6,2.9),
    'SOT-363_SC-70-6':(1.35,2.2),'SOT-323_SC-70':(1.35,2.2),
    'TSSOP-14_4.4x5mm_P0.65mm':(4.4,5.),
    'Texas_DDF0008A_SOT-8_1.6x2.9mm_P0.65mm':(1.6,2.9),
    'DCU0008':(2.3,2.),'DGK0008':(3.,3.),
    'Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm':(3.2,2.5),
    'QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm':(5.,5.),
}
for family in ('R','C'):
    for code,dims in [('0402_1005',(1.,.5)),('0603_1608',(1.6,.8)),
                      ('0805_2012',(2.,1.25)),('1206_3216',(3.2,1.6))]:
        PACKAGES[family+'_'+code+'Metric']=dims

def load():
    with (Path(__file__).resolve().parent/'../limits/Control/placement.csv').open() as stream:
        return {row['Ref']:row for row in csv.DictReader(stream)}

def populate(part,board,placed,add):
    ref=part['ref']
    assert part['face']=='B.Cu'
    if ref.startswith(('J','TP')):return
    placement=placed[ref]
    package=part['package']
    h=float(placement['allowance_mm'])
    w,d=PACKAGES[package]
    u,v=part['origin']
    x,y=8+u,25+v
    assert abs(float(placement['u_mm'])-u)<.001 and abs(float(placement['v_mm'])-v)<.001
    assert abs(part['angle']%90)<1e-6
    if round(part['angle'])%180:w,d=d,w
    assert h>.20,(ref,h)
    name=ref+'   /   '+part['value']
    # z=15.6 is the bare laminate. Copper rises 0.05, the proxy terminals
    # add 0.12 and h includes the entire allowance from the laminate surface.
    z=15.77
    block=Part.makeBox(w,d,h-.17,V(x-w/2,y-d/2,z))
    color={'R':'trim','C':'gold','L':'case','Y':'metal'}.get(ref[0],'ink')
    if ref.startswith(('U','Q')):
        pad=next(row for row in board['pads'] if row[:2]==[ref,'1'])
        dot=V(x+(.5*w-.29)*(1 if pad[3]>u else -1),
              y+(.5*d-.29)*(1 if pad[4]>v else -1),15.6+h-.045)
        index=Part.makeCylinder(.13,.045,dot)
        block=block.cut(index)
        add('Control',ref+'   /   pin one index','mark',index,'index')
    add('Control',name,color,block)
    feet=[]
    for r,pin,net,px,py,a,b,radius,angle,drill,layers in board['pads']:
        if r!=ref or not pin:continue
        assert layers==['B.Cu'] and not drill,(ref,pin)
        if round(angle)%180:a,b=b,a
        cx,cy=8+px,25+py
        # Horizontal terminal proxies overlap their own pad in plan and
        # reach the molding. No solder fillet or gull-wing heel is implied.
        if abs(cx-x)<.001 and abs(cy-y)<.001:
            aa,bb=a,b # exposed pad of the phase device
        else:
            left=min(cx-.4*a,x+w*.5-.05)
            right=max(cx+.4*a,x-w*.5+.05)
            front=min(cy-.4*b,y+d*.5-.05)
            rear=max(cy+.4*b,y-d*.5+.05)
            aa,bb=right-left,rear-front
            cx,cy=.5*(left+right),.5*(front+rear)
        feet.append(Part.makeBox(aa,bb,.12,V(cx-aa/2,cy-bb/2,15.65)))
    assert len(feet)==len(part['pins']),(ref,len(feet))
    assert all(block.distToShape(foot)[0]<.00001 for foot in feet),ref
    add('Control',ref+'   /   rear terminals','metal',Part.Compound(feet),'terminal')
