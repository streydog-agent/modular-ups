"""Two-board occupancy pressure. This is a placement screen, not an ECO."""
from collections import Counter
from math import ceil,floor
import numpy as np
from peer import data

# Trial rectangles include pads plus an assembly allowance. Extra copper at
# the SOT223 tail and all 2512 resistors still needs a thermal layout.
BOX={'0603':(2.5,1.5),'0805':(3.2,2.),'1206':(4.5,2.5),'2512':(9.,4.5),
     'SOT-323':(3.5,3.),'PowerDI-123':(4.5,2.8),'DCK-6':(3.5,3.),
     'DBV-5':(4.,4.),'DBV-6':(4.,4.),'SOT-23':(4.,4.),'DBZ-3':(4.,4.),
     'TSOT-23-6':(4.,4.),'DGS-10':(6.5,4.),'DCY-4':(11.,11.),
     'SC70-5':(3.5,3.),'DCU-8':(4.5,3.5),'VSSOP-8':(4.5,3.5),
     'DCK-5':(3.5,3.),'SOIC-8':(7.5,6.),'DPAK':(12.,8.),
     'RHF-24':(6.,6.),'TSSOP-14':(7.5,6.),'DIP4 SMD Form B':(12.,7.),
     'D2PAK':(17.,12.),'TDSON-8':(7.,6.)}


def lots():
    seated={x['ref'] for x in data('../mechanical/reports/StationCoverage.csv')}
    cans={r['member'] for r in data('../mechanical/materials/reports/Damping.csv')
          if r['stock']=='GYC1K560MCW1GS'}
    assert cans=={'Boost1','Boost2','LocalC1','LocalC2'}
    for tag,page in (('B1','Bridge'),('M1','Sense')):
        base='../electronics/distribution/'
        parts={r['Ref']:r for r in data(base+'SharedStation/'+page+'Parts.csv')}
        for item in data(base+'Assembly/'+page+'Delta.csv'):
            if tag=='M1' and item['Sheet'] not in ('SensePeak','SenseHalt'):
                continue
            if item['Action']!='ADD':
                continue
            ref=item['Ref']
            p=parts[ref]
            if ref in seated or p['Package']=='Vibration':
                assert ref in ('R581','C552','C553','C554','C555') and tag=='B1'
                continue
            yield item['Board'],tag,ref,p['Package'],*BOX[p['Package']]


def area():
    info=data('../mechanical/reports/StationArea.csv')
    for board in ('Power','Control'):
        rows=[r for r in info if r['face'][0]==board[0]]
        assert len(rows)==2
        load=sum(float(r['sum_rectangles_mm2']) for r in rows)
        laminate=sum(float(r['laminate_mm2']) for r in rows)
        for tag in ('B1','M1'):
            parts=[(a,b) for pupil,layer,_,_,a,b in lots() if pupil==board and layer==tag]
            extra=sum(a*b for a,b in parts)
            load+=extra
            yield board,tag,len(parts),extra,load,laminate,100*load/laminate,'excludes_archive_bodies'


def spaces(board,screen):
    # 0.5 mm cells fully inside a simple subset of the actual outline. Axial
    # projection at 2.1 mm plus closure, both faces. No cuts or moves.
    x,y=np.meshgrid(np.arange(.25,86,.5),np.arange(.25,168,.5))
    def rect(x0,y0,x1,y1):
        return (x>=x0+.25)&(x<=x1-.25)&(y>=y0+.25)&(y<=y1-.25)
    if board=='Power':
        # Preserve the central fork (x=26…60 up to y=107).
        inside=(rect(9.5,107.5,76.5,162.5)|rect(9.5,78.5,25.5,108.)|
                rect(60.5,78.5,76.5,108.)|rect(58.5,17.5,76.5,73.)|rect(64.5,73,76.5,78.5))
        faces=(90.5,88.9)
    else:
        inside=rect(8.5,25.5,77.5,130.5)
        faces=(15.6,14.)
    result=[]
    for i,base in enumerate(faces):
        free=inside.copy()
        def erase(u,v,r,t):
            # Round outwards. 0.25 mm horizontal exclusion.
            x0,x1=max(0,floor(2*u-.5)),ceil(2*r+.5)
            y0,y1=max(0,floor(2*v-.5)),ceil(2*t+.5)
            free[y0:y1,x0:x1]=False
        for r in data('../mechanical/reports/StationHoles.csv'):
            if r['board']==board:
                a,b,w,h=(float(r[k]) for k in ('x','y','width','depth'))
                erase(a-w/2,b-h/2,a+w/2,b+h/2)
        for source in ('reports/StationFit','materials/reports/Damping'):
            for r in data('../mechanical/'+source+'.csv'):
                if r['member'] in ('DP2_'+board,'DP2_'+board+'_Lands'):
                    continue
                a,b,c,d,e,f=(float(r[k]) for k in ('x0','y0','z0','x1','y1','z1'))
                if max(d,e)<=0 or a>86 or b>168:
                    continue
                if (i==0 and (f<=base or c>=base+2.55)) or (i==1 and (c>=base or f<=base-2.55)):
                    continue
                vol=(d-a)*(e-b)*(f-c)
                if screen=='blocks' and float(r.get('mm3',vol))<.998*vol:
                    continue
                erase(a,b,d,e)
        result.append(free)
    return x,y,result


def occupancy():
    items=list(lots())
    for board in ('Power','Control'):
        pending=[q for q in items if q[0]==board]
        for screen in ('blocks','all_bounds'):
            x,y,fields=spaces(board,screen)
            area0=sum(int(a.sum()) for a in fields)/4
            for tag in ('B1','M1'):
                parts=[q for q in pending if q[1]==tag]
                mm=sum(a*b for *_,a,b in parts)
                # Independent maximum count by available cells, before spacing,
                # shape, routing, cross-face access, heating and keep-outs.
                # The block-only and all-bounds models intentionally bracket
                # omitted bodies vs hollow envelopes.
                cells=sorted(ceil(a*2)*ceil(b*2)/4 for *_,a,b in parts)
                used=0.
                n=0
                for a in cells:
                    if used+a<=max(0.,area0):
                        used+=a
                        n+=1
                yield board,screen,tag,len(parts),mm,sum(cells),area0,n,len(parts)-n,'no_seats_granted'
                area0-=sum(cells)


def proximity():
    for board,ref,xy in [('Power','R591',(47.475,121.)),('Power','R592',(23.475,121.)),
                         ('Control','R501',(63.,102.5)),('Power','J580',(50.75,109.))]:
        x,y,fields=spaces(board,'blocks')
        for radius in (5,10,20):
            selected=((x-xy[0])**2+(y-xy[1])**2<=radius*radius)
            dims=[int((a&selected).sum())/4 for a in fields]
            yield board,ref,*xy,radius,*dims,'no_assigned_site'
