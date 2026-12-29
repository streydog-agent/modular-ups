"""Rasterize the actual filled board geometry in the component-side frame."""
from __future__ import annotations

import cairo
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from substrate import k,F,G1,P,I,G2,B,LAYERS,WIDTH,HEIGHT,point,as_mm,box,MOUNTS,DNP

NAME={F:'Front',G1:'Return1',P:'Logic',I:'Bias',G2:'Return2',B:'Back'}
DARK='#101925'
BASE='#1c2939'
VIA='#a8bfcd'
PAD='#f3c272'
CUE='#c5d2de'
LINE={F:'#f58362',G1:'#409e8d',P:'#517ed0',I:'#73b695',G2:'#409e8d',B:'#5aa3ea'}
POUR={F:'#ba5844',G1:'#459e92',P:'#527ec8',I:'#53886f',G2:'#409e8d',B:'#4b82c5'}


def mask_zone(pcb,z,scale):
    # A filled KiCad polygon is fractured. Its two coincident seams must
    # cancel by winding, including at a horizontal row of antipads.
    size=(round(WIDTH*scale),round(HEIGHT*scale))
    surface=cairo.ImageSurface(cairo.FORMAT_A8,*size)
    g=cairo.Context(surface)
    g.set_antialias(cairo.ANTIALIAS_NONE)
    g.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    g.translate(.5,.5)
    g.scale(scale,scale)
    poly=z.GetFilledPolysList(z.GetLayer())
    def path(chain):
        g.move_to(*point(chain.CPoint(0)))
        for i in range(1,chain.PointCount()):
            g.line_to(*point(chain.CPoint(i)))
        g.close_path()
    for j in range(poly.OutlineCount()):
        path(poly.Outline(j))
        for n in range(poly.HoleCount(j)):
            path(poly.Hole(j,n))
    g.fill()
    surface.flush()
    return Image.frombytes('L',size,bytes(surface.get_data())).convert('1')


def font(size,bold=False):
    face='DejaVuSansMono'+('-Bold' if bold else '')+'.ttf'
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/'+face,round(size))


def render(pcb,layer,scale=24,area=None,highlight=(),guide=False):
    """Copper and holes, optionally with a selected signal emphasized."""
    q=scale*2
    # Crop in local coordinates for high-magnification B.Cu comparisons.
    # There is no rear fill to rasterize outside these windows.
    clip=bool(area and layer==B)
    x0,y0,x1,y1=(tuple(round(z*q) for z in area) if clip else
                 (0,0,round(WIDTH*q),round(HEIGHT*q)))
    out=Image.new('RGB',(x1-x0,y1-y0),DARK)
    g=ImageDraw.Draw(out)
    def xy(x,y):
        return round(x*q)-x0,round(y*q)-y0
    def ext(x,y,r,h=None):
        h=h or r
        return (*xy(x-r,y-h),*xy(x+r,y+h))
    g.rounded_rectangle((-x0,-y0,round(WIDTH*q)-x0-1,round(HEIGHT*q)-y0-1),radius=round(1.5*q),
                        fill=BASE,outline='#577084',width=max(1,round(q*.055)))
    for z in pcb.Zones():
        if z.GetIsRuleArea() or z.GetLayer()!=layer:
            continue
        assert not clip
        color=POUR[layer]
        if z.GetNetname().endswith('BUCK_12'):
            color='#be7754'
        out.paste(color,(0,0,out.width,out.height),mask_zone(pcb,z,q))
    vias=[]
    tracks=[]
    def tone(obj,normal):
        net=obj.GetNetname().rsplit('/',1)[-1]
        if not highlight:
            return normal
        if net in highlight:
            return ('#ffba65','#69cdd9','#e7798c','#d89cf5')[highlight.index(net)%4]
        return '#415771' if normal!=PAD else '#697480'
    for t in pcb.GetTracks():
        if isinstance(t,k.PCB_VIA):
            vias.append(t)
        elif t.GetLayer()==layer:
            tracks.append(t)
    for t in tracks:
        a,b=point(t.GetStart()),point(t.GetEnd())
        radius=t.GetWidth()/2e6
        c=tone(t,LINE[layer])
        g.line([xy(*a),xy(*b)],c,width=max(1,round(2*radius*q)))
        for x,y in (a,b):
            g.ellipse(ext(x,y,radius),fill=c)
    for v in vias:
        x,y=point(v.GetPosition())
        c=tone(v,VIA)
        g.ellipse(ext(x,y,v.GetWidth(F)/2e6),fill=c)
        g.ellipse(ext(x,y,v.GetDrillValue()/2e6),fill=DARK)
    for f in pcb.GetFootprints():
        for p in f.Pads():
            if not p.IsOnLayer(layer) or not p.GetNumber():
                continue
            x,y=point(p.GetPosition())
            a,b=as_mm(p.GetSize())
            if round(p.GetOrientationDegrees()/90)%2:
                a,b=b,a
            color=tone(p,PAD)
            if p.GetShape()==k.PAD_SHAPE_CIRCLE:
                g.ellipse(ext(x,y,a/2),fill=color)
            else:
                r=p.GetRoundRectCornerRadius()/1e6 if p.GetShape()==k.PAD_SHAPE_ROUNDRECT else 0
                g.rounded_rectangle(ext(x,y,a/2,b/2),radius=round(q*r),fill=color)
    for x,y in MOUNTS.values():
        g.ellipse(ext(x,y,3.50),outline='#608095',width=max(1,round(.055*q)))
        g.ellipse(ext(x,y,1.35),fill=DARK)
    if guide:
        ft=font(.59*q)
        for f in pcb.GetFootprints():
            x,y=point(f.GetPosition())
            g.text(xy(x,y),f.GetReference(),fill=CUE,font=ft,anchor='mm',
                   stroke_width=round(.08*q),stroke_fill=DARK)
    if area and not clip:
        x,y,r,d=area
        out=out.crop((*xy(x,y),*xy(r,d)))
    return out.resize((out.width//2,out.height//2),Image.Resampling.LANCZOS)


def main():
    from argparse import ArgumentParser
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('board',type=Path)
    ap.add_argument('destination',type=Path)
    ap.add_argument('--scale',type=int,default=24)
    ap.add_argument('--layers',default='Front,Return1,Logic,Bias,Return2,Back')
    ap.add_argument('--highlight',default='')
    ap.add_argument('--area')
    ap.add_argument('--guide',action='store_true')
    a=ap.parse_args()
    pcb=k.LoadBoard(str(a.board.resolve()))
    a.destination.mkdir(exist_ok=True,parents=True)
    select=a.layers.split(',')
    area=list(map(float,a.area.split(','))) if a.area else None
    assert set(select)<=set(NAME.values())
    for layer in LAYERS:
        if NAME[layer] in select:
            picture=render(pcb,layer,a.scale,area,a.highlight.split(',') if a.highlight else (),a.guide)
            picture.save(a.destination/(NAME[layer]+'.png'))


if __name__=='__main__':
    main()
