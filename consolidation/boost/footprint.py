"""TI PHP0048C, package drawing 4226381/A. Millimetres."""
from pathlib import Path
lines=['''(footprint "PHP0048C" (version 20241229) (generator "pcbnew")
(layer "F.Cu")
(descr "TI LM5170-Q1 PHP0048C, TI 4226381/A 11/2020. 125 um stencil example. Review 49 and via fill.")
(property "Reference" "REF**" (at 0 -5.95) (layer "F.SilkS")(effects(font(size 0.8 0.8)(thickness 0.14))))
(property "Value" "PHP0048C" (at 0 5.95) (layer "F.Fab")(effects(font(size 0.8 0.8)(thickness 0.14))))
(attr smd)
(fp_rect(start -5.3 -5.3)(end 5.3 5.3)(stroke(width .05)(type default))(fill none)(layer "F.CrtYd"))
(fp_circle(center -3.94 -3.61)(end -3.74 -3.61)(stroke(width .12)(type default))(fill solid)(layer "F.SilkS"))''']
pts=[(-3.5,-2.5),(-2.5,-3.5),(3.5,-3.5),(3.5,3.5),(-3.5,3.5),(-3.5,-2.5)]
for (a,b),(x,y) in zip(pts,pts[1:]):
    lines.append(f'(fp_line(start {a} {b})(end {x} {y})(stroke(width .1)(type default))(layer "F.Fab"))')
for i in range(48):
    d=i%12*.5-2.75
    x,y,w,h=[(-4.25,d,1.6,.3),(d,4.25,.3,1.6),(4.25,-d,1.6,.3),(-d,-4.25,.3,1.6)][i//12]
    lines.append(f'(pad "{i+1}" smd roundrect(at {x} {y})(size {w} {h})(layers "F.Cu" "F.Paste" "F.Mask")(roundrect_rratio .166667))')
lines.append('''(pad "49" smd rect(at 0 0)(size 6.5 6.5)(property pad_prop_heatsink)(layers "F.Cu")(zone_connect 2))
(pad "" smd rect(at 0 0)(size 4.6 4.6)(layers "F.Mask" "F.Paste"))
)''')
path=Path(__file__).resolve().parent/'Boost.pretty'
path.mkdir(exist_ok=True)
(path/'PHP0048C.kicad_mod').write_text('\n'.join(lines)+'\n')

def device(name,description,w,h,body,outline,pads):
    """Manufacturer nominal land pattern in local XY, cathode or gate is pin 1."""
    bx,by=body
    x,y=outline
    lines=[f'''(footprint "{name}" (version 20241229) (generator "pcbnew")
(layer "F.Cu")
(descr "{description}")
(property "Reference" "REF**" (at 0 -2.15) (layer "F.SilkS")(effects(font(size 0.7 0.7)(thickness 0.12))))
(property "Value" "{name}" (at 0 2.15) (layer "F.Fab")(effects(font(size 0.7 0.7)(thickness 0.12))))
(attr smd)
(fp_rect(start {-x} {-y})(end {x} {y})(stroke(width .05)(type default))(fill none)(layer "F.CrtYd"))
(fp_rect(start {-bx} {-by})(end {bx} {by})(stroke(width .1)(type default))(fill none)(layer "F.Fab"))
(fp_circle(center {-bx+.18} {-by+.21})(end {-bx+.08} {-by+.21})(stroke(width .075)(type default))(fill solid)(layer "F.Fab"))''']
    for i,(u,v) in enumerate(pads,1):
        lines.append(f'(pad "{i}" smd rect(at {u} {v})(size {w} {h})(layers "F.Cu" "F.Paste" "F.Mask"))')
    (path/(name+'.kicad_mod')).write_text('\n'.join(lines)+'\n)\n')

device('SOD-323_477L','onsemi BAT54HT1G Case 477 issue L, cathode pin 1',.63,.83,
       (.85,.625),(1.7,.95),[(-1.115,0),(1.115,0)])
device('SOT-323_DS30206','Diodes BSS138W-7-F DS30206 Rev 16-2, gate pin 1',.60,.47,
       (.65,1.),(1.50,1.35),[(-.95,-.65),(-.95,.65),(.95,0)])
