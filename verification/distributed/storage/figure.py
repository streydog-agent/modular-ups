"""Render selected traces as a standalone accessible SVG without external assets."""
from html import escape


def chart(feeds,loss,isolated):
    navy='#142e44'
    blue='#165aab'
    teal='#00776f'
    red='#b84129'
    muted='#476179'
    s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 866" role="img" aria-labelledby="title desc">',
       '<title id="title">A disconnected export stresses the local station first</title>',
       '<desc id="desc">Four conditional trials. Three sources rejecting 450 W, one station opening with no C502, the same event through current extinction, and inverter voltage following complete source loss.</desc>',
       '<rect width="1280" height="866" fill="#f1f5f8"/>',
       '<g font-family="DejaVu Sans, sans-serif">']
    def label(x,y,t,size=16,color=navy,anchor='start',weight=400):
        s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{escape(t)}</text>')
    def line(x,y,a,b,color,width=1,pattern=''):
        s.append(f'<path d="M{x:.2f} {y:.2f} L{a:.2f} {b:.2f}" fill="none" stroke="{color}" stroke-width="{width}" {pattern}/>')
    label(32,43,'What happens when power has nowhere to go?',30,weight=700)
    label(34,75,'Three 600-count stations  /  47.6 V reference  /  conditional calculations  /  no operating authorization',18,muted)
    def panel(x,y,title,legend,xt,yt,units,curves,guides):
        s.append(f'<rect x="{x}" y="{y}" width="602" height="340" rx="10" fill="white"/>')
        label(x+21,y+32,title,20,weight=700)
        shift=x+20
        for color,name in legend:
            line(shift,y+58,shift+22,y+58,color,3)
            label(shift+29,y+63,name,15,color)
            shift+=len(name)*8.65+58
        a,b=x+61,x+581
        c,d=y+88,y+275
        xp=lambda u:a+(u-xt[0])/(xt[-1]-xt[0])*(b-a)
        yp=lambda v:d-(v-yt[0])/(yt[-1]-yt[0])*(d-c)
        for t in xt:
            line(xp(t),c,xp(t),d,'#e8eef3')
            label(round(xp(t)),d+23,str(t),15,muted,'middle')
        for t in yt:
            line(a,yp(t),b,yp(t),'#d6e0e8')
            label(a-8,round(yp(t))+5,str(t),15,muted,'end')
        label((a+b)/2,d+49,units,15,muted,'middle')
        for val,name in guides:
            height=yp(val)
            line(a,height,b,height,red,1.6,'stroke-dasharray="7 6"')
            label(a+6 if len(guides)==1 else b-3,round(height)-6,name,14,red,'start' if len(guides)==1 else 'end',600)
        for color,wave,idx in curves:
            poly=' '.join(f'{xp(p[0]):.1f},{yp(p[idx]):.1f}' for p in wave if p[0]<=xt[-1])
            s.append(f'<polyline points="{poly}" fill="none" stroke="{color}" stroke-width="2.6" stroke-linejoin="round"/>')
    q=isolated['600 no C502']
    panel(26,101,'Load removed  /  local crest, V',[(blue,'Six aged cans'),(teal,'One can open')],
          [0,.5,1,1.5,2,2.5,3,3.5],[48,49,50,51,52,53],'Time after removal (ms)',
          [(blue,feeds['endurance'],3),(teal,feeds['one open'],3)],[(51.760183,'Early OVPA proxy')])
    panel(652,101,'Export opens with C502 absent  /  voltage, V',[(blue,'HV_LOCAL'),(teal,'OVPA input referred')],
          [0,20,40,60,80,100,120],[48,50,52,54,56,58],'Time after isolation (µs)',
          [(blue,q,1),(teal,q,2)],[(55.018,'Late pickup')])
    panel(26,457,'Same event  /  winding current, A',[(blue,'L501'),(teal,'L502')],
          [65,70,75,80,85,90,95,100,105],[0,3,6,9,12,15],'Time after isolation (µs)',
          [(blue,[p for p in q if p[0]>=65],4),(teal,[p for p in q if p[0]>=65],5)],[])
    panel(652,457,'All sources lost  /  minimum over 128 angles, V',
          [(blue,'Bank'),(teal,'Inverter pins, 60 mΩ')],[0,2,4,6,8,10,12],[38,40,42,44,46,48],
          'Time after loss (ms)',[(blue,loss,2),(teal,loss,1)],[(45,'Alarm edge'),(41,'Shutdown edge')])
    label(31,826,'Top left assumes stale delivery throughout. Top right samples the native trip every 0.2 µs. Values at the dashed lines are',16,muted)
    label(31,850,'detection estimates. Use the peak and duration tables for component limits. Actual thermal and electrical margins are open.',16,muted)
    return '\n'.join(s+['</g>','</svg>',''])
