"""Match the actual FreeCAD terminal solids to native-derived board coordinates."""
from pathlib import Path
import csv
import sys
import FreeCAD as App
import Part

D = Path(__file__).resolve().parent
M = D.parents[1]/'mechanical/reports'


def rows(file):
    with file.open() as f:
        return list(csv.DictReader(f))


def box(s):
    b = s.BoundBox
    return [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]


def inspect():
    doc = App.openDocument(str(M.parent/'Source.FCStd'))
    doc.recompute()
    parts = {o.Members:o.Shape for o in doc.Objects if o.TypeId=='Part::Feature'}
    assert len(parts)==len(rows(M/'Source.csv'))
    lands = {board:[(s,box(s)) for s in parts['DP1_'+board+'_Lands'].Solids]
             for board in ('Power','Control')}
    routing = {}
    for row in rows(M/'Source.csv'):
        if row['deck']=='Harness' and row['title'].startswith('J'):
            routing[tuple(v.strip() for v in row['title'].split('/'))] = row['key']
    assert len(routing)==39
    pads = {(p['board'],p['ref']):p for p in rows(M/'Lands.csv') if p['ref'].startswith('J')}
    data = [['net','board','ref','terminal','mate','pad_gap_mm','mate_gap_mm','inset_mm','release']]
    def contact(board, ref, net, key, wire):
        p = pads[board,ref]
        assert p['net'].lstrip('/')==net and p['pin']=='1'
        u,v,w,h = (float(p[i]) for i in ['u','v','width','depth'])
        if board=='Power':
            x,y = 77-u,107+v
            z = 88.85 if p['face']=='B.Cu' else 90.55
        else:
            x,y = 8+u,25+v
            z = 15.65 if p['face']=='B.Cu' else 13.95
        # Match the one physical pad by centre, outline and outside face.
        target, = [s for s,(a,b,c,d,e,f) in lands[board]
                   if max(abs((a+d)/2-x),abs((b+e)/2-y),abs(d-a-w),abs(e-b-h),
                          min(abs(c-z),abs(f-z)))<1.e-5]
        a,b,_,d,e,_ = box(parts[key])
        inset = min(a-x+w/2,x+w/2-d,b-y+h/2,y+h/2-e)
        land_gap = parts[key].distToShape(target)[0]
        wire_gap = parts[key].distToShape(parts[wire])[0]
        data.append([net,board,ref,key,wire,round(land_gap,6),round(wire_gap,6),round(inset,6),'HOLD'])
        assert inset>0 and max(land_gap,wire_gap)<1.e-5,(ref,data[-1])
    for p in rows(D.parents[1]/'firmware/sync/Pairs.csv'):
        a,b,n = p['Power'],p['Control'],p['net']
        if n=='L_IN':
            for board,j in [('Power',a),('Control',b)]:
                contact(board,j,n,'MP_'+j+'_Joint','MP_J589_Cu')
        else:
            wire = routing[a,n,b]
            for board,j in [('Power',a),('Control',b)]:
                contact(board,j,n,routing[j,n,'contact allowance'],wire)
    for key in rows(M/'Formed.csv'):
        if key['start']=='J589':
            continue
        j = key['start']
        cu = 'MP_'+j+'_Cu'
        contact('Power',j,key['net'],'MP_'+j+'_Joint',cu)
        toe = parts['MP_'+j+'_Toe']
        blade = parts['MP_'+key['end'].replace('.','_')]
        assert max(toe.distToShape(blade)[0],toe.distToShape(parts[cu])[0])<1.e-5
    contact('Power','J552','PGND','MECH_Power090','MECH_Power089')
    contact('Control','J563','PGND','W01_F563','MP_M06')
    assert parts['MECH_Power089'].distToShape(parts['MP_M06'])[0]<1.e-5
    assert len(data)==35
    App.closeDocument(doc.Name)
    return data


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--write'])
    data = inspect()
    path = D/'Contacts.csv'
    if '--write' in sys.argv:
        with path.open('w') as f:
            csv.writer(f,lineterminator='\n').writerows(data)
    with path.open() as f:
        assert list(csv.reader(f))==[list(map(str,row)) for row in data]
    print('Verified',len(data)-1,'terminal envelopes and nominal land contacts. HOLD.')
