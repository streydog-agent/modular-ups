"""Independent cold storage checks. Dimensions in mm. No operation or safety ratings."""
from csv import DictWriter
from math import pi, prod, sqrt
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'review'
CASE = (314, 266, 224)
REF = (335, 292, 264)  # Explorer 2000 v2, axes sorted longest first
TARGET = (320, 270, 230)
DC = (300, 250, 112)
FRONT = (300, 115, 93)
REAR = (300, 133, 93)
INVERTER = (210, 130, 55)
CLIP = (107, 53, 22)
GUARD = (64, 126.5, 63.4)
PLUG = (34, 34, 22)


def litres(dim):
    return prod(dim) / 1e6


def table(name, rows):
    OUT.mkdir(exist_ok=True)
    with (OUT/f'budget_{name}.csv').open('w', encoding='utf-8', newline='') as out:
        w = DictWriter(out, fieldnames=rows[0], lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:round(v,5) if isinstance(v,float) else v for k,v in row.items()})


def envelope(width, depth, height):
    """Return minimum outer case keeping the nominal clearances and lower chassis."""
    # On X the 308 mm between walls leaves 4 mm each side of the 300 mm plan.
    # Keep 3 mm clear plus 1 mm allowance per end. Y has 3 mm each side.
    return (max(DC[0],width)+14, max(DC[1],depth)+12,
            sum([4,2,DC[2],2,3,1,height,2,5]))


def overview():
    for label,dim,count in [
        ('Case external',CASE,1),('Handling plan inside wall', (308,260,215),1),
        ('DC assembly',DC,1),('Harness zone',FRONT,1),('AC zone',REAR,1),
        ('DC assembly and harness zones together', None,1),
        ('BU-111 bare clip',CLIP,6),('Harness connector allocation',PLUG,3),
        ('NTS-450 envelope',INVERTER,1),('AC protection gross with features',GUARD,1),
        ('AC pod shell incl walls', (64, 122, 56),1),
        ('DC storage and metering reservation',(98,48,80),1),
        ('NTS-750 alternative',(270,158,67),1),('NTS-2200 alternative',(420,270,98),1),
        ('Explorer 2000 v2 reference',REF,1),('Stretch target',TARGET,1)]:
        if dim is None:
            value=litres(DC)+litres(FRONT)
            dim = ('','','')
        else:
            value=litres(dim)
        yield dict(item=label, x_mm=dim[0], y_mm=dim[1], z_mm=dim[2],
                   count=count, each_L=value, combined_L=count*value)


def case_row(label, dim, note):
    dims = sorted(dim,reverse=True)
    return dict(screen=label,X_mm=dim[0],Y_mm=dim[1],Z_mm=dim[2],
                case_L=litres(dim),under_20_L=litres(dim)<20,
                smaller_all_axes=all(a<b for a,b in zip(dims,REF)),
                within_stretch=all(a<=b for a,b in zip(dims,TARGET)),
                basis=note)


def body_size(inverter):
    x,y,z=inverter
    # Retain the same longitudinal shroud, connector and protection allocations.
    return envelope(300+x-210,115+6+max(y+3,126),93+z-55)


def winding(od, radius, free_length=495):
    arc=2*pi*radius
    return dict(cable_OD_mm=od,bend_center_radius_mm=radius,
                radius_to_OD=radius/od,occupied_diameter_mm=2*radius+od,
                side_margin_mm=(115-2*radius-od)/2,
                spare_per_turn_axial_mm=7.25-od,separator_margin_mm=1.2-(od-6.5)/2,
                wire_length_mm=free_length,one_flat_turn_mm=arc,
                length_left_for_tails_mm=free_length-arc)


