"""Dimensioned XY comparison of the J7822 opening and drilled holes. No copper export."""
from native import k
from physical import mm
from trial import FROM,TO,PATH


def figure(pcb,out,path):
    via=[]
    for t in pcb.GetTracks():
        if t.GetClass()!='PCB_VIA': continue
        pt=t.GetPosition()
        x,y=mm(pt.x),mm(pt.y)
        if 2.8<x<6.98 and 21.6<y<24.3 and (x,y)!=FROM:
            via.append((x,y,mm(t.GetDrillValue())/2,mm(t.GetWidth(k.F_Cu))/2,t.GetNetname()))
    via.sort()
    fig=['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 668" width="1120" height="668">
<title>Power R1, front view, return wire pad J7822 and nearby drill hits</title>
<rect width="1120" height="668" fill="#f4f6f7"/>
<style>text{font-family:DejaVu Sans,sans-serif;fill:#112f46}.small{font-size:15px}.strong{font-weight:bold}</style>
<text x="32" y="38" font-size="25" class="strong">Power R1   /   J7822.1 return wire</text>
<text x="1088" y="36" text-anchor="end" class="strong" style="fill:#a13026">L01   ·   ENGINEERING HOLD</text>
<text x="32" y="66" class="small">Front projection in mm. The opening is 2.00 × 1.00 with R0.25 corners. The PGND via has a Ø0.40 hole and Ø0.80 land.</text>
<defs>
 <pattern id="grid" width="62.5" height="62.5" patternUnits="userSpaceOnUse"><path d="M0 62.5V0H62.5" fill="none" stroke="#d7e2e5" stroke-width="1.7"/></pattern>
 <clipPath id="window"><rect x="0" y="0" width="516" height="350"/></clipPath>
</defs>''']
    for i,(x,y) in enumerate([FROM,TO]):
        mx=lambda a: round(258+(a-4.85)*125,3)
        my=lambda a: round(104+(a-22.4)*125,3)
        label='B    Proposed move' if i else 'A    Frozen board'
        clr='#146461' if i else '#b03427'
        d=next(r[4] for r in out['Stitch'] if tuple(r[:3])==(x,y,'F'))
        comp=next(r for r in out['Compare'] if tuple(r[:3])==(x,y,'0.08'))
        fig.append(f'''<g transform="translate({32+i*540},132)">
<text y="-16" font-size="19" class="strong">{label}</text>
<text x="515" y="-16" text-anchor="end" font-size="16" class="strong" style="fill:{clr}">{d:+.3f} mm gap</text>
<g clip-path="url(#window)">
<rect width="516" height="350" fill="white"/>
<rect width="516" height="350" fill="url(#grid)"/>''')
        if i:
            coords=' '.join(f'{mx(a)},{my(b)}' for a,b in PATH)
            fig.append(f'<polyline points="{coords}" fill="none" stroke="#84bdb8" stroke-width="56.25" stroke-linecap="round" stroke-linejoin="round"/>')
        for a,b,r,od,n in via+[(x,y,.2,.4,'/PGND')]:
            color='#338984' if n=='/PGND' else '#bc702e'
            fig.append(f'<circle cx="{mx(a)}" cy="{my(b)}" r="{125*od}" fill="{color}" opacity=".46"/>')
        fig.append(f'''<rect x="{mx(3.85)}" y="{my(21.9)}" width="250" height="125" rx="31.25" fill="#e2f1fe" stroke="#185b9b" stroke-width="2"/>
<text x="258" y="96" font-size="17" text-anchor="middle" class="strong">J7822.1</text>
<text x="258" y="119" class="small" text-anchor="middle">F.Mask opening</text>''')
        for a,b,r,od,n in via+[(x,y,.2,.4,'/PGND')]:
            color=clr if (a,b)==(x,y) else '#617277'
            fig.append(f'<circle cx="{mx(a)}" cy="{my(b)}" r="{125*r}" fill="white" stroke="{color}" stroke-width="2"/>')
        cx,cy=mx(x),my(y)
        fig.append(f'''<path d="M{cx-9} {cy}h18m-9 -9v18" stroke="{clr}" stroke-width="2"/>
<path d="M20 32h125m-125 -6v12m125 -12v12" stroke="#112f46" stroke-width="2"/>
<text x="82" y="25" font-size="14" text-anchor="middle">1 mm</text></g>
<text y="379" font-size="16" class="strong">Via at ({x:.2f}, {y:.2f})</text>
<text x="516" y="379" text-anchor="end" class="small">{float(comp[10]):.3f} A in via at 27 A</text>
<text y="404" class="small">Feeder copper {float(comp[8]):.4f} mΩ</text></g>''')
    fig.append('''<rect x="32" y="560" width="18" height="13" fill="#84bdb8"/><text x="60" y="572" class="small">PGND via land and added trace</text>
<rect x="346" y="560" width="18" height="13" fill="#dcad86"/><text x="374" y="572" class="small">HV_LOCAL via land</text>
<circle cx="565" cy="567" r="7" fill="white" stroke="#617277" stroke-width="1.5"/><text x="582" y="572" class="small">Drill</text>
<text x="32" y="608" class="small">B retains the return connection with a 0.45 mm front trace. Unchanged routing, fills, masks and inner layers omitted for clarity.</text>
<text x="32" y="635" class="small">Model at 100 °C, 25 µm via walls and 0.08 mm grid. The revised current sharing and gate return need review. No fabrication.</text>
</svg>''')
    path.write_text('\n'.join(fig)+'\n')
