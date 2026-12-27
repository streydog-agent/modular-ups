"""Controller allocation at the occupied six-way joint. Millimetres, no power.

Replace the temporary selector and witness volumes. Follow the proposed packages
from the circuit registers. Keep one shared two-face host for the witness and
the LOW VOLTAGE side of the meter only. Never route line voltage into this deck.
"""
import argparse
from dataclasses import replace
import subprocess
import sys

from assemble import D, App, Part, Piece, V, rows, bounds, positive
from fitcheck import Scene, report, save, readback, REOPEN
from jointparts import (block, join, Interface, X, Y, Z, NAVY, TEAL, ARCTIC,
                        STEEL, RED, GOLD, ROSE, LIME, VIOLET, GRAPHITE, BRASS)
from joint import ROOT, local_context, prepare
from jointproof import collisions
from loom import Loom
from slider import commutation
import startup

MODEL = D.parent/'Selection.FCStd'
HEAD = ROOT/'electronics/distribution/SharedHead'
COORD = 'X0 Y0 Z0 X1 Y1 Z1'
RELIEF = 'JB_Block', 'JB_Collet'
RETIRED = ('InterposerHigh','InterposerShort','InterposerFront',
           'Finder','Transfer','Run','Fuse','Verify')
CARRIED = {'U91001':'CS_U91001', 'C91001':'CS_C91001A CS_C91001B CS_C91001C CS_C91001D',
           'C91003':'CS_C91003A CS_C91003B', 'F2101':'MECH_Distribution',
           'R2101':'MECH_Distribution001'}
FACES = {'BeamRear':'InterposerHigh InterposerShort', 'BeamFront':'InterposerFront',
         'RiserTop':'Run', 'RiserBase':'Run', 'Sleeve':'Fuse', 'Upper':'Transfer'}


def table(name, columns, data, record):
    report(D/('Selection'+name+'.csv'), columns, data, record)


