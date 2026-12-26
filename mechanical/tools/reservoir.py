"""C502 mechanical risks, conditional comparisons only. No new installed variants."""
from assemble import D,App,Part,V,rows,write,bounds,positive,box
from hardware import join
doc=App.openDocument(str(D.parent/'Source.FCStd'))
doc.recompute()
s={q.Members:q.Shape for q in doc.Objects if q.TypeId=='Part::Feature'}
b={k:bounds(q) for k,q in s.items()}

# Retain other objects. Remove only the reservoir's component, its local
# clamp, protective jacket, vent exclusion and solder. Each remedy first
# needs a free case and vent volume, before wires, insulation and support.
def retain(k):
    return not k.startswith(('DP2_C502','MP_Collar','MP_Bracket','MP_Jacket','MP_Vent'))
def clash(q):
    a=bounds(q)
    return [k for k in sorted(s) if retain(k) and positive(a,b[k]) and s[k].common(q).Volume>1.e-5]
def body(z,axis):
    v=V(60,147.5,z)
    if axis=='Z':
        case=box(55.75,135.25,z,8.5,24.5,54.3)
        vent=box(55.75,142.5,z+54.3,8.5,10,2.6)
    else:
        # Nominal 6.5 from lead axis to terminal plane. For +/- Y even
        # the pad pair would have to rotate. No lead routing credited.
        case=box(66.5,135.25,z-4.25,54.3,24.5,8.5)
        vent=box(120.8,142.5,z-4.25,2.6,10,8.5)
        for q in [case,vent]:q.rotate(v,V(0,0,1),{'X+':0,'X-':180,'Y+':90,'Y-':-90}[axis])
    return join(case,vent)
trials=[]
for axis in ('Z','X-','X+','Y+','Y-'):
    # First try front-mounted straight, then 90-degree orientations. Sweep
    # the most promising forward direction below the board, allowing the
    # lead length and inductance constraint to be relaxed for this screen.
    levels=[94.5] if axis=='Z' else list(range(82,24,-1)) if axis=='Y-' else [82]
    for z in levels:
        shape=body(z,axis)
        hits=clash(shape)
        trials.append([axis,z,*bounds(shape),len(hits),' '.join(hits),'HOLD'])
write(D/'ReservoirFit.csv','axis datum_Z x0 y0 z0 x1 y1 z1 clashes keys status',trials)
print('Candidate open cells',[(r[0],r[1]) for r in trials if not r[8]])
# Direct mechanical load path, independent from the two straight terminals.
# Width of each collar-to-stay and stay-to-frame joint verified by seating area.
def touch(a,c,vec):
    q=s[a].translated(V(*vec))
    return q.common(s[c]).Volume/V(*vec).Length
for j in ('0','1'):
    for a,c,area,vec in [('MP_Collar'+j,'MP_Bracket'+j,75,(.05,0,0)),
                         ('MP_Bracket'+j,'MECH_Boards021',75,(.05,0,0)),
                         ('MP_Jacket','MP_Collar'+j,125,(.05,0,0))]:
        x=touch(a,c,vec)
        assert abs(x-area)<1.e-5,(a,c,area,x)
# Interrogate the unclipped vent reach and the intervening axial space in the
# installed orientation. A floor hit is real, despite the open axial path.
vent=box(55,141.5,9,10,12,19)
assert not clash(vent)
assert abs(touch('MP_Vent','MECH_Base',(0,0,-1)) - 60)<1e-5
reservoir=[]
for name,a,c in [('vent to floor','DP2_C502','MECH_Base'),('sleeve to board','MP_Jacket','DP2_Power'),
                 ('lower collar to vent exclusion','MP_Collar0','MP_Vent'),('bracket separation','MP_Bracket0','MP_Bracket1')]:
    d=s[a].distToShape(s[c])[0]
    reservoir.append([name,round(d,5),'mm','HOLD'])
for g,m in [(30,14),(50,18)]:
    force=m/1000*g*9.80665
    # Two coordinates 37.5 and 60.5, upper/lower. CG assumed at mid-case 57.75.
    ratio=(57.75-37.5)/23
    for kind,share in [('two-support peak',ratio),('single-support sensitivity',1.)]:
        load=force*share
        for result,val,unit in [('reaction',load,'N'),('mean stress at 75 mm2',load/75,'MPa'),
                               ('mean stress at half engagement',load/37.5,'MPa'),
                               ('offset moment at S30',load*8.15,'Nmm')]:
            reservoir.append([str(m)+'g at '+str(g)+'g '+kind+' '+result,round(val,5),unit,'HOLD'])
write(D/'ReservoirSupport.csv','feature value units status',reservoir)
App.closeDocument(doc.Name)
