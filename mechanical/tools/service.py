"""Cold service, from the saved solids. No load-break or live-access claim."""
import sys
from pathlib import Path
from assemble import App,Part,V,D,bounds,rows,write,box,positive,build,Piece
from fusebay import AXES,HEIGHT,PIVOT,SCREW,RETRACT,pin
from loom import X,Y,Z
from math import hypot

def moved(k,s,a=90):
    t=s.copy()
    if k=='FS_Lock':t.translate(-Y*RETRACT)
    t.rotate(PIVOT,X,a)
    return t

def service_pose(m,s):
    if m['deck']=='Hatch':return moved(m['key'],s)
    if m['item']=='FC501':return s.translated(-Y*115)
    if m['item']=='F501':return s.translated(-Y*80)
    return s

def contacts(fixed):
    links=[]
    def couple(a,b,n):
        d=fixed[a].distToShape(fixed[b])[0]
        assert d<1.e-5,(a,b,d)
        links.append([a,b,n,round(d,6)])
    for ref in AXES:
        fh='FS_FH'+ref[1:]+'_'
        f='FS_'+ref+'_'
        for a,b in [(fh+'Nut','MECH_Frame'),(fh+'Socket','MECH_Frame'),
                    (f+'Seal','MECH_Frame'),(f+'Seal','FS_Door'),
                    (fh+'Seat',f+'Rear'),(fh+'Spring',f+'Front')]:
            couple(a,b,'seat or seal')
        for end in ['Deep','CapTab']:
            couple(fh+end,fh+end+'Joint','tab to solder')
            couple(fh+end+'Joint',fh+end+'Boot','boot')
    for k,points in {
        'T14':['MECH_Interfaces009','FS_Relay','FS_T14','FS_FH501_DeepJoint'],
        'T15':['FS_FH501_CapTabJoint','FS_T15','FS_Fork','MECH_Interfaces007'],
        'T16':['FS_Fork','FS_T16','FS_FH1101_CapTabJoint'],
        'T17':['FS_FH1101_DeepJoint','FS_T17','FS_Tee','MECH_Trunk005'],
        'W01':['MECH_Wiring','FS_W01','W01_J8401'],
        'W02':['MECH_Wiring002','FS_W02','W01_J8402'],
        'shoe':['FS_Tee','FS_TeeBoot','FS_T17_Guard','FS_T17'],
        'hinge':['MECH_Frame','FS_Clevis0','FS_Pivot','FS_Clevis1','MECH_Frame'],
        'captive':['FS_Door','FS_Lock','MECH_Frame'],
        'guide14':['MECH_Trunk','FS_Guide14','FS_T14_Guard','FS_T14'],
        'guide15':['MECH_Trunk','FS_Guide15','FS_T15'],
        'guide16':['MECH_Trunk001','FS_Guide16','FS_T16']}.items():
        for u,v in zip(points,points[1:]):couple(u,v,k)
    return links

def deployed():
    # A middle station with the local H01 harness detached. Include all
    # other installed decks near the service corridor, even adjacent cables.
    doc=App.openDocument(str(D.parent/'Deployed.FCStd'))
    doc.recompute()
    near={}
    for o in doc.Objects:
        if o.TypeId!='Part::Feature' or o.Unit in ('Source2','Harness2'):continue
        if o.Unit.startswith(('Source','Head','Tail','Harness')):
            for k,s in zip(o.Members.split(),o.Shape.childShapes(),strict=True):
                b=s.BoundBox
                if b.YMin<12 and b.YMax>-200 and b.XMax>50 and b.XMin<210:
                    near[o.Unit+'/'+k]=s.translated(-X*86)
    App.closeDocument(doc.Name)
    assert {'Source1','Source3','Harness1','Harness3'}<={k.split('/')[0] for k in near}
    return near