class Head:
    """Use the same local datum in the complete controller and the detail view."""
    def __init__(self, stock):
        self.stock = stock.copy()
        self.new, self.changes, self.positions = {}, [], []
        for k in RETIRED:
            del self.stock[k]
        # Height to 47.70 is needed all the way from 51.20, including the
        # short solid lip before the existing open rebate at Y52.
        for k in RELIEF:
            self.trim(k,block(-26.2,50.8,39,-10.35,52.01,47.7),'Interposer flex exit')
        self.packages(stock)
        self.witness()
        self.wire()
        # Small relief in the branch allocation only. Keep independent
        # hardware and actual upper meter space in the collision scene.
        for a in ((-39,44.25,61.60,-28.45,84,65.01),
                  (-32.1,44.8,17.4,-28.5,87.75,56.25),
                  (-31.7,79.5,22.85,-28.5,109.1,37.55),
                  (-31.7,108.9,32.8,-28.5,134,37.55),
                  (-44.5,68.3,17.4,-31.9,73.7,19.5)):
            self.trim('MECH_Reserved006',block(*a),'Insulated selector and return tails')
        for k in ('SenseP','SenseN'):
            # Drill only the two local channels through the former allowance.
            start = self.loom.ends[k][0]
            path = self.loom.axes[k]
            section = Part.Wire(Part.makeCircle(.72,start,Z))
            self.trim('MECH_Reserved002',path.makePipeShell([section],True,False),
                      'Protected witness channel '+k)
        assert self.stock['MECH_Reserved002'].shape.Volume > 8600

    def trim(self,k,s,name):
        p = self.stock[k]
        q = p.shape.cut(s).removeSplitter()
        assert q.isValid() and 0 < q.Volume < p.shape.Volume
        self.stock[k] = replace(p,shape=q)
        self.changes.append([k,name,*bounds(s),round(p.shape.Volume,4),round(q.Volume,4)])

    def add(self,k,f,label,s,c=TEAL,gauge=''):
        assert k not in self.stock and s.isValid() and len(s.Solids), k
        self.new[k] = self.stock[k] = Piece('Head',f,k,label,c,s,gauge)

    def packages(self, stock):
        pins = {r['Ref']:r for r in rows(HEAD/'TransferPins.csv')}
        def assign(ref,host,keys):
            r = pins.pop(ref)
            for k in keys.split():
                assert k in self.stock
            self.positions.append([ref,r['Sheet'],r['MPN'],r['Package'],host,keys])
        self.add('Riser','RUN carrier','RUN • 1.20 relay control laminate',
                 block(-28,84,23.35,-8,132,24.55),TEAL)
        for r in rows(ROOT/'verification/transfer/Placements.csv'):
            k,f = r['ref'],r['host']
            assert r['status']=='HOLD' and float(r['authorized_J'])==0
            s = block(*(float(r[a]) for a in COORD.split()))
            assert pins[k]['Package']==r['package'],k
            if k=='K2501':
                assert bounds(s)==(-24.,53.5,16.8,-11.,83.,44.3)
                # The bounding field includes the lead projections. Resolve
                # these separately to avoid routing through a real terminal.
                self.add(k,'Relay','K2501 • force-guided body gauge',
                         block(-24,53.5,16.8,-11,83,41.8),GRAPHITE,r['package'])
                leads = []
                for x,i in ((-21.25,'1'),(-13.75,'2')):
                    for y,j in ((56.25,'A'+i),(71.25,i+'2'),(76.25,i+'1'),(81.25,i+'4')):
                        name = k+'_'+j
                        self.add(name,'Relay',k+'.'+j,block(x-.5,y-.2,41.8,x+.5,y+.2,44.3),
                                 GOLD,'Lead position and trim trial only')
                        leads.append(name)
                assign(k,f,' '.join([k]+leads))
                continue
            # Preserve old reservations as a regression. Explicitly record
            # the relay and any package which needed additional height.
            fill = sum(s.common(stock[slot].shape).Volume for slot in FACES[f].split()
                       if positive(bounds(s),bounds(stock[slot].shape)))
            assert abs(fill-s.Volume)<1e-5, (k,s.Volume,fill)
            color = {'U':NAVY,'D':VIOLET,'Q':GRAPHITE,'F':ROSE}.get(k[0],BRASS)
            self.add(k,f,k+' • '+r['package'],s,color,pins[k]['MPN'])
            assign(k,f,k)
        # The old Cincon pad audit skips R2504. Preserve two unused lands
        # on the actual interposer beside the two other DNP bypasses.
        self.add('R2504','BeamRear','R2504 • leave open',
                 block(-40.8,37.45,63.6,-38.2,37.85,65.0),GOLD,'DNP lands')
        assign('R2504','BeamRear','R2504')
        for k,body in CARRIED.items():
            assign(k,'Occupied input',body)
        assert not pins and len(self.positions)==393

    def witness(self):
        sizes = {r['package']:(float(r['x_mm']),float(r['y_mm']))
                 for r in rows(ROOT/'verification/tap/Area.csv') if r['scope']=='Head'}
        heights = {'0603':1.10,'1206':2.0,'SOT-23-3':1.5,'SSOP-8':1.8,
                   'VSSOP-8':1.3,'TSSOP-14':1.5,'SOIC-16-WB':2.9}
        pins = {r['Ref']:r for r in rows(HEAD/'WitnessPins.csv')}
        hw = {r['Ref']:r for r in rows(HEAD/'Parts.csv') if r['Sheet']=='TapWitness'}
        # Local u,v in the 24 x 37 rectangle. The four eyelets accept
        # insulating split posts, independent of the isolated lands.
        def box(x,y,z,u,v,w):
            return block(x-53.5,y+84,z,u-53.5,v+84,w)
        card = box(0,0,70.9,24,37,72.1)
        for i,(u,v) in enumerate(((1.8,1.8),(22.2,1.8),(1.8,35.2),(22.2,35.2)),1):
            def peg(z,r,h):
                return Part.makeCylinder(r,h,V(u-53.5,v+84,z))
            card = card.cut(peg(70,.95,3))
            post = join(peg(65,1.45,5.90),peg(70.90,.82,1.20),peg(72.10,1.45,.85))
            self.add('Support'+str(i),'Monitor','Insulated mount '+str(i),post,
                     STEEL,'Staked on branch carrier')
        self.add('Witness','Monitor','Witness and low-energy metering • 1.20',card,TEAL)
        self.add('Meter','Meter','Isolated receiver and grant • downstream signals only',
                 box(.9,13,66.80,23.1,31.45,70.90),VIOLET,'Rectangular parts allowance')
        self.add('ColdPort','Meter','P2, supplies, pressure and isolated meter transfer',
                 box(3.85,31.95,67.1,20.15,36.25,70.90),ARCTIC,'16 soldered 1 pitch tails')
        self.add('Barrier','Meter','No rear copper, vias or components below the raw domain',
                 box(.9,3.65,70.5,23.1,12.50,70.9),STEEL,'0.4 dielectric screen')
        self.add('Heat','Meter','Isolated heat spread and bond allowance',
                 box(1.5,13.5,66.1,22.5,31,66.8),BRASS,'0.70 one-sided common plane')
        self.add('LeadP','Monitor','START_P • witness takeoff',
                 box(15.8,.85,72.1,17.65,3.55,72.8),RED)
        self.add('LeadN','Monitor','START_N • witness takeoff',
                 box(18.3,.85,72.1,20.15,3.55,72.8),GRAPHITE)
        def place(k,u,v,turned=False):
            kind = pins.pop(k)['Package']
            a,b = sizes[kind][::(-1 if turned else 1)]
            raw = k in protected
            if k!='U97300':
                assert v+b<=8.55 if raw else v>=12.75, k
            self.add(k,'Witness top',k+' • '+kind,box(u,v,72.1,u+a,v+b,72.1+heights[kind]),
                     NAVY if k.startswith('U') else ROSE if raw else GOLD,kind)
            self.positions.append([k,'TapWitness',hw[k]['Candidate_MPN'],kind,
                                   'Isolation' if k=='U97300' else 'Raw' if raw else 'P2',k])
        protected = {'R9682','C97307','C97308',*['R9730'+str(i) for i in range(4)],
                     *['C9730'+str(i) for i in range(4)]}
        place('U97300',6.25,4.5,True)
        place('R9682',18.4,3.95)
        place('C97302',1,3.95)
        place('C97303',1.1,6.9)
        place('C97307',18.5,6.9)
        for i,k in enumerate(('C97300','C97301','C97308','R97302','R97303','R97301','R97300')):
            place(k,3.8+1.65*i,1.0,True)
        place('U97312',.95,12.9,True)
        place('U97311',18.5,13.4)
        place('U97310',1,18.8)
        place('U97322',8.95,18.8)
        place('U97323',17,18.8)
        place('U97324',1,25.15)
        place('U97325',6,25.15)
        free = [(11+2.87*i,25.15+1.81*j,False) for j in range(4) for i in range(4)]
        free += [(1+1.67*i,30,True) for i in range(6)]
        free += [(3.9+1.8*i,33.55,True) for i in range(8)]
        del pins['J97350']
        assert len(free)==len(pins)==30
        for k,site in zip(list(pins),free,strict=True):
            place(k,*site)
        assert not pins

    def wire(self):
        v = self.loom = Loom()
        x = -18.30
        v.sweep('Flex','26 × LV','CS_Beam','Riser',
                [(x,37.68,54.35),(x,37.68,47.23),(x,83.48,47.23),
                 (x,83.48,24.92),(x,90.6,24.92)],4,13,.32,X)
        for i,(net,x,y,t,l) in enumerate((('START_P',-36.5,81.6,44.92,-21),
                                          ('START_N',-31.25,73.7,49.25,-14)),1):
            z = 62.75
            blade = 'Seat'+str(i)
            key = 'Start'+str(i)
            v.sweep(key,net,blade,'CS_Beam',
                    [(-28.85,y,z),(x,y,z),(x,t,z),(l,t,z),(l,37.6,z)],2.25,1.4,3.8,Z)
            v.add(blade,net,block(-28.85,y-1.9,62.05,-27.65,y+1.9,65),
                  'JB_Braid'+str(i)+'Pad',key)
        for net,x,y,x1,z1,z2 in (('RUN_IN',-15,47.65,-26.05,32.5,16.5),
                                  ('P2',-22,43.65,-28.9,37.5,20.2)):
            z,yy = 45.25,86.25
            pts = [(x,37.55,z),(x,y,z),(x,y,z1),(x1,y,z1),(x1,y,z2),
                   (x1,yy,z2),(x,yy,z2),(x,yy,23.2)]
            v.sweep('Feed'+net,net,'CS_Beam','Riser',pts,1.85,2.45,1.25,X)
        for k,n,z,x,w,t,yp,za,r,ye in (
                ('PulseData','7 + 2 signal',79.65,-21.5,9.2,1.10,42.22,87.05,1.75,104.5),
                ('PulseBars','4 pulse',77.35,-21.5,7.2,1.00,44.05,85.38,2.05,95.2)):
            v.sweep(k,n,'CS_Beam','Upper exit',[(x,37.6,z),(x,yp,z),(x,yp,za),(x,ye,za)],
                    r,w,t,X)
        # Two independent NC pilot sleeves use different front pads, not
        # the 26-way return referenced tail. Stay below the flex.
        for k,x,x1,y,yt in (('21',-25.25,-27.0,48.4,76.25),('22',-23.8,-25.7,46.8,71.25)):
            v.sweep('Mirror'+k,'MIRROR_HI' if k=='21' else 'RUN_OPEN','CS_Beam','K2501_'+k,
                    [(x,37.60,57.75),(x,40.55,57.75),(x1,44,57.75),(x1,y,57.75),
                     (x1,y,43),(x1,yt-3.2,43),(-13.75,yt-3.2,43),(-13.75,yt-.2,43)],
                    1.35,.8)
        v.sweep('P1jump','BUS48','JB_P1Lead','MECH_Distribution',
                [(-28,56,54),(-32,56,54)],[],4.1,1.3,Y)
        v.sweep('P2jump','SYS_RET','JB_P2Lead','MECH_Distribution004',
                [(-28,71,54),(-31.08,71,54),(-31.08,71,18.45),(-44,71,18.45)],1.8,4.5,1.3,Y)
        v.sweep('P2bond','SYS_RET','FeedP2','P2jump',
                [(-30.125,71,20.2),(-30.43,71,20.2)],[],3,1.2,Y)
        v.sweep('Ffeed','BUS48_HEAD','MECH_Distribution001','F2501',
                [(-32,76.5,34.9),(-30.4,76.5,34.9),(-30.4,132.65,34.9),(-22.5,132.65,34.9),
                 (-22.5,130,34.9)],[1.35,1.9,1.9],3.1,1.15,Z)
        # Near F2501 the edgewise 0.50 corner is blanked to contour.
        v.sweep('Krun','RUN_F','F2501','K2501_11',
                [(-22.5,85,34.9),(-22.5,84.41,34.9),(-26.3,84.41,34.9),
                 (-26.3,76.25,34.9),(-26.3,76.25,43.65),(-21.75,76.25,43.65)],
                [.50,2,2,2],3.0,.74,Z)
        v.sweep('Rfeed','RUN_SW','K2501_14','Riser edge',
                [(-21.75,81.25,43.35),(-27.9,81.25,43.35),(-27.9,81.25,25.8),
                 (-29.95,81.25,25.8),(-29.95,107.1,25.8),(-28,107.1,25.8)],
                [1.8,1,1,1.4],1.28,1.8,Y)
        for k,x,y,z,n in (('P',-36.8,81.6,75.8,'1'),('N',-34.3,73.7,74.6,'2')):
            v.sweep('Sense'+k,'START_'+k,'Lead'+k,'JB_Braid'+n+'Pad',
                    [(x,86.1,72.8),(x,86.1,z),(x,y,z),(-28.25,y,z),(-28.25,y,73)],
                    1.45,.8)
        # Pad thickness here is a solder, restraint and contact gauge.
        # True contact material ends are a separate engineering check.
        seats = {
            'FlexTop':(-24.8,37.45,51.5,-11.8,37.52,54.35),
            'FlexFoot':(-24.8,87.8,24.55,-11.8,90.6,24.76),
            'RiserTake':(-29.1,106.3,23.35,-28,107.9,24.90)}
        for i,x in enumerate((-21,-14),1):
            seats['Take'+str(i)] = (x-1.90,37.45,62.05,x+1.90,37.6,63.45)
        for tag,x in (('P2',-22),('RUN',-15)):
            seats[tag+'A'] = (x-1.225,37.45,44.625,x+1.225,37.55,45.875)
            seats[tag+'B'] = (x-.625,85.025,23.20,x+.625,87.475,23.35)
        for tag,x,w,z,t in (('Data',-21.5,9.2,79.65,1.1),('Power',-21.5,7.2,77.35,1),
                              ('Mirror',-25.25,1.,57.75,1.3),('Open',-23.8,1.,57.75,1.3)):
            seats['Pad'+tag] = (x-w/2,37.45,z-t/2,x+w/2,37.6,z+t/2)
        for key,extents in seats.items():
            self.add(key,'Launch seats',key+' • launch thickness',block(*extents),GOLD)
        for k,s in v.parts.items():
            net,src,dst = v.links[k]
            self.add(k,'Internal leads',net+' • '+k,s,
                     GOLD if k.startswith(('Pulse','Flex')) else RED if k.endswith('1') else NAVY,
                     src+' → '+dst)


