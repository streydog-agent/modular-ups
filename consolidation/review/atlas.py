"""Generate the local atlas and vector review pages from KiCad copper geometry."""
from pathlib import Path
from html import escape as esc
import os,json,tempfile,subprocess,sys
import fitz
D=Path(__file__).resolve().parent
os.chdir(D)
boards=json.loads(Path('geometry.json').read_text())
colors={'F.Cu':'#fa8265','In1.Cu':'#51c795','In2.Cu':'#bb8bea','B.Cu':'#5caaf4'}
def shape(b,layer='all',labels=True):
    w,h=b['w'],b['h']
    points=' '.join('%g,%g'%tuple(pt) for pt in b['outline'])
    s=[f'<polygon points="{points}" fill="#102b39" stroke="#7d9ba6" stroke-width=".07"/>']
    def meta(net,ref=''):
        return f' data-net="{esc(net)}" data-ref="{esc(ref)}"'
    for l in reversed(b['layers']):
        if layer not in ('all',l): continue
        s.append(f'<g data-layer="{l}">')
        for lay,net,lines in b['zones']:
            if l!=lay:continue
            d=' '.join('M'+' '.join('%g,%g'%(x,y) for x,y in points)+'Z' for points in lines)
            s.append(f'<path d="{d}" fill="{colors[l]}" fill-rule="evenodd" opacity="{.19 if layer=="all" else .6}" class="pour"{meta(net)}/>')
        for lay,net,x,y,x2,y2,a in b['tracks']:
            if l!=lay:continue
            s.append(f'<path d="M{x},{y} L{x2},{y2}" stroke="{colors[l]}" stroke-linecap="round" stroke-width="{a}" class="track"{meta(net)}/>')
        s.append('</g>')
    for n,x,y,size,drill in b['vias']:
        s.append(f'<circle cx="{x}" cy="{y}" r="{size/2}" fill="#9dc7d8"{meta(n)}/><circle cx="{x}" cy="{y}" r="{drill/2}" fill="#091722" pointer-events="none"/>')
    for ref,num,net,x,y,a,c,r,rot,hole,layers in b['pads']:
        if layer!='all' and layer not in layers: continue
        sel=' '.join(layers)
        s.append(f'<rect data-pad="{sel}" x="{x-a/2}" y="{y-c/2}" width="{a}" height="{c}" rx="{r}" transform="rotate({-rot} {x} {y})" fill="#edc371"{meta(net,ref)}><title>{ref}.{num}  {esc(net)}</title></rect>')
        if hole:
            s.append(f'<circle cx="{x}" cy="{y}" r="{hole/2}" fill="#081922" pointer-events="none"/>')
    if labels:
        s.append('<g class="labels" text-anchor="middle" font-family="DejaVu Sans" font-weight="bold">')
        for p in b['parts']:
            if layer!='all' and p['face']!=layer: continue
            ref=p['ref'];x,y,a,c=p['box']
            rot=-90 if c>a*1.5 else 0
            t=min(1.32,(c if rot else a)/len(ref)*1.16,(a if rot else c)*.57)
            if ref in ('C504','C505','C506','C507','C508','C509'): t=.94
            s.append(f'<g data-component="{ref}" data-face="{p["face"]}"><rect x="{x-a/2}" y="{y-c/2}" width="{a}" height="{c}" rx=".15" fill="none" stroke="#c1e5ea" stroke-width=".06" opacity=".85"/>')
            s.append(f'<g transform="translate({x} {y}) rotate({rot})"><rect x="{-len(ref)*t*.378}" y="{-t*.62}" width="{len(ref)*t*.756}" height="{t*1.24}" rx=".14" fill="#071721"/>')
            s.append(f'<text y="{t*.35}" fill="#f0f7ff" font-size="{t}">{ref}</text></g></g>')
        s.append('</g>')
    return ''.join(s)

def place(b,x,y,w,h,layer='all',labels=True):
    a,c=b['w'],b['h']
    k=min(w/a,h/c)
    return f'<g transform="translate({x+(w-a*k)*.5} {y+(h-c*k)*.5}) scale({k})">'+shape(b,layer,labels)+'</g>'
def svg(w,h,inside):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="DejaVu Sans"><rect width="{w}" height="{h}" fill="#091a26"/>{inside}</svg>'
def text(x,y,content,size=18,color='#f0f7fc',bold=False):
    return f'<text x="{x}" y="{y}" fill="{color}" font-weight="{700 if bold else 400}" font-size="{size}">{esc(str(content))}</text>'
