"""Keyed source front insert and removable jaw boot in the source datum.

Cavity profiles are conservative split installation gauges. The signal and
profile key openings are not substitute contact drawings.
"""
from assemble import App, Part, V, Piece, bounds, apply
from jointparts import (block, join, pp, NAVY, TEAL, ARCTIC, STEEL, BRASS, RED,
                        ROSE, GOLD, VIOLET, GRAPHITE)
from loom import X, Y, Z

X0, Z0 = 57.4,74.4
POST = ((62.,'PORT_P',RED),(69.90,'PORT_N',GRAPHITE))
PFAMILY = 'Battery port'
SIGNAL = 'Jaw proof'
KEY = 'Pack key'
XH = tuple(43.25+2.5*i for i in range(10))


def force(x,on_lead):
    s = pp(4.5,0,79.9,on_lead)
    return apply(s,App.Placement(V(x,0,0),App.Rotation(Z,90)))


def plug():
    """30-deep loom plug, including seating recess and wrist collars."""
    parts = {}
    def add(k,f,label,s,c,mpn=''):
        assert k not in parts and s.isValid() and s.Solids,k
        parts[k] = Piece('Harness1',f,k,label,c,s,mpn)
    casing = block(X0-17,-30,Z0-11,X0+17,0,Z0+11)
    for i,(x,n,c) in enumerate(POST,1):
        add('Force'+str(i),PFAMILY,'J101.'+str(i)+' '+n,force(x,True),c,'1327 FP and 261G3')
        casing = casing.cut(block(x-3.99,-16.35,75.60,x+3.99,.1,84.20))
    # Plug nose at Y6.52 and rigid rear at -10.37. The receiver carries the
    # captive arm above the ten-way insert. Mated length 24.77.
    body = block(41.175,-10.37,73.675,57.025,6.52,80.525)
    mouth = block(41.675,.3,74.175,56.525,6.6,80.025)
    add('Signals',SIGNAL,'J102 / J103 • harness',body.cut(mouth),GRAPHITE,'43020-1000')
    casing = casing.cut(block(41.05,-10.55,73.53,57.15,.2,80.7))
    # Limit the XH body and complete H profile to the 34-wide boot.
    add('Key',KEY,'J9680 • captive H key',
        join(block(40.85,1.2,65.75,68.15,3.75,70.10),
             block(41.65,3.75,65.75,67.35,8.70,70.10)),NAVY,'XHP-10 / SXH-001T')
    add('KeySeat',KEY,'Secondary lock • harness only',
        block(40.85,-2.6,65.75,68.15,1.2,70.10),TEAL,'Insulated backs and individual lead exits')
    casing = casing.cut(block(40.7,-2.7,65.6,68.3,.2,70.25))
    channels = (('Cold',1,10,'Link'),('I',2,4,'0R'),('ID',1,7,'680R'),
                ('OV',2,6,'1k'),('UV',5,3,'22k6'),('Pilot',8,9,'Switched bridge'))
    keyspace = block(41.65,-13.15,65.20,67.5,-2.60,70.70)
    for i,(k,a,b,v) in enumerate(channels):
        x = 42.1+4.17*i
        p = block(x,-10.5,66,x+3.30,-4.05,69.95)
        add('H'+k,KEY,f'H profile {k} • {a} to {b}',p,BRASS,'Encapsulated '+v)
        keyspace = keyspace.cut(p)
    add('KeyLoom',KEY,'Profile leads and strain relief',keyspace,ARCTIC)
    casing = casing.cut(block(41.5,-13.3,65.05,67.65,-2.5,70.85))
    add('Boot',PFAMILY,'Keyed plug • battery and witnesses',casing,STEEL,
        'Housing includes breakout, lock and internal cable reserve')
    for i,side in enumerate((-1,1)):
        add('Entry'+str(i),PFAMILY,'Cable wrist '+('P' if side<0 else 'N'),
            Part.makeCylinder(5.3,4,V(X0+side*8,-34,Z0),Y),RED if side<0 else GRAPHITE)
    return parts