def detail(h):
    keys = set(h.new)
    keys.update(k for k in h.stock if k.startswith(('CS_','JB_Braid','JB_P1Lead','JB_P2Lead')))
    keys.update(RELIEF)
    keys.update(CARRIED[k] for k in ('F2101','R2101'))
    keys.add('MECH_Distribution004')
    return [h.stock[k] for k in sorted(keys)]


def group(p):
    if p.key.startswith('CS_'):
        return 'Cincon • retained launches',(0,-.6,0)
    if p.key.startswith('JB_'):
        return 'Joint and moving pair',(.7,0,0)
    if p.family in ('Monitor','Witness top','Meter'):
        return 'Two-face monitor and grant',(0,0,.8)
    if p.family in ('BeamFront','BeamRear','Launch seats'):
        return 'Interposer packages',(0,-.3,0)
    if p.family in ('RiserBase','RiserTop','RUN carrier','Sleeve','Relay'):
        return 'RUN and guided relay',(0,0,-.7)
    if p.family=='Upper':
        return 'Pulse devices',(0,0,.6)
    if p.family=='Internal leads':
        return 'Insulated routes',(0,0,0)
    return 'Existing collector seats',(-.8,0,0)


def primitive(doc,p):
    if p.key in ('Meter','Heat'):
        x,y,z,a,b,c = bounds(p.shape)
        q = doc.addObject('Part::Box','Trial')
        q.Placement = App.Placement(V(x,y,z),App.Rotation())
        q.Length,q.Width,q.Height = a-x,b-y,c-z
        return q