def run():
    assert envelope(300,115+6+133,93)==CASE
    assert body_size(INVERTER)==CASE
    assert all(i<j for i,j in zip(CASE,REF))
    table('volumes',list(overview()))
    cases=[case_row('Baseline',CASE,'Current CAD allocations, packed and unpowered'),
           case_row('Body +1 mm XYZ',body_size((211,131,56)),'Preserve nominal spacing'),
           case_row('AC block width 80',envelope(316,254,93),'Retain 126.5 by 63.4 transverse envelope'),
           case_row('AC block width 100',envelope(336,254,93),'Retain 126.5 by 63.4 transverse envelope'),
           case_row('NTS-750',body_size((270,158,67)),'Same access margins, increase bay to preserve spacing'),
           case_row('NTS-2200',body_size((420,270,98)),'Same access margins, increase bay to preserve spacing'),
           case_row('Target limit',TARGET,'Extra total space 6 by 4 by 6, no protrusions allowed')]
    winding_rows = []
    for od,radius in [(6.5,51),(6.5,52),(7.5,51),(7.5,60),(8,64)]:
        w=winding(od,radius)
        growth=w['occupied_diameter_mm']-(2*51+6.5)
        winding_rows.append(dict(**w,extra_diameter_mm=growth))
        if growth:
            cases.append(case_row(f'OD {od} R{radius} pitch sensitivity',
                                  envelope(300,254+growth,93),
                                  'Y growth only. Excludes X growth or interference with plugs'))
    table('coils',winding_rows)
    bundle=[]
    for force,signal,packing,jacket in [(3.8,1.2,.75,.45),(3.9,1.5,.72,.4),(3.9,1.9,.72,.4)]:
        # Single-pole bundle, one force wire and five separately insulated signals.
        # Fill factor omits overall jacket and all ODs include individual insulation.
        estimate=sqrt((force**2+5*signal**2)/packing)+2*jacket
        bundle.append(dict(force_OD_mm=force,signal_OD_mm=signal,fill_fraction=packing,
                           outer_wall_mm=jacket,estimated_OD_mm=estimate,
                           spare_to_6p5_mm=6.5-estimate))
    table('bundles',bundle)
    feeds=[]
    for d,r in [(10,46),(10,50),(10,60),(12,60)]:
        feeds.append(dict(diameter_mm=d,center_radius_mm=r,center_radius_in_diameters=r/d,
                          centerline_length_mm=2*149+pi*r,outer_width_mm=2*r+d,
                          total_with_plugs_mm=2*r+24,
                          width_left_in_bay_mm=REAR[1]-(2*r+max(24,d)),
                          approximate_length_with_plug_mm=34+149+r+d/2))
    table('feed',feeds)
    cases.extend([
        case_row('AC feed 6D, fixed 10 mm OD',envelope(300,254+11,93),
                 '2 x 60 mm plus 24 mm across plug faces, zero transverse gap'),
        case_row('AC block width 80 and OD 7.5 R60',envelope(316,273,93),
                 'Minimum Y growth only before resolving coiling interference'),
        case_row('AC body +1, block +4, harness layer +2 each',
                 envelope(305,255,99),'Illustrative repack allowance, reroute and verify interference'),
        case_row('Tight 28.5 mm pitch',envelope(300,254,87),
                 '0.2 mm nominal separator clearance instead of 1.2 mm')])
    table('cases',cases)
    clips=[]
    for name,length,height,thickness in [('metric',107,53,22),
                                           ('inch labels',4.2*25.4,2.1*25.4,.88*25.4),
                                           ('bulkier guard',110,57,25),
                                           ('larger sleeve',112,60,28)]:
        clips.append(dict(screen=name,clip_X_mm=length,clip_Y_mm=height,clip_Z_mm=thickness,
                          gap_to_side_mm=28.5-height/2,
                          pair_gap_mm=58-height,
                          positive_tail_slot_mm=168-1-length-24,
                          unused_layer_thickness_mm=27.5-thickness))
    table('clips',clips)
    gaps=[]
    for label,pitch,base,upper,leaf in [('Baseline',30.5,1,93,(29.95,60.45)),
                                        ('Tight',28.5,0,87,(27.95,56.45))]:
        for n in range(3):
            start=base+pitch*n+.25
            end=start+27.5
            floor=0 if n==0 else leaf[n-1]+.6
            ceiling=upper if n==2 else leaf[n]
            gaps.append(dict(screen=label,layer=n+1,center_spacing_mm=pitch,
                             bottom_mm=start,top_mm=end,gap_below_mm=start-floor,
                             gap_above_mm=ceiling-end))
    table('layers',gaps)
    assert abs(gaps[1]['gap_below_mm']-1.2)<1e-6
    assert feeds[0]['width_left_in_bay_mm']==17
    assert clips[0]['gap_to_side_mm']==2 and clips[0]['pair_gap_mm']==5
    assert cases[0]['case_L']<20 and not cases[3]['under_20_L']
    print(f'Case {litres(CASE):.3f} L, reference {litres(REF):.3f} L, reduction {100*(1-litres(CASE)/litres(REF)):.2f}%')


if __name__=='__main__':
    run()
