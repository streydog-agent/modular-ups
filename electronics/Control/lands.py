"""Provisional C2 lands. Compare supplier dimensions, tape and paste before layout."""
from circuit import HERE


def rectangular(pin, x, y, w, h, pad="smd"):
    style = '"F.Cu" "F.Paste" "F.Mask"' if pad=="smd" else '"F.Cu" "F.Mask"'
    kind = 'smd rect'
    if pad=="thru":
        kind = 'thru_hole '+('rect' if pin==1 else 'circle')
        style = '"*.Cu" "*.Mask"'
    drill = '(drill 0.9)' if pad=="thru" else ''
    return (f' (pad "{pin}" {kind} (at {x:.3f} {y:.3f})(size {w:.3f} {h:.3f})'
            f'{drill}(layers {style}))')


def body(name, note, w, h, xy, pads, margin=0.7, thru=False, along_x=None):
    dx,dy=w/2,h/2
    cx=dx+margin if along_x is None else along_x/2
    setup = ["(footprint \""+name+"\" (version 20241229)(generator \"pcbnew\")(layer \"F.Cu\")",
             f' (descr "{note}. Trial only, verify land and stencil.")(attr {"through_hole" if thru else "smd"})',
             f' (property "Reference" "REF**" (at 0 {-dy-margin-1.5:g} 0)(layer "F.SilkS")(effects(font(size 1 1)(thickness 0.15))))',
             f' (property "Value" "{name}" (at 0 {dy+margin+1.5:g} 0)(layer "F.Fab")(effects(font(size 1 1)(thickness 0.15))))',
             f' (fp_circle (center {xy[0]} {xy[1]})(end {xy[0]+0.1} {xy[1]})(stroke(width 0.13)(type default))(fill solid)(layer "F.SilkS"))']
    for layer,x,y,line in [("F.Fab",dx,dy,0.12),("F.CrtYd",cx,dy+margin,0.05)]:
        setup.append(f' (fp_rect(start {-x:g} {-y:g})(end {x:g} {y:g})(stroke(width {line})(type default))(fill none)(layer "{layer}"))')
    return f"C2.pretty/{name}.kicad_mod","\n".join([*setup,*pads,")",""])


def generate():
    packages=[]
    # TI RGX0011A, 4221908/A. Mask-defined 2.4 x 0.25 lands on 1-3.
    # Three 0.66 x 0.25 stencil apertures per bar. Do not merge them.
    pads=[]
    for i in (1,2,3):
        y=(i-2)*.5
        pads.append(f' (pad "{i}" smd rect (at 0 {y:g})(size 2.5 0.35)'
                    '(layers "F.Cu" "F.Mask")(solder_mask_margin -0.05))')
        for x in (-.86,0,.86):
            pads.append(f' (pad "" smd rect (at {x:g} {y:g})(size 0.66 0.25)(layers "F.Paste"))')
    for j in range(4):
        x=-.75+.5*j
        for pin,y in [(4+j,1.4),(11-j,-1.4)]:
            pads.append(f' (pad "{pin}" smd roundrect (at {x:g} {y:g})(size 0.25 0.6)'
                        '(layers "F.Cu" "F.Mask" "F.Paste")(roundrect_rratio 0.2)(solder_mask_margin 0.05))')
    packages.append(body("RGX0011A","TI RGX0011A 11 lands",2,3,(-1.5,-1.4),pads))
    # Vishay 81646, rev 1.9 page 7. SMD-6 has a different row span to DIP-6.
    pads=[]
    for j in range(3):
        y=(j-1)*2.54
        pads += [rectangular(j+1,-4.75,y,1.5,1.5),rectangular(6-j,4.75,y,1.5,1.5)]
    packages.append(body("VO14642AABTR","Vishay 81646 SMD-6",6.8,7.6,(-4.75,-3.95),pads,
                         margin=.5,along_x=12))
    # Cincon EC2SA V19 p.2. Bottom view flipped vertically for component side.
    pads=[rectangular(i,(i-4.5)*2.54,-1.1,1.6,1.6,"thru") for i in (1,2,3,5,6,7,8)]
    packages.append(body("EC2SA","Cincon EC2SA SIP-8 single output",21.8,9.2,(-10.15,-1.1),pads,thru=True))
    pads=[rectangular(j+1,(j-1.5)*2.54,0,1.0,2.0,"wire") for j in range(4)]
    packages.append(body("Clock4","C3 four-wire departure, no power",9,2.5,(-4.0,-1.62),pads))
    # Texas Instruments DFM0020A. Centre spacing 9.7, pads 2.1 x 0.6.
    pads=[]
    for i in range(10):
        y=1.27*(i-4.5)
        pads += [rectangular(i+1,-4.85,y,2.1,.60),rectangular(20-i,4.85,y,2.1,.60)]
    packages.append(body("DFM0020A","TI 20-pin isolated supply, verify barrier",11.8,13.1,(-6.4,-6.1),pads))
    return dict(packages)