def parameters(doc,sheet,objects):
    sheet.set('A3','Low-side height, trial 3.6–4.1 mm')
    sheet.set('B3','4.10 mm')
    sheet.set('A4','Host gross, mm²')
    sheet.set('B4','=24 * 37')
    sheet.set('A5','Isolation strip, no vias')
    sheet.set('B5','4.2 mm')
    sheet.setColumnWidth('B',130)
    sheet.setStyle('A3:B3','bold','add')
    doc.recompute()
    q = objects['Head/Meter']
    q.setExpression('Height','Review.B3')
    q.setExpression('Placement.Base.z','70.90 mm - Review.B3')
    objects['Head/Heat'].setExpression('Placement.Base.z','70.20 mm - Review.B3')


def change_height(doc,objects):
    for t in (3.6,3.95,4.1):
        doc.Review.set('B3',f'{t} mm')
        doc.recompute()
        q = bounds(objects['Head/Meter'].Shape)
        assert abs(q[5]-q[2]-t)<1e-6 and q[5]==70.90
        assert bounds(objects['Head/Heat'].Shape)[5]==q[2]


def motion(h,record):
    """Repeat the stroke against the new hardware, including two near-home states."""
    trials = []
    failed = Loom()
    x = -21.5
    failed.sweep('Round','Four insulated pulse wires','BeamRear','Upper',
                 [(x,37.6,77.35),(x,45.65,77.35),(x,45.65,85.05),(x,95.2,85.05)],
                 2.55,6.7,1.65,X)
    rejected = 0
    for t in (0,.13,.63,1.4,3.4,5,6,8,9.4,11.4,12.47,12.97,13.1):
        j = Interface('Head','B')
        commutation(j,t,True)
        moving = {p.key:p for p in j.parts.values() if p.key in h.stock}
        scene = Scene({**h.new,**moving})
        pairs = collisions(scene,set(moving))
        hit = failed.parts['Round'].common(moving['JB_Pull1'].shape).Volume
        if t==0:
            assert hit<1e-5
        if hit>1e-5:
            rejected += 1
        nearest = min(h.new['PulseBars'].shape.distToShape(moving[k].shape)[0]
                      for k in ('JB_Pull1','JB_Line1','JB_Home1'))
        assert nearest>.25, (t,nearest)
        trials.append([t,len(moving),len(h.new),pairs,scene.booleans,0,
                       round(nearest,6),round(hit,6)])
    assert rejected
    table('Motion','travel_mm joint_members allocation_members pairs common_tests overlaps '
          'pulse_to_rack_mm rejected_round_intrusion_mm3',trials,record)


