"""Rebuild the assembly, routing and current-density atlas from the native PCB."""
from board import *
from views import color,text,box,line,pad,copper,NET,PAPER,BACKGROUND,EDGE,DRILL,GROUPS
import cairo
import numpy as np
import stack
import quality
import argparse
from tempfile import TemporaryDirectory
from math import pi

MM=72/25.4
DARK='#0b192a'
TEAL='#70e4d4'
GOLD='#f4ce80'
PINK='#ff8b8d'
TITLE='#edf4fb'
RULE='#37576f'
REV='4dc7c31'
BASE='e56c3e180d684fa2d8dfea76b17158acc5713842'
SHEETS=15
CODES={'FIT':'#214c61','DNP':'#8c382f','CHASSIS':'#663f78','LAND':'#765035','BOARD_ONLY':'#475660'}


def read(file):
    return list(csv.DictReader(file.read_text().splitlines()))


def rect(c,left,top,w,h,col,rad=0):
    color(c,col)
    box(c,left+w/2,top+h/2,w,h,rad)
    c.fill()


def badge(c,title,x,y,col):
    rect(c,x,y-2.25,4.5,4.5,col,1.)
    text(c,title,x+6,y,3.8,PAPER,True)


def begin(c,page,title,subtitle,note):
    color(c,DARK)
    c.paint()
    rect(c,0,0,594,1.5,TEAL)
    text(c,'MODULAR UPS    /    DISTRIBUTED 450    /    POWER    /    '+REV,17,8,3.65,TEAL,True)
    text(c,title,16.7,19,10.2,TITLE,True)
    text(c,subtitle,17,29,4.1,EDGE)
    text(c,f'{page:02d}   /   {SHEETS:02d}',577,9,4.2,EDGE,True,1)
    text(c,'ENGINEERING HOLD',577,19,5.3,GOLD,True,1)
    text(c,'JP401 OPEN    •    NO BUILD OR POWER AUTHORITY',577,28.8,3.5,GOLD,True,1)
    rect(c,17,404,560,.35,RULE)
    text(c,note,17,411,3.65,EDGE)
    text(c,'P01     •     160 × 100 mm     •     6 LAYERS',577,411,3.65,TEAL,True,1)


def frame(c,mirror=False):
    rect(c,17,39,560,350,BACKGROUND)
    color(c,RULE)
    c.rectangle(17,39,560,350)
    c.set_line_width(.5)
    c.stroke()
    for i in range(0,161,10):
        text(c,str(160-i if mirror else i),17+3.5*i,35.8,2.9,EDGE,False,.5)
    for i in range(0,101,10):
        text(c,str(i),13.5,39+i*3.5,3.,EDGE,False,1)
        text(c,str(i),580,39+i*3.5,3.,EDGE)
    c.save()
    c.translate(17,39)
    c.scale(3.5,3.5)


