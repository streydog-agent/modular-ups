"""Plot actual X2 flash locations against land positions and unrounded CAD vias."""
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas
import json

import drawing as d
from boards import HERE, OUT, ATLAS, table, write
from cam import read_cam, stencil


def generate():
    scenes = json.loads((ATLAS/'data.js').read_text().split('=',1)[1].rstrip(';\n'))
    raw = table(HERE/'OpenLinks.csv')
    actual = {n:read_cam(OUT/n/'cam',n)[0] for n in scenes}
    w,h = landscape(A3)
    d.c = c = Canvas(str(HERE/'Stencil.pdf'),pagesize=(w,h),pageCompression=1,invariant=1)
    c.setTitle('PCBA-01 | Inhibit and exposed pad review')
    for page,title,sub in [(1,'Open links','32 copper pads   /   30 suppressed paste flashes   /   2 originally bare pads'),
                           (2,'Thermal lands','20 vias at exposed pads   /   2 rear ICs   /   1 brake FET')]:
        d.box(0,h-10,w,10,d.accent)
        d.label(34,h-40,'MODULAR UPS     /     STENCIL REVIEW     /     PCBA-01',10,'Bold',d.accent)
        d.label(34,h-78,title,27,'Bold')
        d.label(w-35,h-40,'HOLD     /     NO STENCIL ORDER',12,'Bold',d.red,'right')
        d.label(35,h-104,sub,12,'Body',d.soft)
        d.stroke(35,h-122,w-35,h-122,d.line)
        d.stroke(35,51,w-35,51,d.line)
        d.label(35,29,'FRONT PROJECTION ON BOTH SIDES     /     GOLD = LAND     /     GREEN = PASTE     /     RED = DRILL     /     mm     /     DO NOT SCALE',10,'Mono',d.soft)
        d.label(w-35,29,f'{page}   /   2',10,'Bold',d.ink,'right')
        if page==1:
            d.label(35,h-150,'Every break must remain open. No fitted part, bridge, paste or injection. Check electrical isolation separately before release.',12,'Body')
            for i,(n,r) in enumerate(dict.fromkeys((row['board'],row['ref']) for row in raw)):
                item=scenes[n]['items'][r]
                x=35+i%4*282
                y=h-179-i//4*151
                face='F' if item['side']=='top' else 'B'
                flashes=[stencil(f) for f in actual[n][face+'.Paste'] if f[0]==r]
                assert not flashes
                d.box(x,y-137,273,135,'#F3F6F8')
                d.label(x+10,y-20,n+'  /  '+r,12,'Bold')
                d.label(x+258,y-20,face+'.Cu',10,'Bold',d.accent,'right')
                d.label(x+10,y-121,'u %g   v %g'%(item['u'],item['v']),9,'Mono',d.soft)
                before=sum(int(a['raw_paste']) for a in raw if (a['board'],a['ref'])==(n,r))
                d.label(x+258,y-121,f'{before} to 0 flashes',9,'Bold',d.red,'right')
                for pin,net,u,v,a,b,*_ in item['pads']:
                    px=x+55+(u-item['u'])*23
                    py=y-67-(v-item['v'])*23
                    d.box(px-a*11.5,py-b*11.5,a*23,b*23,'#E9B663')
                    d.label(px,py-3,pin,9,'Bold',d.ink,'center')
                    d.label(x+105,y-48-int(pin)*14,pin+'  '+net.lstrip('/'),9,'Mono')
        else:
            details = [('Power','U501','B','49',4.6,16,'One full 4.60 mm square paste aperture on a 6.50 mm land. Develop a segmented stencil and void limits with the supplier.'),
                       ('Control','U1802','B','33',3.45,4,'Nine 0.93 mm square envelopes on a 3.45 mm land. Require planar fill and copper caps. Verify actual stencil transfer and wetting.'),
                       ('Power','Q7801','F','5',4.7,0,'Twelve 0.90 mm square envelopes over the drain plus four toe lands. Confirm mask web, paste coverage and TDSON mapping.')]
            via_rows=[]
            for i,(n,r,face,pin,edge,nvia,note) in enumerate(details):
                x=35+377*i
                y=h-158
                item=scenes[n]['items'][r]
                d.label(x,y,n+'  /  '+r+'  /  '+face+'.Cu',16,'Bold')
                d.label(x,y-25,'Pad '+pin+'    ·    '+str(nvia)+' vias in opening',11,'Bold',d.accent)
                cx,cy=x+174,y-225
                sc=29 if r=='U501' else 48 if r=='U1802' else 45
                def xy(u,v):
                    return cx+(u-item['u'])*sc,cy-(v-item['v'])*sc
                d.box(x,y-403,351,350,'#F3F6F8')
                for num,net,u,v,dx,dy,*_ in item['pads']:
                    px,py=xy(u,v)
                    d.box(px-dx*sc/2,py-dy*sc/2,dx*sc,dy*sc,'#E9B663')
                for f in actual[n][face+'.Paste']:
                    ref,a,b,dx,dy=stencil(f)
                    if r!=ref:continue
                    px,py=xy(a/1e6-item['x0'],b/1e6-item['y0'])
                    d.box(px-dx*sc/2e6,py-dy*sc/2e6,dx*sc/1e6,dy*sc/1e6,'#42B299')
                count=0
                for net,u,v,diameter,drill,a,b in scenes[n]['vias']:
                    if (face=="B" and b!=len(scenes[n]["layers"])) or (face=="F" and a!=1):continue
                    if abs(u-item['u'])>edge/2 or abs(v-item['v'])>edge/2:continue
                    count+=1
                    d.dot(*xy(u,v),sc*drill/2,d.red)
                    via_rows.append((n,r,pin,u,v,net,a,b,diameter,drill,'HOLD'))
                assert count==nvia,(r,count)
                d.paragraph(x,y-431,note,336,11.5)
            write(HERE/'Exposed.csv','board ref pin u_mm v_mm net first last land_mm drill_mm release',via_rows)
            d.label(35,111,'These views show flash bounding boxes. Corner radii and custom shapes are simplified. Inspect the X2 plots for exact geometry.',11,'Body',d.soft)
            d.label(35,86,'The paste plots retain native thermal windows. Via caps, foil thickness, thermal process and acceptance criteria have no approval.',11,'Bold',d.red)
        c.showPage()
    c.save()


if __name__=='__main__':
    generate()