def routes(h,scene,record):
    v = h.loom
    table('Points','member ordinal x y z bend_mm',v.vertices,record)
    # Conservative conductor sections, not the width of insulation. Specify
    # a smaller hot minimum, extra cut and no credit for external cooling.
    size = {'Start1':2.88,'Start2':2.88,'FeedP2':1.70,'FeedRUN_IN':1.70,
            'Krun':.884,'Rfeed':1.23,'Ffeed':1.87,'P1jump':3.00,'P2jump':3.30,
            'P2bond':2.08,'PulseBars':.585}
    touch = {'Flex':('FlexTop','FlexFoot'),'Start1':('Seat1','Take1'),
             'Start2':('Seat2','Take2'),'FeedP2':('P2A','P2B'),
             'FeedRUN_IN':('RUNA','RUNB'),'Rfeed':('K2501_14','RiserTake'),
             'Mirror21':('PadMirror','K2501_21'),'Mirror22':('PadOpen','K2501_22'),
             'PulseData':('PadData','Upper exit'),'PulseBars':('PadPower','Upper exit')}
    cuts, fits = [], []
    for k,s in v.parts.items():
        net,a,b = v.links[k]
        start,finish = touch.get(k,(a,b))
        for target in (start,finish):
            if target!='Upper exit':
                assert s.distToShape(h.stock[target].shape)[0]<1e-5,(k,target)
        length,r,w,t = v.routes.get(k,(None,None,1.2,3.8))
        fit,seats,hits = scene.probe(s,{k,start,finish,a,b},limit=.70)
        assert not hits and fit[0]>=.19,(k,hits,fit)
        fits.append([k,*fit,' '.join(seats)])
        copper = size.get(k)
        rl,rh = '',''
        if copper:
            rl = round(.017241*length/copper,5)
            rh = round(.017241*(1+.00393*105)*(length+2)/(.90*copper),5)
        cuts.append([k,net,start,finish,round(length,4) if length else '',
                     r,w,t,copper,rl,rh])
    table('Cuts','member function start finish path_mm min_radius_mm width_mm depth_mm '
          'Cu_mm2 R20_mohm R125_adverse_mohm',cuts,record)
    table('RouteFit','member gap_mm nearest other_seats',fits,record)
    margins = []
    for key,gap,k,_ in fits:
        for label,per_side,growth in (('General',.10,.10),('Matched fixture',.05,.06)):
            remainder = round(gap-2*per_side-growth,6)
            margins.append([key,k,label,gap,per_side,growth,remainder,
                            'Interference possible' if remainder<=0 else 'Measure installed gap'])
    assert any(r[-2]<0 for r in margins) and min(r[-2] for r in margins if r[2]=='Matched fixture')>0
    table('Hot','member nearest trial nominal_mm each_part_mm heat_wear_mm remaining_mm result',
          margins,record)


