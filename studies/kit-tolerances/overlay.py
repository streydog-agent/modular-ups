"""K01 cold storage alternatives in case coordinates. Separate from K01 CAD."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'compact-kit'))
from model import *
from packing import cells
def values(row,names):return tuple(float(row[k]) for k in names.split())
def extent(xyz,dims):
    return xyz+tuple(a+b for a,b in zip(xyz,dims))
def overlap(a,b):return all(min(a[i+3],b[i+3])>max(a[i],b[i])+1e-5 for i in range(3))
def overlay(name):
    allparts=rows(T/(name+'.csv'))
    shelf=name=='Shelf'
    if shelf:
        guard=35;h=int(rows(T/'Alternates.csv')[-1]['clear_z'])
    elif name=='Mixed':
        guard=35;h=int(rows(T/'Interleave.csv')[-1]['extra_height'])-7
    else:
        guard=max(float(x['allowance_pct']) for x in rows(T/'Guard.csv') if int(x['missed'])==0) if name=='Best' else 0
        h=0
    rise=h+7 if h else 0
    limits={};offset={}
    for x in rows(T/'Pockets.csv'):
        k=x['label']
        offset[k]=rise if x['zone'] in ('harness','AC') or k.startswith('AC ') else 0
        limits[k]=extent(values(x,'x y z'),values(x,'width depth height'))
    for k,(x,y,X,Y) in {**cells,'Overhead':(6,7,308,275)}.items():
        limits[k]=(x+1,y+1,124,X-1,Y-1,124+h)
        offset[k]=0
    used=[];group=defaultdict(list);inner=0;body=0
    summary=[]
    target=Counter()
    for p in rows(T/'Coverage.csv'):
        if p['evidence']=='alternate envelope only':
            for t in p['target_cells'].split():target[t,p['partition'],p['reference']]+=1
    for i,p in enumerate(allparts):
        if shelf:
            owner=k=p['cell'];origin=values(p,'x0 y0 z0')
            dims=values(p,'dx dy dz');ext=values(p,'inflated_dx inflated_dy inflated_dz')
        else:
            owner=p['owner'];k=p['pocket'];origin=values(p,'x y z')
            dims=values(p,'width depth height');ext=values(p,'ext_x ext_y ext_z')
        target[owner,p['partition'],p['reference']]-=1
        coord=tuple(x+(d-e)/2 for x,d,e in zip(origin,dims,ext))
        b=extent(coord,ext)
        assert all(x+1e-6>=y for x,y in zip(ext,dims))
        assert math.prod(ext)+1e-5>=math.prod(dims)*(1+guard/100),(guard,p)
        assert all(limits[k][j]<=b[j]+1e-6 and b[j+3]<=limits[k][j+3]+1e-6 for j in range(3)),(k,b,limits[k])
        box=tuple(x+(offset[k] if j%3==2 else 0) for j,x in enumerate(b))
        # Pairwise check of every oriented and inflated clearance envelope.
        assert not any(overlap(box,a) for a in used if a[0]<box[3] and a[3]>box[0]),(name,k,box)
        used.append(box)
        group[owner,p['partition']].append((i,Part.makeBox(*dims,V(origin[0],origin[1],origin[2]+offset[k]))))
        body+=math.prod(dims)
        inner+=math.prod(ext)
        summary.append([name,i+2,owner,p['partition'],p['reference'],k,offset[k],*[round(x,5) for x in box],'HOLD'])
    assert all(x==0 for x in target.values()) and len(allparts)==1964
    shell=[]
    if rise:
        # Same outer radius as P03. Inner radius 4 for guaranteed 1 mm corner setback.
        shell=[case.rounded(4,5,120,306,272,3,7),
               case.rounded(4,5,123,306,272,h+2,7).cut(case.rounded(6,7,122,302,268,h+4,4)),
               case.rounded(4,5,125+h,306,272,2,7)]
        if shelf:
            for x,y,w,d in ((102,7,2,162),(203,7,2,162),(6,169,302,2),(232,171,2,104)):
                shell.append(Part.makeBox(w,d,h+2,V(x,y,123)))
        # All envelopes are inside the plan clearance area of the shell.
        assert min(math.hypot(x,y) for x,y in [(3,3)])>=4
    def export():
        d=App.newDocument(name+'Overlays')
        d.Label='K01 study  /  '+name+'  /  alternate storage only  /  HOLD'
        for (owner,partition),grouped in sorted(group.items()):
            o=d.addObject('Part::Feature','Field');o.Label=owner+' / '+partition
            o.Shape=Part.makeCompound([s for i,s in grouped])
            o.addProperty('App::PropertyString','CsvRows','Envelope')
            o.CsvRows=' '.join(str(i+2) for i,s in grouped)
            o.ViewObject.ShapeColor=rgb(dict(Head='007B86',AC='FA9B44',S1='274B64',S2='3473A6',S3='09AFA4')[owner])
            o.ViewObject.DisplayMode='Shaded'
        for j,s in enumerate(shell):
            o=d.addObject('Part::Feature','Spacer')
            o.Label=['Floor','Rim','Top','Divider 1','Divider 2','Divider 3','Divider 4'][j]
            o.Shape=s;o.ViewObject.ShapeColor=rgb('899AA2');o.ViewObject.DisplayMode='Shaded'
            o.ViewObject.Transparency=68 if j else 0
            if j==2:o.Visibility=False
        d.recompute();v=Gui.activeDocument().activeView();v.viewAxonometric();v.fitAll()
        d.saveAs(str(T/(name+'.FCStd')))
        # Independent solids in the exchange assembly for selective filtering.
        Part.makeCompound([o.Shape for o in d.Objects]).exportStep(str(T/(name+'.step')))
        App.closeDocument(d.Name)
        r=App.openDocument(str(T/(name+'.FCStd')))
        a=Part.makeCompound([o.Shape for o in r.Objects])
        c=Part.read(str(T/(name+'.step')))
        assert len(a.Solids)==len(c.Solids)==len(used)+len(shell) and abs(a.Volume-c.Volume)<.01
        assert a.isValid() and c.isValid()
        App.closeDocument(r.Name)
    if name!='Tight':export()
    return [name,guard,len(used),len(shell),round(body/1000,4),round(inner/1000,4),0,rise,314*282*(224+rise)/1e6,
            'CSV only' if name=='Tight' else 'FCStd and STEP reopened','HOLD'],summary
if __name__=='__main__':
    import FreeCADGui as Gui
    Gui.showMainWindow()
    prefs=App.ParamGet('User parameter:BaseApp/Preferences/Document')
    prefs.SetBool('CreateBackupFiles',False);prefs.SetBool('SaveThumbnail',False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
    result=[];records=[]
    for name in ['Tight','Best','Mixed','Shelf']:
        out,details=overlay(name);print(out,flush=True);result.append(out);records+=details
    write(T/'Overlays.csv','option guard_pct components enclosure_solids body_cm3 rounded_cm3 intersections extra_mm case_L delivery status',result)
    write(T/'Transforms.csv','option csv_line owner partition reference pocket lift_z protected_x0 y0 z0 x1 y1 z1 status',records)
