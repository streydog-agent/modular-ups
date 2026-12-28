"""C4 pad maps. Dimensions in mm. These are schematic review candidates only."""


def pad(n,x,y,w,h,*,hole=0,shape="rect",paste=True):
    method="thru_hole" if hole else "smd"
    layers='"*.Cu" "*.Mask"' if hole else '"F.Cu" "F.Mask"'+(' "F.Paste"' if paste else '')
    drill=f"(drill {hole})" if hole else ""
    return (f'  (pad "{n}" {method} {shape} (at {x:.4f} {y:.4f})(size {w:.4f} {h:.4f})'
            f'{drill}(layers {layers}))')


def package(name,body,area,note,pads,thru=False):
    dim=("through_hole" if thru else "smd")
    w,h=area
    lines=[f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu")',
           f'  (descr "{note} / Inverter / HOLD") (attr {dim})']
    for field,value,y,layer in [("Reference","REF**",-h/2-1.6,"F.SilkS"),("Value",name,h/2+1.6,"F.Fab")]:
        lines.append(f'  (property "{field}" "{value}" (at 0 {y:g} 0)(layer "{layer}")'
                     '(effects (font(size 1 1)(thickness 0.15))))')
    for (w,h),layer,width in [(body,"F.Fab",.12),(area,"F.CrtYd",.05)]:
        lines.append(f'  (fp_rect(start {-w/2:g} {-h/2:g})(end {w/2:g} {h/2:g})'
                     f'(stroke(width {width})(type default))(fill none)(layer "{layer}"))')
    return f"C4.pretty/{name}.kicad_mod","\n".join([*lines,*pads,")",""])


def generate():
    files=[]
    # DWE and DVG isolation options, example land spacing 9.75, toe clearance 8.10.
    for hall in (True,False):
        count=10 if hall else 16
        body=(7.5,10.3)
        pads=[pad(count-j,4.875,(j-3.5)*1.27,1.65,.60) for j in range(8)]
        if hall:
            name="DVG0010A"
            pads += [pad(1,-4.875,-2.54,1.65,4.41),pad(2,-4.875,2.54,1.65,4.41)]
        else:
            name="DWE0016A"
            pads += [pad(j+1,-4.875,(j-3.5)*1.27,1.65,.60) for j in range(8)]
        files.append(package(name,body,(12.6,11.5),f"TI {name} high-voltage example, verify barrier",pads))
    # SFS2 2a2b ASCTB119E p5. Bottom-view rows flipped vertically to component side.
    posts=[(1,2),(3,5),(4,6),(7,9),(8,10)]
    pads=[]
    for (a,b),x in zip(posts,[-18.17,-4.20,.88,12.31,17.39]):
        pads.append(pad(a,x,5.08,2.6,2.6,hole=1.4,shape="rect" if a==1 else "circle"))
        pads.append(pad(b,x,-5.08,2.6,2.6,hole=1.4,shape="circle"))
    files.append(package("SFS2",(40,13),(42,15),"Panasonic SFS2. Recheck terminal fit and isolation",pads,True))
    # Littelfuse 324 20 A lead 1.02 +/-0.06. Do not reuse C1's smaller hole.
    pads=[pad(1,-21.25,0,3.2,3.2,hole=1.4),pad(2,21.25,0,3.2,3.2,hole=1.4,shape="circle")]
    files.append(package("LF324_20A",(33.84,7.285),(47,9),"0324020 axial. Trial lead bends",pads,True))
    # Infineon HSOF-8 Z8B00169619. Keep eight distinct pin records and tab 9.
    # Split source fingers on the trial map. No stencil qualification is implied.
    pads=[pad(j+1,-5.25,(j-3.5)*1.2,2.8,.8) for j in range(8)]
    pads.append(pad(9,2.65,0,8,8.70,paste=False))
    for y in (-3,-1,1,3):
        for x in (-.35,1.65,3.65,5.65):
            pads.append(f'  (pad "" smd rect (at {x} {y})(size 1.6 1.6)(layers "F.Paste"))')
    files.append(package("PG_HSOF8",(11.88,10.58),(14.6,11.8),
                         "IPT015N10N5 gate 1, sources 2-8, drain tab 9",pads))
    files.append(package("ReturnProbe",(2.3,2.3),(3.5,3.5),"C3 guarded flush target, no paste",
                         [pad(1,0,0,2.3,2.3,shape="circle",paste=False)]))
    files.append(package("M4_Feed",(12,12),(16,16),"Candidate reinforced copper bolt pad, lug clearance unqualified",
                         [pad(1,0,0,12,12,hole=4.3,shape="circle")],True))
    return dict(files)
