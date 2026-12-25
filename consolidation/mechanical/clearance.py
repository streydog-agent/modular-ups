"""Selected OCC minimum distances in mm. Erosion is illustrative pairwise travel."""
from screen import rows

def measure(pieces):
    def pick(group,name):
        return [s for g,n,c,s,k in pieces if g==group and n.startswith(name)]
    def test(a,b,remark):
        g,n=a.split('/',1);h,m=b.split('/',1)
        aa=pick(g,n);bbb=pick(h,m)
        assert aa and bbb,(a,b)
        d=min(x.distToShape(y)[0] for x in aa for y in bbb)
        return [a,b,round(d,4),round(d-.50,4),round(d-1,4),remark,'HOLD']
    pairs=[
        ('Power/C502   /   sleeve','Power/Laminate','Allow can placement and sleeve OD variation'),
        ('Power/C503   /   sleeve','Power/Laminate','Allow can placement and sleeve OD variation'),
        ('Power/C502   /   sleeve','Power/C503   /   sleeve','Verify strain relief and venting at temperature'),
        ('Power/C502   /   sleeve','Interfaces/L501','Include clamp, magnetic winding and restraint'),
        ('Power/C503   /   sleeve','Housing/Rear shield','Maintain room for retention'),
        ('Power/C502   /   sleeve','Dock/J105A | Termination','Include docking motion'),
        ('Power/Q502   /   TO','Power/Laminate','PCB flatness and standoff'),
        ('Power/D504   /   TO','Power/Laminate','PCB flatness and standoff'),
        ('Power/Q502   /   TO','Cooling/M14 | sealed','Allocated to thermal insulator, no tolerance credit'),
        ('Power/Laminate','Interfaces/K501 | contacts','Complete local wire transition'),
        ('Power/Q502.1','Dock/J105A | Termination','Clip and control rear lead length'),
        ('Power/D504.1','Dock/J105B | Float','Clip and control rear lead length'),
        ('Control/U1801','Housing/Isolated floor','Allow floor insulation, fasteners and cable bend'),
        ('Control/D501','Housing/Isolated floor','Allow floor insulation and thermal spread'),
        ('Control/Laminate','Interfaces/L501','Horizontal service gap only'),
        ('Control/J1801.1','Reserved/M02P','Wire tail only, pad and solder are wider'),
        ('Control/J1802.1','Reserved/M04','Wire tail only, pad and solder are wider'),
        ('Control/Laminate','Reserved/M02P','Boundary contact. Assign insulating carrier and support.'),
        ('Control/Laminate','Reserved/M04','Boundary contact. Displace reserved housing before mounting.')
    ]
    rows('Clearance.csv','first,second,nominal_mm,after_0.5mm_total_motion,after_1mm_total_motion,action,release',
         [test(*p) for p in pairs])
