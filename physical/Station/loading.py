"""Nominal vertical lockstep and front insertion of the two-board cassette.

The front, rear, stop, facade and top deck are absent in this temporary state.
Test the limiting edges of the prismatic metalwork over the complete path.
There is no credit here for a populated lead set or production tolerance.
"""
from datums import HERE,PHYSICAL,read
from math import sqrt


LIFT=4.15


def loading():
    rows=[r for r in read(HERE/'Exchange'/'StationParts.csv') if r['Assembly']=='Station']
    placed={r['Instance']:r for r in rows}
    parts={name:[r for r in read(PHYSICAL/name/'Assembly.csv') if r['Population']=='FIT']
           for name in ('Power','Control')}
    def pos(item,k):
        return float(placed[item][k+'_mm'])
    def low(side,top):
        return min(top-1.67-float(r['Height_mm'] if r['Side']=='B' else r['Underhang_mm'])
                   for r in parts[side])
    def high(side,top,skip=()):
        return max(top+float(r['Height_mm']) for r in parts[side]
                   if r['Side']=='F' and r['Ref'] not in skip)
    moving=low('Power',9.20)
    upper=max(pos(k,'Z1') for k in placed if k.endswith('FilmB') or k in ('Pad1Film','Pad2Film'))
    gaps={'Bottom over spacers and pads':moving+LIFT-upper}
    assert low('Control',52.80)>high('Power',9.20,('C502',))
    # Only the soldered capacitor and its clip enter the high right bay.
    for name in ('TS9414Band','C502Sleeve'):
        assert pos(name,'Y1')<113.55
    right=max(pos(name,'X1') for name in ('TS9414Band','C502Sleeve'))
    gaps['C502 clip to right lip']=125.-7.80-right
    gaps['C502 clip to landing bosses']=126.-8.93-right
    gaps['C502 clip to right heads']=pos('ClampR86_6','X0')-right
    assert max(pos(k,'Z1') for k in ('StrainPressure','StrainSaddle'))+LIFT<56.75
    gaps['Upper stack to PP shelf']=65.10-high('Control',52.8)-LIFT
    # The signal heel stops at X12.50, whereas Control begins at X18.
    # Its height limit is therefore set by the cable radius instead.
    pairs=read(HERE/'Comb.csv')
    assert len(pairs)==31
    def crown(x):
        def z(r):
            r0=float(r['Centreline_R'])
            low=float(r['Z1'])-r0
            return low+sqrt((r0+.5*float(r['OD_limit']))**2-(float(r['X_tangent'])-x)**2)
        return max(z(r) for r in pairs)+LIFT
    head=placed['ClampL84_0']
    gaps['Comb arc to left heads']=float(head['Z0_mm'])-crown(float(head['X1_mm']))
    gaps['Comb arc to left lip']=58.30-crown(9.20)
    gaps['Comb arc to signal heel']=61.70-crown(12.50)
    gaps['Comb to seat doubler at rest']=31.80-pos('Doubler','Z1')
    # The right formed wire, C502 and its thermal strap remain behind the
    # front of the P1 shelf throughout travel. No uncovered Y travel beyond.
    assert pos('TS9414Band','Y1')<pos('B_Keeper','Y0')
    assert 116.15<right
    assert pos('CombL','X0')==2.2 and pos('StrainSaddle','X1')==122.5
    for k,v in gaps.items():
        print(k,round(v,3),'nominal')
        assert v>0.,(k,v)
    return gaps


if __name__=='__main__':
    loading()
