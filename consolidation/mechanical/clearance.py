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
        ('Power/U501','Dock/J105A | Termination','PHP0048C body and leads to nearest fixed dock reserve'),
        ('Power/U501','Power/C502   /   APL90','Maintain rear access to drive circuitry'),
        ('Power/U501','Power/Q503.1','Keep high-side gate lead separate from driver body'),
        ('Power/J551   /   insulation','Power/J552   /   insulation','Side-by-side switch path and local return'),
        ('Power/J553   /   insulation','Power/J554   /   insulation','Side-by-side output and return'),
        ('Power/J551   /   insulation','Interfaces/K501','Inner link around drive and contact allocation'),
        ('Power/J554   /   insulation','Interfaces/K501','Inner link around drive and contact allocation'),
        ('Power/J551   /   insulation','Cooling/M14 | sealed','Cover to sink roof'),
        ('Power/J553   /   insulation','Reserved/M06','Overhead segment over logic reservation'),
        ('Harness/J579   /   CSA1   /   J567','Harness/J580   /   CSB1   /   J566','Pair jacket clearance'),
        ('Harness/J579   /   CSA1   /   J567','Control/Laminate','Near solder joint, includes intended close approach'),
        ('Harness/J580   /   CSB1   /   J566','Control/Laminate','Near solder joint, includes intended close approach'),
        ('Harness/J579   /   CSA1   /   J567','Housing/Sidewall','Wire bend inside sidewall'),
        ('Harness/J580   /   CSB1   /   J566','Dock/J105B | Float','Maintain space for floating termination'),
        ('Harness/J580   /   CSB1   /   J566','Dock/P4 | H02','Keep sense leads clear of fourth tee'),
        ('Harness/J579   /   CSA1   /   J567','Dock/CAN, RUN','Keep sense leads clear of data bundle'),
        ('Harness/J579   /   CSA1   /   J567','Interfaces/K501','Drop into gap beyond contact allowance'),
        ('Power/C502   /   APL90','Power/Laminate','Includes space for clamp and bonded seat'),
        ('Power/C502   /   APL90','Power/Q502.1','Include insulation and trim rear leads'),
        ('Power/C502   /   vent end','Housing/Sidewall','Qualify vent relief distance and direction'),
        ('Power/C502   /   APL90','Interfaces/L501','Include clamp, magnetic winding and restraint'),
        ('Supports/C502   /   clamp','Interfaces/L501','Check clamp travel and hot winding'),
        ('Supports/C502   /   clamp','Housing/Rear shield','Confirm assembly access'),
        ('Power/C502   /   APL90','Dock/J105A | Termination','Include docking motion'),
        ('Power/C502.1   /   formed lead','Reserved/R502','Check lead to output shunt separation'),
        ('Power/C502.2   /   formed lead','Reserved/R502','Check lead to output shunt separation'),
        ('Reserved/R502','Housing/Isolated floor','Wider output shunt reserve protects control wire exit'),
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