def verify(h,items,record):
    scene = Scene(h.stock)
    n = collisions(scene,set(h.new))
    print('Selector •',len(h.stock),'occupied,',len(h.new),'changed,',n,'pairs,',scene.booleans,
          'common tests',flush=True)
    table('Audit','occupied changes pairs common_tests overlaps',
          [[len(h.stock),len(h.new),n,scene.booleans,0]],record)
    table('CutsOld','former reason '+COORD+' old_mm3 new_mm3',h.changes,record)
    table('Fit','member group title '+COORD+' mm3 gauge',
          [[p.key,p.family,p.title,*bounds(p.shape),round(p.shape.Volume,6),p.part] for p in items],record)
    table('Map','ref sheet MPN package position members',sorted(h.positions),record)
    assert len(h.positions)==393+49
    routes(h,scene,record)
    motion(h,record)
    table('Reopen',REOPEN,readback(MODEL,items,group,change_height),record)


def drawing(h,record):
    from sections import Sheet, BLUE, INK, RULE, AMBER, TEXT
    from jointviews import section
    s = Sheet('SELECTOR     /     450 W      •      CONTROLLER',
              'Launches, return and pressure monitor',
              'The 26-way control tail clears the force-guided relay. Motion and tolerance checks use the occupied controller.',
              w=1460,h=1010)
    tint='#f2f7f8'
    s.text(43,177,'01     Fixed wiring   /   X −21.4',20,INK,bold=True)
    s.box(42,193,855,690,tint)
    layers = [p for p in h.stock.values() if p.key not in ('MECH_Reserved002','MECH_Reserved006')]
    fx,fz = section(s,layers,'X',-21.4,42,193,855,690,77.0,52,6.65)
    s.hdim(fx(53.5),fx(83),fz(11),fz(16.8),'29.5   relay seat')
    s.box(fx(90),fz(44.25),218,22,'#ffffff')
    s.hdim(fx(85),fx(130),fz(40.85),fz(39.4),'45   insulated sleeve')
    s.text(fx(68.25),fz(30),'K2501',16,'#ffffff','middle',True)
    s.text(fx(107),fz(34),'F2501',16,'#ffffff','middle',True)
    s.text(fx(107),fz(18.9),'RUN',15,INK,'middle',True)
    s.text(fx(71),fz(52),'26-way flex',16,'#ffffff','middle',True)
    s.arrow(fx(71),fz(51),fx(71),fz(47.4),'#ffffff',1.6)
    s.text(fx(81),fz(94.7),'Formed pulse strip below data',16,BLUE,bold=True)
    s.arrow(fx(80),fz(94),fx(71),fz(85.45),BLUE,1.6)
    s.text(46,921,'Contactors, terminations and board supports require vendor dimensions and hot fit trials.',16,TEXT)
    s.text(935,177,'02     Tap witness   /   Z 72.6',20,INK,bold=True)
    s.box(935,193,478,591,tint)
    f = lambda x:1013+(x+53.5)*13.3
    g = lambda y:236+(121-y)*13.3
    s.box(f(-53.5),g(121),24*13.3,37*13.3,'#e2efea',INK)
    s.box(f(-53.5),g(96.75),24*13.3,4.2*13.3,'#f8ddbe')
    for p in h.new.values():
        if p.family in ('Witness top','Monitor'):
            s.section(p.shape,'Z',72.6,f,g,'#'+p.color,.6)
    s.hdim(f(-53.5),f(-29.5),214,g(121),'24')
    s.vdim(g(121),g(84),981,f(-53.5),'37')
    s.vdim(g(96.75),g(92.55),1370,f(-29.5),'4.2')
    s.text(f(-41.5),g(94.6),'U97300',16,'#ffffff','middle',True)
    s.text(1174,764,'START enters at the lower edge',15,AMBER,'middle',True)
    s.line(935,807,1413,807,RULE)
    s.text(935,836,'Opposite face    /    receiver and grant',18,INK,bold=True)
    s.text(935,864,'22.2 × 18.45 parts area    •    4.10 high',16,BLUE)
    s.text(935,891,'Keep mains and the raw input off this face.',16,TEXT)
    s.text(935,919,'4 insulated posts    •    Ø1.90 holes',16,TEXT)
    s.finish(D.parent/'views/Selection.svg',record)


def main():
    if not __debug__:
        raise SystemExit('Use Python assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['record','verify','export'],nargs='?',default='verify')
    args = parser.parse_args()
    record = args.action=='record'
    if record:
        subprocess.run([sys.executable,'-B',__file__,'export'],check=True)
    print('Selector • fitted head and witness deck',flush=True)
    stock,_,_ = prepare(local_context(startup.base('Deployed'),'Head'),'Head')
    h = Head(stock)
    items = detail(h)
    if args.action=='export':
        save(MODEL,items,group,set(),(-40,76,52),160,(29,61),parameters,primitive)
        return
    verify(h,items,record)
    drawing(h,record)
    print('Selector • engineering HOLD',flush=True)


if __name__=='__main__':
    main()