def fixed(a):
    for k in ('MECH_Panel','MECH_Panel001','MECH_Panel009','FS_Keeper0','FS_Keeper1',
              'FS_Flag0','FS_Flag1'):
        a.replace(k,'Raised battery port and two retainers')
    # Retain the lens profiles and order, all to the left of the key.
    a.add('Lights','Status','S07 • five physical indications',
          block(11.8,5,85.5,37.1,7,95.5),NAVY)
    for i in range(5):
        k = 'MECH_Panel00'+str(i+4)
        a.replace(k,'Close pitch on S07',a.parts[k].shape.translated(V(14.85+4.82*i-22-10.5*i,0,0)))
    for i,x in enumerate((35,78.9)):
        a.add('JawCatch'+str(i),PFAMILY,'Independent lock '+str(i+1),
              block(x-2.5,3.3,70.35,x+2.5,7,83.75),NAVY)
        a.add('JawProof'+str(i),PFAMILY,'Separate flag '+str(i+1),
              block(x-1.6,1.45,73.35,x+1.6,3.3,80.75),GOLD)
    opening = block(39.0,6.9,63,75.9,15.1,86.25)
    old = a.parts['MECH_Frame'].shape
    # Close the old J101 void, then remove the new window. Limit the infill
    # to the earlier centre opening, above the service cover.
    revised = old.fuse(block(23.8,7,46,62.2,15,82)).cut(opening).removeSplitter()
    a.replace('MECH_Frame','S01 shifted window and closed former socket',revised)
    web = block(39.20,.20,63.3,75.65,14.83,86.05)
    web = web.cut(block(67.9,-.2,62,76,7.2,68.85))
    for i,(x,n,c) in enumerate(POST,1):
        s = force(x,False)
        a.add('J101_'+str(i),PFAMILY,'J101.'+str(i)+' '+n,s,c,'1327 FP and 261G3')
        web = web.cut(block(x-4.05,0,75.6,x+4.05,15.1,84.20))
        a.add('J101Feed'+str(i),PFAMILY,n+' • force exit',
              Part.makeCylinder(2.25,12.5,V(x,25.10,79.90),Y),c,'10 AWG crimp and strain relief')
    body = join(block(41.175,6.52,72.96,57.025,14.40,81.24),
                block(41.775,.40,74.275,56.425,6.52,79.925))
    a.add('J102_103',SIGNAL,'J102 and J103 • two rows',body,GRAPHITE,'43025-1000')
    a.add('JawRelease',SIGNAL,'Micro-Fit captive release land',
          block(46.1,.40,81.75,52.1,14.40,84.29),GOLD)
    web = web.cut(block(41,0,72.8,57.2,15,84.55))
    for r in range(2):
        for c in range(5):
            a.add('JawSense'+str(1+r*5+c),SIGNAL,'J10'+str(2+r)+'.'+str(1+c),
                  Part.makeCylinder(.675,15.60,V(43.10+3*c,14.40,75.60+3*r),Y),
                  TEAL if r else BRASS,'3 mm pitch • protected exit')
    # 10-way, 2.50 pitch. 9.8 mated above the support plus 3.4 pin.
    key = block(40.80,3.95,65.05,68.20,11.0,70.80)
    key = key.cut(block(41.45,3.8,65.55,67.55,8.90,70.30))
    a.add('J9680',KEY,'J9680 • fixed header',key,VIOLET,'B10B-XH-A(LF)(SN)')
    web = web.cut(block(40.60,.1,64.90,68.4,15.10,71.1))
    a.add('KeyBack',KEY,'Ten insulated anchored terminal backs',
          block(40.85,11.0,65.25,68.15,14.65,70.60).cut(
              Part.makeCompound([block(x-.4,10.95,67.5,x+.4,14.75,68.30) for x in XH])),ARCTIC)
    for i,x in enumerate(XH,1):
        a.add('KeyPin'+str(i),KEY,'J9680.'+str(i),
              block(x-.32,11,67.58,x+.32,14.4,68.22),BRASS,'0.64 square • leadframe weld RFQ')
    a.add('JawInsert',PFAMILY,'Front keyed block',web,TEAL,'Apertures include nominal fit clearance')
