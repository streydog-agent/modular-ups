"""TI DCU0008 and DGK0008 land pattern examples. Dimensions in mm."""
def generate(local):
    for pkg,pitch,span,w,h,sx,sy in [('DCU0008',.50,3.1,.85,.30,2.3,2),('DGK0008',.65,4.4,1.40,.45,3,3)]:
        lines=[f'(footprint "{pkg}" (version 20241229) (generator "pcbnew") (layer "F.Cu")',
          f'(descr "TI {pkg} VSSOP, vendor land pattern") (attr smd)',
          '(property "Reference" "REF**" (at 0 -2.7) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.13))))',
          f'(property "Value" "{pkg}" (at 0 2.7) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.13))))']
        for x,y,l,t in [(sx/2,sy/2,'Fab',.1),(round((span+w)/2+.25,3),sy/2+.25,'CrtYd',.05)]:
            lines.append(f'(fp_rect (start {-x} {-y}) (end {x} {y}) (stroke (width {t}) (type default)) (fill none) (layer "F.{l}"))')
        lines.append('(fp_circle (center -0.62 -0.62) (end -0.48 -0.62) (stroke (width 0.1) (type default)) (fill solid) (layer "F.Fab"))')
        for i in range(8):
            side=-1 if i<4 else 1
            x=side*span/2;y=round(side*(1.5-i%4)*pitch,3)
            lines.append(f'(pad "{i+1}" smd roundrect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio {round(.05/h,6)}))')
        (local/(pkg+'.kicad_mod')).write_text('\n'.join(lines+[')','']))