def screen(parts,meta,neighbors):
    b={k:bounds(v) for k,v in parts.items()}
    b.update({k:bounds(v) for k,v in neighbors.items()})
    hatch={k for k,m in meta.items() if m['deck']=='Hatch'}
    closed={**parts,**neighbors}
    opened={**closed,**{k:moved(k,parts[k]) for k in hatch}}
    trials=[]
    def tryout(stage,ref,s,pose,omit=()):
        bb=bounds(s)
        assert bb[2]>=0,(stage,ref,bb)
        hits=[]
        count=0
        for k,p in pose.items():
            if k in omit:continue
            if not positive(bb,bounds(p) if k in hatch else b[k]):continue
            count+=1
            if s.common(p).Volume>1e-5:hits.append(k)
        trials.append([ref,stage,*bb,count,len(hits),' '.join(hits)])
        assert not hits,trials[-1]
    # Thin SW19 tubular tool OD22.8 on an unpopulated front rail. Neither
    # board, shunt nor rear wires can be fitted while tightening the nuts.
    for ref,x in AXES.items():
        tool=pin(x,12,HEIGHT,11.4,66).cut(pin(x,11,HEIGHT,11.05,68))
        tryout('factory only / SW19 OD22.8',ref,tool,{'MECH_Frame':parts['MECH_Frame']})
    # One slotted blade. Explicit seated blades, continuous rotating shaft
    # and handle cylinders with extra allowance for aiming and retraction.
    def driver(ref,x,z,y,pose):
        tryout('blade 5 x 1',ref,box(x-2.5,y-8,z-.5,5,8.6,1),pose)
        tryout('rotating shaft + 0.25 radial',ref,pin(x,-80,z,2.8,80+y),pose)
        tryout('handle OD24 + 2 radial',ref,pin(x,-180,z,14,115),pose)
    driver('M2.5',*SCREW,.1,closed)
    x,z=SCREW
    # Stepped screw swept through translation with full rotational envelope.
    for name,r,y0,y1 in [('head',2.9,.1-RETRACT,2),('neck',.8,2-RETRACT,6.75),
                         ('thread',1.25,6.75-RETRACT,10.5)]:
        tryout('turn and retract '+name,'M2.5',pin(x,y0,z,r,y1-y0),closed,{'FS_Lock'})
    # A continuous upper bound for the back corner of the lid at the
    # adjacent arm-key boss, including the 0.45 housing closure trial.
    y1,z1=b['FS_Door'][4:6]
    top=PIVOT.z+hypot(y1-PIVOT.y,z1-PIVOT.z)
    assert b['MECH_Panel012'][2]-top>.45
    for a in [0,.5,1,*range(2,91,2)]:
        s=Part.makeCompound([moved(k,parts[k],a) for k in sorted(hatch)])
        tryout('swing '+str(a)+' deg','hinge',s,closed,hatch)
    for ref,x in AXES.items():
        driver(ref,x,HEIGHT,4.5,opened)
        moving={k for k,m in meta.items() if m['item'] in (ref,'FC'+ref[1:])}
        # Whole-volume pull, including all azimuths. 0.10 offset inside
        # Ø12.2 barrel allowance. Test the maximum cartridge with ±0.56 mm
        # shared spring travel. The deep spring is compliant only in this trial.
        tryout('all angles / cap + R0.10',ref,pin(x,-115,HEIGHT,6.025,154),opened,moving)
        tryout('maximum link + R0.10',ref,pin(x,-90,HEIGHT,3.425,137.31),opened,
               moving|{'FS_FH'+ref[1:]+'_Seat'})
        # Access to a released carrier after the spring projects it. Finger
        # pads on the two sides, then full axial pull of the pinched cap.
        for sign in (-1,1):
            tryout('pinch pad '+str(sign),ref,
                   pin(x+sign*12.925,-115,HEIGHT,7,115),opened,moving)
        tryout('clear 25 diameter hand tool',ref,pin(x,-115,HEIGHT,12.5,115),opened,moving)
    print('Access with',len(neighbors),'neighbor objects,',len(trials),'checks',flush=True)
    return trials

