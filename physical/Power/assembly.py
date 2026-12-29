"""Extract placement, fit envelopes and hand-terminal coordinates from KiCad."""
from board import *


# Height budgets in mm above the mounting surface including solder allowance.
# 'Budget' means an envelope to verify at first article, not an MPN tolerance.
DIMENSIONS = {
    'C502': (61.4, 'APL90 A4121 p2. L2 max 56.9 plus 4.0 stand and 0.5 allowance'),
    'K501': (34., 'Omron G9EJH-1-P-E p3. Mounting budget'),
    'K402': (27., 'Omron G2R-1A-E. Mounting budget'),
    'U9652': (16., 'Cincon CQB50W8 p7. Standard case mounting budget'),
    'C9652': (23., 'EEU-FS1K181. Radial mounting budget'),
    'C9653': (23., 'EEU-FS1K181. Radial mounting budget'),
    'C9654': (16., '25SEPF220M. Radial mounting budget'),
    'D501': (8., 'TO-220 formed horizontal. Insulation and bonding budget'),
    'D506': (5.5, 'D2PAK budget'),
}


def allowance(ref, fp):
    if ref in DIMENSIONS:
        return DIMENSIONS[ref]
    lib, part = fp.split(':')
    if part == 'CP_GYC_10x12.5_W':
        return 14., 'Nichicon CAT.8100N GYC. Height max 13.3 plus 0.7 allowance'
    if part == 'C_CKG57K_6x5':
        return 3.8, 'TDK CKG57K. Height max 3.5 plus 0.3 allowance'
    if part == 'L_Coilcraft_AGP2923':
        return 25., 'Coilcraft 932-2. Height max 23.75 plus 1.25 allowance'
    if part == 'DDF0008A':
        return 1.4, 'TI 4222047/E. Height max 1.1 plus 0.3 allowance'
    budget = {
        'PHP0048C': 1.8, 'SOD-323_477L': 1.5, 'SOT-323_DS30206': 1.5,
        'DRV0006A': 1.4, 'DWZ0008A': 3., 'CSS4J_4026_K_Q01': 3.0,
        'WSK2512_T119': 1.5, 'WSK2512_T221': 1.5,
        'C_0603_1608Metric': 1.3, 'C_0805_2012Metric': 1.7,
        'C_1206_3216Metric': 2.2, 'C_1210_3225Metric': 3.1,
    }
    by_library = {'Diode_SMD': 3.2, 'Fuse': 4., 'Package_SO': 2.2,
                  'Package_SON': 1.6, 'Package_TO_SOT_SMD': 1.8, 'Resistor_SMD': 1.3}
    height = budget.get(part, by_library.get(lib))
    assert height, (ref, fp)
    return height, f'{part} package budget'


def datum(d, ref):
    f = d.f[ref]
    fp = f.GetFPIDAsString()
    pop = POP.get(ref, {}).get('Population', 'BOARD_ONLY')
    if pop == 'FIT':
        h, basis = allowance(ref, fp)
        under = 3. if any(p.GetAttribute() == pcb.PAD_ATTRIB_PTH for p in f.Pads()) else 0.
    else:
        h, under = 0., 0.
        basis = 'Wire landing only' if pop == 'CHASSIS' or ref[0]=='J' and pop=='LAND' else pop
    return pop, h, under, basis


def csv_exports(d, directory):
    directory = Path(directory)
    with (directory/'Assembly.csv').open('w') as af, (directory/'Terminals.csv').open('w') as tf:
        parts = csv.writer(af, lineterminator='\n')
        ends = csv.writer(tf, lineterminator='\n')
        parts.writerow('Ref,Value,MPN,Footprint,Population,Side,X_mm,Y_mm,Rotation_deg,Left_mm,Top_mm,Right_mm,Bottom_mm,Height_mm,Underhang_mm,Height_basis'.split(','))
        ends.writerow('Ref,Pin,Net,Side,X_mm,Y_mm,Width_mm,Height_mm'.split(','))
        for ref, f in sorted(d.f.items()):
            fp = f.GetFPIDAsString()
            pop, h, under, basis = datum(d, ref)
            side = 'B' if f.IsFlipped() else 'F'
            x, y = xy(f.GetPosition())
            parts.writerow([ref, f.GetValue(), POP.get(ref,{}).get('Candidate_MPN',''),
                            fp, pop, side, x, y, f.GetOrientationDegrees(), *d.box(ref),
                            h, under, basis])
            if pop == 'CHASSIS' or ref[0]=='J' and pop=='LAND':
                for p in sorted(f.Pads(), key=lambda i:i.GetNumber()):
                    a,b,c,e = bounds(p.GetBoundingBox())
                    ends.writerow([ref, p.GetNumber(), p.GetNetname(), side,
                                   *xy(p.GetPosition()), round(c-a,6), round(e-b,6)])


    from legend import pair_text
    with (directory/'Pairs.csv').open('w') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(['Index','Front_mark',*PAIRING[0].keys(),'X_mm','Y_mm','Width_mm','Height_mm'])
        for i,row in enumerate(PAIRING,1):
            label=row['Power']
            p=d.pads[label][0]
            assert d.n(label)==row['Net_P']
            l,t,r,b=bounds(p.GetBoundingBox())
            w.writerow([f'{i:02}',pair_text(i),*row.values(),*d.point(label),round(r-l,4),round(b-t,4)])


if __name__ == '__main__':
    csv_exports(Layout(pcb.LoadBoard(str(HERE / 'Power.kicad_pcb'))), HERE)