def render():
    summary=[]
    for b in boards:
        html=shape(b)
        summary.append({k:b[k] for k in ('id','sheet','title','w','h','layers','parts')} |
           dict(svg=html,counts=[len(b[k]) for k in ('parts','tracks','vias')]))
    Path('Explore.html').write_text(Path('template.html').read_text().replace('/*BOARDS*/',json.dumps(summary,separators=(',',':')).replace('</','<\\/')))
    if '--html' in sys.argv: return
    with tempfile.TemporaryDirectory() as tmp:
        doc=fitz.open()
        def page(src,preview=None):
            srcpath=Path(tmp)/'page.svg';srcpath.write_text(src)
            pdf=srcpath.with_suffix('.pdf')
            subprocess.run(['inkscape',srcpath,'-o',pdf],check=True)
            with fitz.open(pdf) as f: doc.insert_pdf(f)
            if preview: doc[-1].get_pixmap(matrix=fitz.Matrix(1.35,1.35)).save(preview)
        def mechanical(title,subtitle,views,foot,preview=None):
            pg=doc.new_page(width=1200,height=750)
            dark=(.04,.15,.21);teal=(.0,.39,.37);muted=(.27,.39,.44)
            pg.draw_rect(pg.rect,fill=(.93,.95,.96),color=None)
            def label(x,y,s,size,color=dark,bold=False):
                font='DejaVuSans'+('-Bold' if bold else '')
                pg.insert_text((x,y),s,fontsize=size,fontname='dv'+str(int(bold)),
                  fontfile='/usr/share/fonts/truetype/dejavu/'+font+'.ttf',color=color)
            label(42,40,'MODULAR UPS     /     PCB INTEGRATION                                  L3.2     •     10 A INPUT LIMIT',14,teal,True)
            label(967,40,'ENGINEERING HOLD',15,(.68,.28,.09),True)
            label(42,93,title,34,dark,True)
            label(42,128,subtitle,18,muted)
            for i,(name,tag,head,lines) in enumerate(views):
                x=42+i*380
                pg.draw_rect((x,157,x+356,673),fill=(1,1,1),color=None)
                pg.insert_image((x+8,169,x+348,484),filename=name+'.png')
                label(x+19,513,tag,14,teal,True)
                label(x+19,550,head,20,dark,True)
                for j,line in enumerate(lines):label(x+19,584+24*j,line,15,muted)
            label(42,715,foot,15,muted)
            if preview: pg.get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save(preview)
        mechanical('Two boards per battery module',
          'The six routed circuits now share two rigid PCBs. Their positions preserve the 86 mm chain pitch.',
          [('Source1','01     /     MODULE','Installed positions',['The power board sits at the roof.','The control board faces the floor.','Both fit the existing housing.']),
           ('Power','02     /     POWER     •     68 × 56 mm','Switching and storage',['Two 470 µF capacitors mount on','the reverse side. Direct connections','replace the two bulk wires.']),
           ('Control','03     /     CONTROL     •     70 × 106 mm','Cutoff and protection',['The input switches share a board','with the current monitor, interlock','and isolated clock receiver.'])],
          'Nominal FreeCAD envelopes at different scales. Housing, magnetics and wiring hidden. Several circuits remain incomplete.','Overview.png')
        mechanical('Three sources and a coded end cap',
          'Eight boards in the routed subset     /     3 × (Power + Control)     +     1 existing ClockHead     +     1 combined Tail',
          [('Source1','01     /     BATTERY','Wire exits need work',['Straight 3.6 mm leads hit reserved','space. A flatter transition clears in','the model. Its rating is unknown.']),
           ('Control','02     /     PHASE CLOCK','Short local clock tap',['The 3-source timing model stays','within 15 ns. Longer chains exceed','the budget in some cases.']),
           ('Tail','03     /     TAIL     •     56 × 40 mm','One passive PCB',['Clock and CAN each have 120 Ω.','HEALTH uses 2.20 kΩ. DOCK uses','3.32 kΩ. All four pairs stay separate.'])],
          'The existing head still needs rear lead clearance. Clock skew, converter stability and current sharing require hardware validation.')
        for i,b in enumerate(boards):
            top=text(50,51,'MODULAR UPS   /   PCB REVIEW     •     '+b['sheet'],19,'#6ce4cb',True)
            top+=text(50,103,b['id']+'    /    '+b['title'],37,bold=True)
            top+=text(50,145,f"{b['w']:g} × {b['h']:g} mm     /     {len(b['parts'])} footprints     /     {len(b['tracks'])} trace segments     /     {len(b['vias'])} vias",20,'#b3c8d6')
            top+=text(1260,52,f"{i+1:02d}    /    DESIGN ONLY",20,'#ffbf76',True)
            footer=text(50,958,'Top projection throughout. Pads in gold. Component boxes and pad shapes are approximate. Open the native KiCad files for exact geometry.',18,'#aac3d0')
            keys=[['Q502','Q503','D503','D504','D502','C504','C502','C503','J551','J552','J553','J554'],
                  ['Q561','Q562','R501','D501','U505','U530','U531','U534','U535','U536','U539','U631','U632','U634','U1801'],
                  [p['ref'] for p in b['parts']]][i]
            for face in sorted({p['face'] for p in b['parts']},reverse=True):
                t=top+footer+place(b,55,221,910,660,face,True)
                t+=text(50,202,face+'    /    Component locations',23,colors[face],True)
                x=1010
                t+=text(x,225,'REFERENCE',16,'#6ce4cb',True)+text(x+160,225,'FUNCTION',16,'#6ce4cb',True)
                for j,r in enumerate(keys):
                    p=next(p for p in b['parts'] if p['ref']==r)
                    t+=text(x,270+j*41,r+('  (rear)' if p['face']=='B.Cu' else ''),18,'#9fe8da',True)+text(x+160,270+j*41,p['function'][:35],17)
                page(svg(1600,1000,t))
            for k in range(0,len(b['layers']),2):
                t=top+footer
                for j,l in enumerate(b['layers'][k:k+2]):
                    x=50+770*j
                    t+=text(x,210,l+'    /    Routed copper',23,colors[l],True)+place(b,x,245,720,635,l,False)
                page(svg(1600,1000,t))
        doc.subset_fonts()
        doc.save('Boards.pdf',garbage=4,deflate=True)
        print(len(doc),'review pages')
        sch=fitz.open()
        for b in boards:
            file=Path(b['path']).with_suffix('.kicad_sch')
            out=Path(tmp)/'schematic.pdf'
            subprocess.run(['kicad-cli','sch','export','pdf','-o',str(out),str(file)],check=True)
            with fitz.open(out) as part: sch.insert_pdf(part)
        sch.save('Schematics.pdf',garbage=4,deflate=True)
        print(len(sch),'schematic pages')
if __name__=='__main__':render()