def fits(fixed):
    fits=[]
    def trial(name,nominal,loss,unit='mm'):
        fits.append([name,round(nominal,6),loss,round(nominal-loss,6),unit])
    for a,b,n,loss in [('FS_FH501_Socket','FS_W02','Kelvin drop',.45),
                        ('FS_FH1101_Socket','W01_M01','shunt force',.45),
                        ('FS_FH501_CapTabBoot','DP2_L8200','Control',.45),
                        ('FS_Door','MECH_Panel012','arm key',.45),
                        ('FS_T14_Guard','MECH_Trunk014','P3',.45),
                        ('FS_T14_Guard','MECH_Trunk018','P4',.45),
                        ('FS_FH501_Carrier','FS_Door','cover gap',.45),
                        ('FS_T16','DP2_Control','Control',.45),
                        ('FS_W02','FS_W01','Kelvin pair',.45),('FS_T17_Guard','FS_TeeBoot','overlap seat',0)]:
        trial(a+' to '+b+' / '+n,fixed[a].distToShape(fixed[b])[0],loss)
    for label,d,e in [('cap radial',(12.2-11.85)/2,.10),('fuse radial',(7.2-6.65)/2,.10),
                      ('nut pocket radial',11.65-19/(3**.5),.30),('screw slot side',.1,.05),
                      ('cap slot side',.4,.15),('M16 radial',(16.1-15.9)/2,.075),
                      ('lug axial model',1,.56),('thin driver radial',11.65-11.4,.15),
                      ('captive thread retracted',7-10.5+RETRACT,.2),
                      ('hinge diametral play',.3,.1),('cover compression low',.25,.1),
                      ('cover compression high',.25,-.1)]:trial(label,d,e)
    return fits

def run(mode,tmp):
    if mode not in ('mesh','build','verify','record'):raise ValueError(mode)
    target=D.parent/'Service.FCStd'
    verify=mode=='verify'
    if mode=='build':
        import FreeCADGui as Gui
        Gui.showMainWindow()
        App.ParamGet('User parameter:BaseApp/Preferences/Document').SetBool('CreateBackupFiles',False)
        App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
    meta={m['key']:m for m in rows(D/'Source.csv')}
    doc=App.openDocument(str(D.parent/'Source.FCStd'))
    doc.recompute()
    fixed={o.Members:o.Shape for o in doc.Objects if o.TypeId=='Part::Feature'}
    assert fixed.keys()==meta.keys()
    moved_parts={k:service_pose(meta[k],v) for k,v in fixed.items()}
    if mode in ('mesh','build'):
        cards=[Piece('Source',meta[k]['deck'],k,meta[k]['title'],meta[k]['rgb'],s) for k,s in moved_parts.items()]
        build.mesh('Service',cards,tmp)
        if mode=='mesh':return
        doc.Label='COLD ONLY / F501 withdrawn / HOLD'
        for k,t in moved_parts.items():
            if t is not fixed[k]:doc.getObject(k).Shape=t
        doc.Review.set('A1','COLD ONLY / HOLD')
        doc.Review.set('A3','F501 withdrawn')
        doc.Review.set('A4','Isolate battery + bus')
        doc.Review.set('A5','Stored charge / verify zero')
        doc.recompute()
        view=Gui.activeDocument().activeView()
        view.setCameraOrientation(App.Rotation(Z,43).multiply(App.Rotation(X,66)))
        view.fitAll()
        doc.saveAs(str(target))
    App.closeDocument(doc.Name)
    if mode in ('mesh','build'):return
    reopened=App.openDocument(str(target))
    reopened.recompute()
    actual={o.Members:o.Shape for o in reopened.Objects if o.TypeId=='Part::Feature'}
    assert len(actual)==len(moved_parts)
    for k,t in actual.items():
        expected=moved_parts[k]
        assert t.isValid() and len(t.Solids)==len(expected.Solids)
        assert max(abs(a-b) for a,b in zip(bounds(t),bounds(expected)))<1.e-5,k
        assert abs(t.Volume-expected.Volume)<1.e-5,k
    App.closeDocument(reopened.Name)
    def report(name,header,data):
        f=D/(name+'.csv')
        p=tmp/f.name if verify else f
        write(p,header+' status',[[*r,'HOLD'] for r in data])
        if verify:assert p.read_bytes()==f.read_bytes(),name
    report('ServiceReopen','features moved solids',[[len(actual),sum(t is not fixed[k] for k,t in moved_parts.items()),
           sum(len(t.Solids) for t in actual.values())]])
    report('FuseContacts','a b role gap_mm',contacts(fixed))
    report('FuseFit','pair nominal trial residual units',fits(fixed))
    report('FuseAccess','target test x0 y0 z0 x1 y1 z1 candidates hits keys',screen(fixed,meta,deployed()))

if __name__=='__main__':run(sys.argv[1],Path(sys.argv[2]))
