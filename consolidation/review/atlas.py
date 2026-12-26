"""Generate the local atlas and vector review pages from KiCad copper geometry."""
from pathlib import Path
from html import escape as esc
import csv,os,json,tempfile,subprocess,sys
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
    wires=list(csv.DictReader(Path('Harness.csv').open()))
    assert len(wires)==13
    Path('Explore.html').write_text(Path('template.html').read_text().replace('/*WIRES*/',json.dumps(wires)).replace('/*BOARDS*/',json.dumps(summary,separators=(',',':')).replace('</','<\\/')))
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
            label(42,40,'MODULAR UPS     /     PCB INTEGRATION                                  CONTROL C     •     APL90',14,teal,True)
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
        mechanical('U501 and the boost stage',
          'One LM5170-Q1 per battery module     /     Power PCB     /     B.Cu     /     43.0 mm from the left, 12.0 mm from the top in KiCad',
          [('Source1','01     /     MODULE','Two boards per source',['Power sits at the cooled roof.','A dedicated pair brings the shunt','signal up from Control.']),
           ('Power','02     /     POWER     •     68 × 56 mm','Rear component face',['C502 is the rectangular 820 µF','reservoir. The square IC next to','it is the boost controller U501.']),
           ('Driver','03     /     U501     •     PHP0048C','Local gate drive',['The 48 leads surround the thermal','pad. LO1 drives Q502 through R512.','HO1 drives Q503 through R513.'])],
          'FreeCAD geometry at different scales. Housing and magnetics hidden. JP602 remains open on Control. No fabrication or power.','Overview.png')
        def package_views():
            pg=doc.new_page(width=1200,height=750)
            dark=(.04,.15,.21);teal=(.0,.39,.37);muted=(.27,.39,.44)
            pg.draw_rect(pg.rect,fill=(.93,.95,.96),color=None)
            def label(x,y,s,size,color=dark,bold=False):
                font='DejaVuSans'+('-Bold' if bold else '')
                pg.insert_text((x,y),s,fontsize=size,fontname='dv'+str(int(bold)),
                  fontfile='/usr/share/fonts/truetype/dejavu/'+font+'.ttf',color=color)
            label(42,40,'MODULAR UPS     /     KiCad 9     •     POWER     /     68 × 56 mm',14,teal,True)
            label(967,40,'ENGINEERING HOLD',15,(.68,.28,.09),True)
            label(42,91,'Both faces of the boost converter',34,dark,True)
            for x,name,title,foot in [
                   (42,'Front','F.Cu    /    Roof side','Left to right    •    D504, D503, Q503 and Q502'),
                   (611,'Underside','B.Cu    /    Controller side','C502 is the 80 V APL90 polymer reservoir.')]:
                pg.draw_rect((x,124,x+547,656),fill=(1,1,1),color=None)
                label(x+21,161,title,19,teal,True)
                pg.insert_image((x+11,176,x+536,612),filename=name+'.png')
                label(x+24,637,foot,15,dark)
            # Positions below refer to the fixed native render framing in native.sh.
            def tag(x,y,s):
                width=fitz.get_text_length(s,fontname='hebo',fontsize=13)+16
                pg.draw_rect((x-width/2,y-14,x+width/2,y+7),fill=(.03,.13,.19),color=(.67,.93,.90),width=.72)
                pg.insert_text((x-width/2+8,y+1),s,fontsize=13,fontname='hebo',color=(1,1,1))
            for i,s in enumerate(('D504','D503','Q503','Q502')):tag(162+109*i,456,s)
            pg.draw_line((850,286),(898,286),color=(1,1,1),width=1.5)
            pg.draw_circle((850,286),2,color=(1,1,1),fill=(1,1,1))
            tag(915,289,'U501')
            tag(874,473,'C502    /    820 uF    80 V')
            label(42,700,'Direct views from each side. The right image is mirrored relative to the copper maps. Labels are overlays.',15,muted)
            label(42,724,'KiCad uses the FreeCAD package envelopes. Wiring, thermal interfaces and supports are shown in the assembly models.',15,muted)
            pg.get_pixmap(matrix=fitz.Matrix(1.65,1.65)).save('BothFaces.png')
            pg=doc.new_page(width=1200,height=750)
            pg.draw_rect(pg.rect,fill=(.93,.95,.96),color=None)
            label(42,40,'MODULAR UPS     /     KiCad 9     •     CONTROL C     /     70 × 106 mm',14,teal,True)
            label(967,40,'ENGINEERING HOLD',15,(.68,.28,.09),True)
            label(42,91,'Two faces of the battery control board',34,dark,True)
            for x,name,title,foot in [
                   (42,'ControlFront','F.Cu    /    Input and protection','The four large lands carry the battery current.'),
                   (611,'ControlBack','B.Cu    /    Local bias and phase timing','The row of 11 gold lands connects to Power.')]:
                pg.draw_rect((x,124,x+547,656),fill=(1,1,1),color=None)
                label(x+21,161,title,19,teal,True)
                pg.insert_image((x+110,176,x+437,612),filename=name+'.png')
                label(x+24,637,foot,15,dark)
            for x,y,a,z,part in [(117,232,266,232,'U1801'),(515,369,386,369,'Q561'),(515,413,386,413,'Q562'),
                    (515,488,386,488,'R501'),(689,327,876,327,'U1802'),(1082,307,942,326,'U8103'),(1082,339,992,333,'U8401'),(1082,364,984,355,'U8402'),
                    (1082,392,932,392,'U507'),(1082,422,930,422,'U612'),(689,398,889,398,'U617'),
                    (689,422,862,422,'U8210'),(1082,470,991,470,'J670')]:
                pg.draw_line((x,y),(a,z),color=teal,width=1.9)
                pg.draw_line((x,y),(a,z),color=(.92,.96,.98),width=.66)
                pg.draw_circle((a,z),2,color=teal,fill=(.97,.75,.28))
                tag(x,y+3,part)
            label(42,700,'Both images look directly at the mounting face. Flip the rear image horizontally to compare with the routing maps.',15,muted)
            label(42,724,'JP602 stays open. Control C has 164 populated component envelopes. Four trip resistors remain unpopulated pending measurements.',15,muted)
            pg.get_pixmap(matrix=fitz.Matrix(1.65,1.65)).save('ControlFaces.png')
            pg=doc.new_page(width=1200,height=750)
            pg.draw_rect(pg.rect,fill=(.93,.95,.96),color=None)
            label(42,40,'MODULAR UPS     /     POWER     /     C502     •     HV_LOCAL',14,teal,True)
            label(967,40,'ENGINEERING HOLD',15,(.68,.28,.09),True)
            label(42,91,'One polymer reservoir per source',34,dark,True)
            label(42,128,'KEMET APL90A821LH080    /    820 µF ±20%    /    80 V    /    53.8 × 24 × 8 mm nominal    /    Straight leads formed for assembly',16,muted)
            pg.draw_rect((42,156,590,665),fill=(1,1,1),color=None)
            pg.insert_image((49,171,581,648),filename='Reservoir.png')
            label(619,191,'Electrical path',19,teal,True)
            for j,t in enumerate(['Pin 1 connects to HV_LOCAL. Pin 2 returns to PGND.',
                                   'The holes sit on 10 mm centers. Six 2.2 µF ceramics',
                                   'remain at the switching leg. Verify ripple and ringing.']):
                label(619,225+24*j,t,16)
            label(619,326,'Installation',19,teal,True)
            for j,t in enumerate(['Two insulating bands support the body. The maximum case',
                                  'clears the PCB by 2.65 mm. The vent has 2.6 mm to the wall.',
                                  'Confirm vent clearance and load the bands, never the leads.']):
                label(619,360+24*j,t,16)
            label(619,460,'Limits to verify',19,teal,True)
            for j,t in enumerate(['At 100 kHz in natural convection the catalog lists 15.9 A',
                                  'RMS at 105 °C and 11.2 A at 125 °C. Measure installed',
                                  'current, temperature and bus overshoot after source loss.',
                                  'The 240 W goal still needs separate proof of winding,',
                                  'controller, interrupter and output current margins.']):
                label(619,494+24*j,t,16)
            label(42,713,'FreeCAD assembly with insulation, restraint and maximum case dimensions. The surrounding enclosure is hidden.',15,muted)
            pg.get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save('Polymer.png')
        package_views()
        b=boards[0]
        detail=text(52,55,'POWER     /     M11     •     REAR COMPONENT FACE',20,'#6ce4cb',True)+text(52,110,'Boost controller and surrounding circuitry',40,bold=True)
        detail+=text(52,153,'KiCad top projection    /    B.Cu traces in blue    /    pads in gold    /    U501 centered at (43, 12) mm',20,'#b3c8d6')
        detail+='<defs><clipPath id="window"><rect x="54" y="197" width="1492" height="689" rx="12"/></clipPath></defs>'
        detail+='<g clip-path="url(#window)"><g transform="translate(-445,197) scale(30)">'+shape(b,'B.Cu',True)+'</g></g>'
        detail+=text(52,956,'J579 and J580 sense R501 on Control. R528, C516 and C517 set compensation. D511 and C512 supply the high-side driver.',19,'#b3c8d6')
        page(svg(1600,1000,detail),'Controller.png')
        mechanical('Control C     /     Battery protection and phase timing',
          'The existing 70 × 106 mm board now uses both faces. Thirteen insulated wires connect the two PCBs inside each module.',
          [('Control','01     /     FRONT','Input and branch protection',['R501 provides the Kelvin signal.','The input FETs and the isolated','clock receiver stay on the front.']),
           ('ControlRear','02     /     REAR','Current limits and timing',['U8401 measures battery current.','U8402 sets the pack threshold.','U1802 generates the phase pulse.']),
           ('Source1','03     /     WIRES','Two levels, one module',['The Kelvin pair has its own path.','Eleven new wires carry bias, trip,','clock, feedback and command.'])],
          'Component envelopes and wire routes from FreeCAD. The upstream power supply, independent isolation and cold-start controls still require integration.','ControlOverview.png')
        mechanical('Three sources and a coded end cap',
          'Eight boards in the routed subset     /     3 × (Power + Control)     +     1 existing ClockHead     +     1 combined Tail',
          [('Source1','01     /     BATTERY','Four formed copper links',['The insulated bends clear the relay','and logic reserves. Terminations','and current rating remain open.']),
           ('Control','02     /     PHASE CLOCK','Short local clock tap',['The 3-source timing model stays','within 15 ns. Longer chains exceed','the budget in some cases.']),
           ('Tail','03     /     TAIL     •     56 × 40 mm','One passive PCB',['Clock and CAN each have 120 Ω.','HEALTH uses 2.20 kΩ. DOCK uses','3.32 kΩ. All four pairs stay separate.'])],
          'The existing head still needs rear lead clearance. Clock skew, converter stability and current sharing require hardware validation.')
        for i,b in enumerate(boards):
            top=text(50,51,'MODULAR UPS   /   PCB REVIEW     •     '+b['sheet'],19,'#6ce4cb',True)
            top+=text(50,103,b['id']+'    /    '+b['title'],37,bold=True)
            top+=text(50,145,f"{b['w']:g} × {b['h']:g} mm     /     {len(b['parts'])} footprints     /     {len(b['tracks'])} trace segments     /     {len(b['vias'])} vias",20,'#b3c8d6')
            top+=text(1260,52,f"{i+1:02d}    /    DESIGN ONLY",20,'#ffbf76',True)
            footer=text(50,958,'Top projection throughout. Pads in gold. Component boxes and pad shapes are approximate. Open the native KiCad files for exact geometry.',18,'#aac3d0')
            keys=[['U501','Q502','Q503','D503','D504','D502','D511','C512','R528','C516','C517','R571','R572','Q570','C502'],
                  ['Q561','Q562','R501','D501','U505','U530','U531','U534','U535','U536','U539','U631','U632','U634','U1801'],
                  [p['ref'] for p in b['parts']]][i]
            for face in sorted({p['face'] for p in b['parts']},reverse=True):
                t=top+footer+place(b,55,221,910,660,face,True)
                t+=text(50,202,face+'    /    Component locations',23,colors[face],True)
                x=1010
                t+=text(x,225,'REFERENCE',16,'#6ce4cb',True)+text(x+160,225,'FUNCTION',16,'#6ce4cb',True)
                chosen=keys
                if b['id']=='Control' and face=='B.Cu':
                    chosen='U1802 X1801 U1803 U8103 U8210 U8211 U8401 U8402 U8403 U618 U619 U507 U612 U617 JP602 J670'.split()
                entries=[r for r in chosen if any(p['ref']==r and p['face']==face for p in b['parts'])]
                for j,r in enumerate(entries):
                    p=next(p for p in b['parts'] if p['ref']==r)
                    t+=text(x,270+j*41,r+('  (rear)' if p['face']=='B.Cu' else ''),18,'#9fe8da',True)+text(x+160,270+j*41,p['function'][:38],16)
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
        files=[Path(b['path']).with_suffix('.kicad_sch') for b in boards]
        files.insert(2,Path('../limits/Wiring/Harness.kicad_sch'))
        toc=[]
        for file in files:
            toc.append([1,{'Harness':'Battery and output shunts','Control':'Control C','Power':'Power and APL90','Tail':'Tail'}[file.stem],len(sch)+1])
            out=Path(tmp)/'schematic.pdf'
            subprocess.run(['kicad-cli','sch','export','pdf','-o',str(out),str(file)],check=True)
            with fitz.open(out) as part: sch.insert_pdf(part)
        sch.set_toc(toc)
        sch.save('Schematics.pdf',garbage=4,deflate=True)
        print(len(sch),'schematic pages')
if __name__=='__main__':render()
