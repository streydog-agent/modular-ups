"""Repack the front bay around both permanent DC isolation channels.

Only the controller moves a starter pair. Each source has the same local
momentary arm switch, guarded battery port, fuses and passive current path.
"""
from dataclasses import replace
from assemble import App, Part, Piece, V, bounds, apply
from jointparts import (Interface, block, join, pp, NAVY, TEAL, ARCTIC, STEEL,
                        RED, ROSE, BRASS, GRAPHITE, GOLD, VIOLET, BLUE)
from loom import Loom, X, Y, Z
from slider import d2f, BUTTON

# Physical mechanisms and revised interfaces occupy the space formerly
# represented only by the large M02, M03, M04, M06, M07 and M08 gauges.
TRANSFER = ('MECH_Reserved','MECH_Reserved003','MP_Logic0','MP_Logic1','MP_Logic2')
FORCE = {'K90008':(21.05,15.5,38.6,51.05,43.5,73.60),
         'K8101':(51.50,15.5,38.6,79.50,45.5,73.60),
         'K402':(10.3,80.95,61.7,27.8,111.65,87.4)}
AUX = 'Mounted electrical'
PORT = 'Front key'
FUSE = 'Start fuses'
LEAD = 'Post sense'


class Source:
    def __init__(self,stock):
        self.parts = stock.copy()
        self.active = set()
        self.changed = []
        self.loom = Loom()
        for k in TRANSFER:
            if k in self.parts:
                self.replace(k,'Distributed by reference and host')
        self.front_power()
        self.arm()
        self.start_fuses()
        self.port()
        self.tongue()

    def add(self,k,f,t,s,c,b=''):
        assert k not in self.parts and s.isValid() and len(s.Solids),k
        self.parts[k] = Piece('Source1',f,k,t,c,s,b)
        self.active.add(k)

    def replace(self,k,why,s=None):
        p = self.parts.pop(k)
        self.active.discard(k)
        if s is not None:
            assert s.isValid() and len(s.Solids),k
            self.parts[k] = replace(p,shape=s)
            self.active.add(k)
        self.changed.append([k,why,round(p.shape.Volume,5),
                             round(self.parts[k].shape.Volume,5) if s is not None else 0])

    def front_power(self):
        """Rotate the whole post shunt frame and both original collars.

        X' = -X, Y' = Z, Z' = Y. This is a rigid rotation, not a mirror.
        The .1 terminal takes a short folded tab rather than entering S01.
        """
        r = App.Rotation(-X,Z,Y,'XYZ')
        tr = App.Placement(V(46.75,34.8,24.65)-r.multVec(V(47,30,49)),r)
        for k in ('MECH_Boards','MECH_Boards016','MECH_Boards017','MECH_Wiring',
                  'MECH_Wiring002','MECH_Wiring003','W01_M02'):
            self.replace(k,'R8400 rotated with frame', apply(self.parts[k].shape,tr))
        self.replace('MECH_Boards020','S29 • divide into insulated legs')
        self.replace('MECH_Wiring001','R8400.1 • new formed tongue')
        self.replace('W01_M01','K90008.2 to relocated shunt')
        remnant = self.parts['AX_TeeWeb'].shape.cut(block(42.15,45.5,18.5,51.4,52.30,21.5))
        self.replace('AX_TeeWeb','Set back insert around shunt',remnant)
        self.add('PostLink',LEAD,'K90008.2 → R8400.1 • RAW_IN',
                 block(44.1,16.15,22.15,49.4,17.80,38.6),RED,'5 × 0.60 formed C11000 with boot')
        self.add('Leg1',LEAD,'S29 • upper seat',
                 block(43.20,23.65,33.15,50.30,25.95,38.60),STEEL)
        self.add('Leg2',LEAD,'S29 • rear saddle on K90008 tray',
                 join(block(49.10,43.55,33.15,50.30,46.05,35.10),
                      block(49.10,40.65,34.2,50.30,45.1,36.2),
                      block(49.10,40.65,36.2,50.30,42.85,38.6)),STEEL)
        for k,t in FORCE.items():
            f = {'K90008':'2P backup','K8101':'2P port isolation','K402':'Main NO'}[k]
            self.add(k,AUX,k+' • '+f,block(*t),NAVY,
                     'Insulated housing, contacts and proof RFQ')
        # Keep each polarity all the way to the existing conditional weld.
        # The short bends are shaped terminal stubs. The jacketed legs
        # retain the two guide positions and the existing board handoff.
        cases = [('FS_W01','POST_KP','R8400.2','J8401',
                  [(46.75,33.8,36.65),(46.75,33.8,37.40),(41.55,33.8,37.40),
                   (41.55,42.5,37.40),(41.55,42.5,18.8),(10.5,42.5,18.8),(10.5,51.4,18.8)],
                  [.65,2.3,2.3,4,5]),
                 ('FS_W02','POST_KN','R8400.4','J8402',
                  [(46.75,35.8,36.65),(46.75,35.8,37.50),(46.75,47.4,37.50),
                   (40.5,47.4,37.50),(40.5,47.4,33),(40.5,44,31),(40.5,44,18.8),
                   (14.5,44,18.8),(14.5,51.4,18.8)],
                  [.75,2.1,2.1,2,2,4,5])]
        for k,n,a,b,pts,radii in cases:
            self.loom.sweep(k,n,a,b,pts,radii,1)
            self.replace(k,'Route from relocated element',self.loom.parts[k])

    def arm(self):
        """Single switch behind guarded front button, no duplicate latch."""
        j = Interface('Source1','A')
        d2f(j,72,0,60)
        tr = App.Placement(V(14.2,-4,0),App.Rotation(Z,90))
        for p in j.parts.values():
            self.add('ArmNose' if p.key.endswith('Nose') else p.key,'Manual arm',p.title,apply(p.shape,tr),p.color,p.part)
        rear = block(10.75,6.98,54.1,17.65,15.1,68.2)
        self.replace('MECH_Frame','S9672 pocket',self.parts['MECH_Frame'].shape.cut(rear))
        self.add('ArmButton','Manual arm','S9672 • momentary plunger',
                 Part.makeCylinder(1.75,BUTTON-5.3,V(14.2,1.3,60),Y),BLUE)
        outside = Part.makeCylinder(3.25,4.15,V(14.2,.55,60),Y)
        inside = Part.makeCylinder(2.15,4.4,V(14.2,.4,60),Y)
        self.add('ArmGuard','Manual arm','S9672 • recess',outside.cut(inside),STEEL)

    def start_fuses(self):
        # These are insulated, non-serviceable assemblies, not FEC holders.
        # The ceramic body is separate for the axial and radial challenges.
        for tag,y,c in (('F9671',19,RED),('F9673',30.45,GOLD)):
            x = 15.95
            b = block(x-4.5,y,32,x+4.5,y+9,77)
            cy = y+4.5
            shell = Part.makeCylinder(3.75,34.2,V(x,cy,37.4))
            wire = Part.makeCylinder(.92,46,V(x,cy,31.5))
            self.add(tag,FUSE,tag+' • axial fuse',
                     Part.makeCylinder(3.65,33.84,V(x,cy,37.58)),c,
                     '0324015.MXP' if tag=='F9671' else '0324.375MXP')
            self.add(tag+'Boot',FUSE,tag+' • split potted sleeve',b.cut(shell).cut(wire),ARCTIC)
            for pole,z in enumerate((32,71.42)):
                self.add(tag+'End'+str(pole),FUSE,tag+' • axial lead allowance',
                         Part.makeCylinder(.72,5.58,V(x,cy,z)),BRASS)

    def port(self):
        from station_port import fixed
        fixed(self)

    def tongue(self):
        """The new forward arm is a continuous portion of the Power laminate."""
        outline = [(58,16.75),(77,16.75),(77,78),(64,78),(64,73.5),(58,73.5)]
        self.extension = outline
        self.mounts = [(61,20),(74,20),(74,70.5)]
        loop = [V(x,y,88.9) for x,y in outline+[outline[0]]]
        wing = Part.Face(Part.makePolygon(loop)).extrude(1.6*Z)
        # A Ø2 router needs a proper inside corner on both turns toward
        # J554. Leave the mating seam at +Y straight.
        edges = [e for e in wing.Edges if abs(e.Length-1.6)<1e-7
                 and e.CenterOfMass.y<77]
        wing = wing.makeFillet(1.0,edges)
        for i,(x,y) in enumerate(self.mounts,1):
            def cylinder(r,z,h):
                return Part.makeCylinder(r,h,V(x,y,z))
            wing = wing.cut(cylinder(1.22,88.5,2.5))
            if i<3:
                foot = block(x-2.35,15,85.9,x+2.35,22.35,88.9)
            else:
                foot = block(x-2.35,y-2.35,85.9,80,y+2.35,88.9)
            self.add('Hanger'+str(i),'Wing mount','Insulated seat '+str(i),
                     foot.cut(cylinder(1,85.5,4.5)),STEEL)
            self.add('Clamp'+str(i),'Wing mount','Flush M2 trial '+str(i),
                     join(cylinder(.95,86.5,4),cylinder(2,90.5,1.65)),GOLD)
        old = self.parts['DP2_Power'].shape
        self.wing = wing
        combined = old.fuse(wing).removeSplitter()
        assert len(combined.Solids)==1 and abs(combined.Volume-wing.Volume-old.Volume)<1e-4
        # The last re-entrant corner exists only after union. Retain the
        # actual 2 mm end mill radius at the root, not a square notch.
        root=[e for e in combined.Edges if abs(e.Length-1.6)<1e-7
              and abs(e.CenterOfMass.x-64)<1e-6 and abs(e.CenterOfMass.y-78)<1e-6]
        assert len(root)==1
        board=combined.makeFillet(1.0,root)
        assert abs(board.Volume-combined.Volume-.34336294)<1e-5
        self.replace('DP2_Power','One piece extension around J554',board)
