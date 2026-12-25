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
            ref=p['ref'];x,y,a,c=p['box']
            rot=-90 if c>a*1.5 else 0
            t=min(1.32,(c if rot else a)/len(ref)*1.16,(a if rot else c)*.57)
            if ref in ('C504','C505','C506','C507','C508','C509'): t=.94
            s.append(f'<g data-component="{ref}"><rect x="{x-a/2}" y="{y-c/2}" width="{a}" height="{c}" rx=".15" fill="none" stroke="#c1e5ea" stroke-width=".06" opacity=".85"/>')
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
        for i,b in enumerate(boards):
            top=text(50,51,'MODULAR UPS   /   PCB REVIEW     •     '+b['sheet'],19,'#6ce4cb',True)
            top+=text(50,103,b['id']+'    '+b['title'],37,bold=True)
            top+=text(50,145,f"{b['w']} × {b['h']} mm     /     {len(b['parts'])} footprints     /     {len(b['tracks'])} trace segments     /     {len(b['vias'])} vias",20,'#b3c8d6')
            top+=text(1255,52,f"{i+1:02d}    /    DESIGN ONLY",20,'#ffbf76',True)
            footer=text(50,958,'All layers viewed from above. Pads in gold. Reference boxes approximate the footprint bounds. Dimensions govern only in KiCad.',18,'#aac3d0')
            t=top+footer+place(b,50,200,1100,685)
            x=1190
            for j,l in enumerate(b['layers']):
                t+=text(x,225+j*36,l,21,colors[l],True)
            key=sorted(b['parts'],key=lambda p:(p['ref'][0] not in 'UQD',p['ref']))
            for j,p in enumerate(key[:12]):
                t+=text(x,416+j*40,p['ref'],18,'#9fe8da',True)+text(x+88,416+j*40,p['function'][:24],16)
            page(svg(1600,1000,t),'BoostLeg.png' if i==0 else None)
            for k in range(0,len(b['layers']),2):
                t=top+footer
                for j,l in enumerate(b['layers'][k:k+2]):
                    x=50+770*j
                    t+=text(x,210,l+'    /    Top projection',23,colors[l],True)+place(b,x,245,720,635,l,False)
                page(svg(1600,1000,t))
        for g,title,sub,rows in [
           ('Source1','Source   /   Routing and component fit','M05     •     M12     •     M13     •     M18',
            ['Teal    PCB laminates','Gold    Lands and capacitors','Grey    Tab envelopes','Black    Package proxies','','Roof gap    0.10 mm','Dock side gap    1.00 mm','Dock vertical gap    0.90 mm','','Straight bulk leads hit C502.','Cable routing remains open.']),
           ('Head','Head   /   Phase master','S18     •     ClockHead',
            ['Isolated 100 kHz transmitter','Two external supply rails','9 wire terminations','','Rear clearance    0.10 mm','At 0.20 mm protrusion, all nine','leads intersect the floor.','','Provide insulation and an exit','before accepting the head fit.']),
           ('Tail','Tail   /   Coded termination','H04     •     Service and ClockTail',
            ['Small card    Clock load','Large card    CAN and safety','HEALTH    2.20 kΩ','DOCK    3.32 kΩ','','Keep CLK return floating.','Verify terminations, bend space,','mating and wrong-cap response.'])]:
            pg=doc.new_page(width=1200,height=750)
            pg.draw_rect(pg.rect,fill=(.91,.94,.95),color=None)
            pg.insert_image(fitz.Rect(18,126,865,673),filename=g+'.png')
            def label(x,y,s,size,color=(.055,.16,.22)):
                pg.insert_text((x,y),s,fontsize=size,fontname='dv',fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',color=color)
            label(42,48,'MODULAR UPS    /    MECHANICAL REVIEW      •      '+sub,15,(.05,.38,.37))
            label(42,96,title,31)
            for j,line in enumerate(rows):label(865,202+32*j,line,16)
            label(42,709,'Nominal FreeCAD placement. Component envelopes only. Wire exits, solder, restraint and actual housings require review.',15)
        doc.subset_fonts()
        doc.save('Copper.pdf',garbage=4,deflate=True)
        print(len(doc),'review pages')
if __name__=='__main__':render()
