"""Mechanical placement drawings generated directly from installed geometry."""
from collections import Counter
from assemble import D,bounds,rows
from sections import Sheet,INK,BLUE,AMBER,RULE,TEXT
from station_deck import DECK,GAPS
from jointviews import section

OUT=D.parent/'views'
LAYER='#EDF4F5'
GREY='#B8C7CD'
GOLD='#DBA136'
TRIAL='#14807A'
RAW='#286197'
REQUEST='#7867AB'
SPACE='#F7C8B6'


def views(a,scene,record):
    sheet=Sheet('STATION    /    55    /    01',
                'Two substrates, four occupied faces',
                'Look through the stack from +Z. +X points right and +Y points rearward. '
                'A box includes its assembly allowance. No trace or footprint release.',
                1600,1030)
    for i,(color,name) in enumerate(((GREY,'Retained'),(TRIAL,'New trial'),(RAW,'Tap'),
                                    (REQUEST,'RFQ'),(GOLD,'Land / route'),(SPACE,'Keep clear'))):
        x=44+i*248
        sheet.box(x,161,25,15,color)
        sheet.text(x+34,174,name,15,TEXT,bold=True)
    scale=4.20
    models={r['ref']:r for r in rows(D/'Components.csv')}
    labels={'CT':'Control   /   B.Cu','CB':'Control   /   F.Cu',
            'PT':'Power   /   F.Cu','PB':'Power   /   B.Cu'}
    for col,(deck,(z,sign)) in enumerate(DECK.items()):
        project=labels[deck].split()[0]
        base=42+383*col
        sx=lambda x:base+(x-1.5)*scale
        sy=lambda y:915-(y-9)*scale
        if col:
            sheet.line(base-6,202,base-6,947,RULE)
        sheet.text(base+4,218,deck,19,BLUE,bold=True)
        sheet.text(base+48,218,labels[deck],17,INK,bold=True)
        sheet.text(base+352,218,f'Z {z:g}',15,TEXT,'end')
        for y in (25,50,75,100,125,150):
            sheet.line(base+21,sy(y),sx(81),sy(y),RULE,.8,'3 6')
            sheet.text(base+17,sy(y)+4,y,11,TEXT,'end')
        q=scene.shapes['DP2_'+project]
        sheet.section(q,'Z',z-sign*.8,sx,sy,LAYER,1.30)
        for n,_,x,y,u,v in GAPS:
            if n==project:
                sheet.box(sx(x),sy(v),scale*(u-x),scale*(v-y),SPACE)
        for key,r in models.items():
            if r['board']!=project or r['face']!=labels[deck].split()[-1]:
                continue
            k='DP2_'+key
            if k not in scene.bb:
                continue
            x,y,_,u,v,_=scene.bb[k]
            sheet.box(sx(x),sy(v),scale*(u-x),scale*(v-y),GREY,'#8299A5',.6)
            if u-x>=10 and v-y>=4.8:
                sheet.text((sx(x)+sx(u))/2,(sy(y)+sy(v))/2+4,key,10,INK,'middle',True)
        for p in scene.shapes['DP2_'+project+'_Lands'].Solids:
            if abs(p.CenterOfMass.z-z)>.10:
                continue
            x,y,_,u,v,_=bounds(p)
            sheet.box(sx(x),sy(v),scale*(u-x),scale*(v-y),'none','#BD8536',.65)
        count=0
        for key,(f,x,y,w,d,h,turn) in sorted(a.board_sites.items()):
            if f!=deck:
                continue
            count+=1
            r=a.sites[key]
            color=(GOLD if r.basis.startswith('DNP') else REQUEST if r.maker=='OPEN'
                   else RAW if r.basis.startswith('S4') else TRIAL)
            sheet.box(sx(x),sy(y+d),scale*w,scale*d,color,'white',.45)
            if w>=5.5 and d>=2.8:
                t=min(9,scale*w/(.74*len(key)))
                sheet.text(sx(x+w/2),sy(y+d/2)+t*.32,key,t,'white','middle',True)
        for k,(f,x,y,u,v,h,why) in a.handoffs.items():
            if f==deck:
                sheet.box(sx(x),sy(v),scale*(u-x),scale*(v-y),GOLD,'#AE7435',.6)
        if deck=='CT':
            sheet.box(sx(66.55),sy(130.45),2.7*scale,2.7*scale,GOLD)
        if deck=='PB':
            for k in ('LocalHV_LOCAL','LocalPGND'):
                s=scene.shapes[k]
                sheet.section(s,'Z',88.80,sx,sy,GOLD,.5)
        for x in (10,30,50,70):
            sheet.text(sx(x),927,x,11,TEXT,'middle')
        sheet.text(base+4,957,f'{count} additions',15,BLUE,bold=True)
        sheet.text(base+352,957,'Front  ↓',14,TEXT,'end')
    sheet.finish(OUT/'StationDecks.svg',record)


def sections(a,record):
    sheet=Sheet('STATION    /    55    /    02',
                'From the battery bay to the converter',
                'Sections face the rear. Each section keeps the same station coordinates and includes the optional damping carriers.',
                1800,1100)
    data=[
        (32.35,'Pack and backup disconnects',
         ('Paired axial sleeves, left of K90008',
          'Two 35 mm contact bays over the post shunt',
          'Upper starter feeds below the fan shelf')),
        (115.7,'Control, branch and damping',
         ('J104.2 and the formed return lie forward of this cut',
          'Two HV candidates below Power, valves toward −Y',
          'Independent NC and test terminals on the split saddle')),
        (146.1,'Inductors and upright reservoir',
         ('L502 and L501 on the lower face of Power',
          'Laminated return beside C502, vent toward +Z',
          'R502 carrier and separate taps at the B wall'))]
    items=[p for k,p in sorted(a.parts.items()) if not k.endswith('_Lands')]
    for i,(y,title,notes) in enumerate(data):
        x0=42+i*578
        if i:
            sheet.line(x0-9,160,x0-9,1014,RULE)
        sheet.text(x0,183,'0'+str(i+1),19,BLUE,bold=True)
        sheet.text(x0+44,183,title,19,INK,bold=True)
        sheet.text(x0,216,'Y = '+str(y),16,TEXT)
        fx,fz=section(sheet,items,'Y',y,x0+10,252,532,615,43,56,5.35)
        sheet.hdim(fx(0),fx(86),244,fz(105),'86 pitch')
        for z in (0,14,50,90.5,112):
            sheet.text(x0+28,fz(z)+4,str(z),12,TEXT,'end')
            sheet.line(x0+31,fz(z),x0+43,fz(z),INK,.9)
        for j,n in enumerate(notes):
            sheet.text(x0,910+34*j,str(j+1),15,BLUE,bold=True)
            sheet.text(x0+26,910+34*j,n,16,TEXT)
    sheet.finish(OUT/'StationSections.svg',record)


def draw(a,scene,record):
    views(a,scene,record)
    sections(a,record)