def assembly(c,b,front):
    rows=read(HERE/'Assembly.csv')
    side='F' if front else 'B'
    rows=[r for r in rows if r['Side']==side]
    subtitle='Looking down on the component side' if front else 'Looking at the underside. The 31-wire edge stays at the top and X increases to the left.'
    begin(c,1 if front else 2,'Assembly   /   '+('Front' if front else 'Rear'),
          f'{len(rows)} references.  {subtitle}',
          'Numbers on the axes are front-view board coordinates in mm. Use Assembly.csv for centres, fitted height and rotation and Polarity.csv for polarized capacitors.')
    frame(c,not front)
    items=[]
    for r in rows:
        l,t,u,v=[float(r[k+'_mm']) for k in ['Left','Top','Right','Bottom']]
        if not front:
            l,u=160-u,160-l
        ref=r['Ref']
        group=r['Population'] if ref[0]!='H' else 'BOARD_ONLY'
        col=CODES[group]
        rect(c,l+.035,t+.035,u-l-.07,v-t-.07,col,.16)
        items.append((ref,l,t,u,v,group))
    c.save()
    if not front:
        c.translate(160,0)
        c.scale(-1,1)
    for p in b.GetPads():
        if not p.IsOnLayer(pcb.F_Mask if front else pcb.B_Mask):
            continue
        pad(c,p)
        color(c,GOLD if p.GetNumber()=='1' else EDGE,.42 if p.GetNumber()=='1' else .22)
        c.fill()
        w,h=xy(p.GetDrillSize())
        if w:
            if round(p.GetOrientationDegrees()/90)%2:
                w,h=h,w
            box(c,*xy(p.GetPosition()),w,h,min(w,h)/2)
            color(c,DRILL)
            c.fill()
    c.restore()
    for ref,l,t,r,bottom,group in items:
        x,y=(l+r)/2,(t+bottom)/2
        w,h=r-l,bottom-t
        angle=-90 if h>w*1.08 else 0
        if angle:
            w,h=h,w
        c.select_font_face('DejaVu Sans',cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(1.)
        _,_,tw,th,_,_=c.text_extents(ref)
        size=min(1.60,(w-.34)/tw,(h-.29)/th)
        assert size>.45,(ref,w,h,size)
        a,d=tw*size+.18,th*size+.17
        if angle:
            a,d=d,a
        rect(c,x-a/2,y-d/2,a,d,CODES[group],.07)
        text(c,ref,x,y,size,TITLE,True,.5,angle)
    c.restore()
    for j,(kind,label) in enumerate([('FIT','Fitted position'),('LAND','Wire or probe land'),
            ('DNP','Leave open'),('CHASSIS','Chassis part leads'),('BOARD_ONLY','Mounting hole')]):
        badge(c,label,17+j*79,397,CODES[kind])
    text(c,'Gold marks pad 1 where applicable.  Refer to the native layout for pin numbering.',577,397,3.7,GOLD,False,1)
    c.show_page()


def layers(c,b):
    words=['Power stage, controller and service edge','Return plane facing the front',
           'High-current distribution and phase drive','Auxiliary distribution and Kelvin pairs',
           'Return plane facing the rear','Monitor, protection and branch circuits']
    for i,l in enumerate(CU):
        begin(c,i+3,f'{stack.LAYERS[i]}   /   {words[i]}',
              'Native filled copper in common front-view coordinates. Flood fills are translucent. Solid strokes show trace centreline widths.',
              'Plated barrels appear on every layer. Dark openings indicate holes. Colours group related nets and do not denote connectivity.')
        frame(c)
        copper(c,b,l)
        c.restore()
        for j,(title,values) in enumerate(GROUPS.items()):
            badge(c,title,17+65*j,397,values[0])
        text(c,'Other traces use layer colour.',577,397,3.8,EDGE,False,1)
        c.show_page()


def crop(c,b,l,window,left,top,width,height):
    x,y,r,v=window
    scale=min(width/(r-x),height/(v-y))
    c.save()
    c.rectangle(left,top,width,height)
    c.clip()
    color(c,BACKGROUND)
    c.paint()
    c.translate(left+width*.5,top+height*.5)
    c.scale(scale,scale)
    c.translate(-.5*(x+r),-.5*(y+v))
    copper(c,b,l)
    c.restore()
    c.rectangle(left,top,width,height)
    color(c,RULE)
    c.set_line_width(.4)
    c.stroke()


def transitions(c,first,b):
    begin(c,9,'Geometry   /   Two routing details',
          'The left column is the first error-free board. Each right-hand view uses the same physical window on the final board.',
          'U310 uses the rear layer at the battery edge. Clock exits are also on the rear layer. More route metrics and revision identifiers appear in Review.md.')
    for i,(label,board) in enumerate([('P0   /   First clean route     •     e56c3e1',first),('P6   /   Final route     •     '+REV,b)]):
        x=17.+i*284
        text(c,label,x,41,5.6,GOLD if not i else TEAL,True)
        crop(c,board,B,(24.5,89.,40.,99.9),x,48,276,157)
        text(c,'U310 and the battery divider',x,212,4.5,EDGE)
        crop(c,board,B,(40.,27.,66.,41.5),x,221,276,150)
        text(c,'Controller breakout and adjacent monitor paths',x,379,4.5,EDGE)
    text(c,'1,063 → 950 segments      /      32 → 3 pieces below 0.25 mm      /      8 → 0 off-centre via endings      /      5 → 0 acute junctions',
         17,395,5.5,TEAL,True)
    c.show_page()


def phase(c,b):
    begin(c,10,'Power stage   /   Drive and current feedback',
          'Front assembly and internal trace views share the same coordinates. See Signal.csv for pad-to-pad distances and Filter.csv for resistance sensitivities.',
          'Trace geometry alone does not establish ringing, coupling, EMI, thermal margin or safe current. Both inductor channels remain unqualified.')
    for i,(z,title) in enumerate([(F,'Front     •     shunts, inductor slots and bypasses'),
                                 (I2,'In2     •     HO, LO and dedicated switch returns'),
                                 (I3,'In3     •     Kelvin branches to R571, R572, R671 and R672'),
                                 (B,'Rear     •     independent INA inputs and veto')]):
        left=17+(i%2)*284
        top=46+(i//2)*181
        text(c,title,left,top-6,4.8,TEAL,True)
        crop(c,b,z,(25.,15.,101.,74.),left,top,276,167)
    c.show_page()


BINS=np.array([0,.01,.3,1,5,15,30,50,80,120,160,200,300.])
COLOURS=['#08111f','#101e33','#162b42','#1c3b58','#24677f','#2c979a','#53c49b','#acde76',
         '#f5e068','#fea14b','#ef6043','#d53860','#ff95dd']


def fields(c,folder,page,case,title):
    metrics=read(HERE/'Evidence'/f'Density_{case}.csv')
    power=next(float(r['Selected_sheets_W']) for r in read(HERE/'Evidence'/'Total.csv') if r['Case']==case)
    begin(c,page,'Film current   /   '+title,
          f'{case}    •    {power:.3f} W in the studied copper and barrels at 85 °C    •    30 / 15 µm outer / inner copper, 15 µm plated walls',
          'Film density uses equivalent RMS. Each colour pixel is a peak over 0.125 × 0.125 mm. The stated peak is the highest 1 mm square with at least 25% copper.')
    raw=np.load(folder/f'Film_{case}.npz')['film']
    assert raw.shape==(6,1600,2560)
    palette=np.array([[int(k[a:a+2],16) for a in (5,3,1)]+[255] for k in COLOURS],np.uint8)
    for i,layer in enumerate(stack.LAYERS):
        x,y=17+(i%3)*188,48+(i//3)*153
        text(c,layer,x,y-6,5.,TEAL,True)
        array=raw[i].reshape(800,2,1280,2).max(axis=(1,3))
        raster=palette[np.maximum(0,np.searchsorted(BINS,array,side='right')-1)]
        img=cairo.ImageSurface.create_for_data(raster,cairo.FORMAT_RGB24,1280,800)
        c.save()
        c.translate(x,y)
        c.scale(184/1280,184/1280)
        c.set_source_surface(img)
        c.get_source().set_filter(cairo.FILTER_NEAREST)
        c.paint()
        c.restore()
        m=max((r for r in metrics if r['Layer']==layer and r['Highest_1mm_A_mm2']),
              key=lambda r:float(r['Highest_1mm_A_mm2']))
        label=f"{m['Net']}     {float(m['Highest_1mm_A_mm2']):.1f} A/mm²     at ({m['X_mm']}, {m['Y_mm']}) mm"
        text(c,label,x,y+123,4.15,PAPER,True)
    text(c,'RMS film density    /    A per mm²',17,345,5.,TEAL,True)
    for i,(v,col) in enumerate(zip(BINS,COLOURS)):
        x=17+43*i
        rect(c,x,352,42.8,8,col)
        text(c,'Off' if not i else f'≥{v:g}',x,366,4.,PAPER)
    text(c,'Black indicates unmodelled or absent film. Colour thresholds apply to every layer. Barrels are checked separately on sheet 15.',17,380,4.25,EDGE)
    text(c,'Imposed currents only. Open links, switch timing, protection and thermal qualification remain independent constraints.',17,393,5.,GOLD,True)
    c.show_page()


def barrels(c,b):
    begin(c,15,'Plated holes   /   Through-wall current',
          'T12_S03    •    Maximum RMS over the five barrel sections of each modelled via or plated terminal. Diameters are enlarged for legibility.',
          'Concentric markers indicate the same hole, not parallel barrels. See Bore.csv for peak currents, wall cross sections and single-leg cases.')
    frame(c)
    copper(c,b,F)
    color(c,DRILL,.76)
    c.rectangle(0,0,160,100)
    c.fill()
    bands=[(.0,'#607489'),(.1,'#6cbee1'),(.3,TEAL),(.6,GOLD),(1.,'#ff995c'),(1.5,PINK)]
    for r in sorted(read(HERE/'Evidence'/'Bore.csv'),key=lambda r:float(r['T12_S03_A'] or 0)):
        if not r['T12_S03_A']:
            continue
        amp=float(r['T12_S03_A'])
        q=max(i for i,(v,col) in enumerate(bands) if amp>=v)
        x,y=float(r['X_mm']),float(r['Y_mm'])
        color(c,bands[q][1])
        c.arc(x,y,.23+.085*q,0,2*pi)
        c.fill()
        color(c,DARK)
        c.arc(x,y,.10,0,2*pi)
        c.fill()
    c.restore()
    for i,(v,col) in enumerate(bands):
        badge(c,f'≥ {v:.1f} A',17+i*70,397,col)
    text(c,'Unmarked holes were outside this load case.',577,397,3.8,EDGE,False,1)
    c.show_page()


def generate(work,dest):
    with TemporaryDirectory() as folder:
        p=Path(folder)/'Power.kicad_pcb'
        p.write_bytes(subprocess.check_output(['git','show',BASE+':physical/Power/Power.kicad_pcb'],cwd=ROOT))
        first=pcb.LoadBoard(str(p))
    b=pcb.LoadBoard(str(HERE/'Power.kicad_pcb'))
    assert [quality.traces(k)[0]['segments'] for k in (first,b)]==[1063,950]
    dest.parent.mkdir(exist_ok=True)
    surface=cairo.PDFSurface(str(dest),594*MM,420*MM)
    surface.set_metadata(cairo.PDF_METADATA_TITLE,'Distributed 450 • Power layout review • HOLD')
    surface.set_metadata(cairo.PDF_METADATA_CREATE_DATE,'2026-12-29T00:00:00Z')
    c=cairo.Context(surface)
    c.scale(MM,MM)
    opts=cairo.FontOptions()
    opts.set_hint_metrics(cairo.HINT_METRICS_OFF)
    c.set_font_options(opts)
    assembly(c,b,True)
    assembly(c,b,False)
    layers(c,b)
    transitions(c,first,b)
    phase(c,b)
    for i,(case,title) in enumerate([('E12_S03','12 V equal, favourable'),
             ('T12_S03','12 V equal, over carry'),('T24_S03','24 V equal'),
             ('ILLEGAL_leg1','One-leg fault, 24 V')],11):
        fields(c,work,i,case,title)
    barrels(c,b)
    surface.finish()


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('fields',type=Path)
    ap.add_argument('--output',type=Path,default=HERE/'Review'/'Power-review.pdf')
    args=ap.parse_args()
    generate(args.fields,args.output)
