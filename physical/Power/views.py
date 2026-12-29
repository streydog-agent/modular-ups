"""Draw the committed KiCad copper and placements in board coordinates."""
from board import *
import cairo
from math import pi, cos, sin
from functools import lru_cache
import argparse


BACKGROUND = '#0c1725'
EDGE = '#a2b8c8'
DRILL = '#07111a'
PAPER = '#e3f1f1'
ACCENT = '#dcc567'
LAYERS = {F:'#fc9d76',B:'#81baff',I1:'#63bca4',I2:'#cea1ed',I3:'#79d9ce',I4:'#c1ce68'}
GROUPS = {
    'Return': ('#679fc1','PGND AGND'),
    'Battery': ('#76d698','PORT_P BAT_F LV_IN L_IN L1_IN L2_IN TEST_D PRE_R AUX_B'),
    'Converter': ('#e99260','HV_LOCAL CAP_P RES_HI RES_MID'),
    'Switch': ('#ef6c7e','SW1 SW2'),
    'Bus': ('#e2cb72','P1 OUT_AN OUT_F A_SRC B_SRC AUX_P BRICK_IN'),
    'Bias': ('#c3a1fb','V12_LOCAL V10_AUX V3V3 SYS5 VCCA_D'),
    'Kelvin': ('#7deee1','A1_K A2_K B1_K B2_K CSA_PROT CSB_PROT CSA2_PROT CSB2_PROT OUT_KP OUT_KN SNS_HI SNS_LO'),
}
NET = {name:col for col,names in GROUPS.values() for name in names.split()}


@lru_cache
def rgb(code):
    return tuple(int(code[i:i+2],16)/255 for i in (1,3,5))


def color(c,code,a=1):
    c.set_source_rgba(*rgb(code),a)


def text(c,s,x,y,size,col=PAPER,bold=False,align=0,angle=0):
    c.save()
    color(c,col)
    c.select_font_face('DejaVu Sans',cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    c.translate(x,y)
    c.rotate(angle*pi/180)
    x0,y0,w,h,_,_=c.text_extents(s)
    c.move_to(-x0-align*w,-y0-h/2)
    c.show_text(s)
    c.restore()


def line(c,width,points):
    c.set_line_width(width)
    for i,(u,v) in enumerate(points):
        (c.move_to if i==0 else c.line_to)(u,v)
    c.stroke()


def box(c,x,y,w,h,r=0):
    if r<=0:
        c.rectangle(x-w/2,y-h/2,w,h)
        return
    c.new_sub_path()
    for j,(dx,dy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        c.arc(x+dx*(w/2-r),y+dy*(h/2-r),r,j*pi/2,(j+1)*pi/2)
    c.close_path()


def pad(c,p):
    w,h = xy(p.GetSize())
    if round(p.GetOrientationDegrees()/90)%2:
        w,h=h,w
    r = 0
    if p.GetShape() in (pcb.PAD_SHAPE_CIRCLE,pcb.PAD_SHAPE_OVAL):
        r=min(w,h)/2
    elif p.GetShape()==pcb.PAD_SHAPE_ROUNDRECT:
        r=p.GetRoundRectCornerRadius()/1e6
    box(c,*xy(p.GetPosition()),w,h,r)


def copper(c,b,layer, *, fills=True, ids=False):
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    color(c,EDGE)
    c.rectangle(0,0,WIDTH,HEIGHT)
    c.set_line_width(.13)
    c.stroke()
    if fills:
        for z in b.Zones():
            if z.GetIsRuleArea() or z.GetLayer()!=layer:
                continue
            n=z.GetNetname().split('/')[-1]
            color(c,NET.get(n,LAYERS[layer]),.18 if n in {'PGND','AGND'} else .32)
            poly=z.GetFilledPolysList(layer)
            for i in range(poly.OutlineCount()):
                for chain in [poly.Outline(i)]+[poly.Hole(i,k) for k in range(poly.HoleCount(i))]:
                    for j,p in enumerate(chain.CPoints()):
                        (c.move_to if j==0 else c.line_to)(*xy(p))
                    c.close_path()
                c.fill()
    for t in b.GetTracks():
        if t.Type()==pcb.PCB_VIA_T or t.GetLayer()!=layer:
            continue
        n=t.GetNetname().split('/')[-1]
        color(c,NET.get(n,LAYERS[layer]),.94)
        line(c,t.GetWidth()/1e6,[xy(t.GetStart()),xy(t.GetEnd())])
    for p in b.GetPads():
        if p.IsOnLayer(layer):
            n=p.GetNetname().split('/')[-1]
            color(c,NET.get(n,LAYERS[layer]),.70)
            pad(c,p)
            c.fill()
        w,h=xy(p.GetDrillSize())
        if w or h:
            color(c,DRILL)
            if round(p.GetOrientationDegrees()/90)%2:
                w,h=h,w
            box(c,*xy(p.GetPosition()),w,h,min(w,h)/2)
            c.fill_preserve()
            color(c,EDGE)
            c.set_line_width(.06)
            c.stroke()
    for t in b.GetTracks():
        if t.Type()!=pcb.PCB_VIA_T:
            continue
        n=t.GetNetname().split('/')[-1]
        x,y=xy(t.GetPosition())
        color(c,NET.get(n,LAYERS[layer]))
        c.arc(x,y,t.GetWidth(F)/2e6,0,2*pi)
        c.fill()
        color(c,DRILL)
        c.arc(x,y,t.GetDrillValue()/2e6,0,2*pi)
        c.fill()
    if ids:
        for f in b.GetFootprints():
            if (B if f.IsFlipped() else F)!=layer:
                continue
            x,y=xy(f.GetPosition())
            text(c,f.GetReference(),x,y,.73,PAPER,True,.5)


def png(b,layer,path,window=(0,0,WIDTH,HEIGHT),scale=14,**kwargs):
    x,y,r,q=window
    s=cairo.ImageSurface(cairo.FORMAT_ARGB32,round((r-x)*scale),round((q-y)*scale))
    c=cairo.Context(s)
    color(c,BACKGROUND)
    c.paint()
    c.scale(scale,scale)
    c.translate(-x,-y)
    copper(c,b,layer,**kwargs)
    s.write_to_png(str(path))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pcb',type=Path)
    p.add_argument('directory',type=Path)
    p.add_argument('--window',type=float,nargs=4,default=(0,0,WIDTH,HEIGHT))
    p.add_argument('--scale',type=float,default=14)
    p.add_argument('--no-pours',action='store_true')
    p.add_argument('--layers',default='FB23')
    p.add_argument('--ids',action='store_true')
    args=p.parse_args()
    b=pcb.LoadBoard(str(args.pcb))
    args.directory.mkdir(parents=True,exist_ok=True)
    for key in args.layers:
        layer=CU['F1234B'.index(key)]
        png(b,layer,args.directory/(key+'.png'),args.window,scale=args.scale,
            ids=args.ids,fills=not args.no_pours)
