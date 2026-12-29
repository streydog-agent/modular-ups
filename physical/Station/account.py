"""Reconcile station hardware against the electrical kit by installed instance.

A family name on a turned target describes its physical profile. It does not
imply that a four-contact assembly, a single part and a harness are counted
the same way. Preserve raw IDs and map that distinction here.
"""
from collections import Counter
from datums import HERE,PHYSICAL,INTERCONNECT,read
from math import isclose
import csv,io,sys


OUTPUT=HERE/'FitRegister.csv'
PACK=HERE/'Exchange'
LEADS={
    '0314020.MXP':'One inline F101 per positive lead, inside FH101',
    '01500603Z':'Covered FH101 with 14 AWG loop. Short unfused tail to BU-111-2',
    '19164-0077':'SP101 sealed 14 to 10 AWG step-down on the fused side only',
    'BU-111-2':'Red Mueller clip, cable arm only',
    'BU-111-0':'Black Mueller clip, cable arm only',
    'C3-CLIP-SLEEVE':'Breakout and bead mount at each jaw',
    'PTF564K9900BYEK':'Two resistors per jaw',
}
OUTSIDE={
    **LEADS,
    'C3-PWM-SLEEVE':'Two unused fan wire ends per station, separate sleeves',
    'C3-TAP-2':'J104 two captive branch points per station assembly',
    'C3-CU-TAP':'W9601 permanent branch with support',
    'C3-RH025-PAIR':'Off-board resistor pairs to R414 R503 R504',
    'C3-RH050-PAIR':'Off-board resistor pair to R415',
}
SPECIAL={
    'C3-BOOT-6':('assembly','Plug/Shell','Count a matched inlet and removable boot per station'),
    'C3-CAM-K':('assembly','Cap/Cam1Stud Cap/Cam2Stud','Cams include bushing, tip and locknut'),
    'C3-CAM-ADJ':('assembly','EndRole/S9671Grade EndRole/S9673Grade VacantRole/S9671Grade VacantRole/S9673Grade',
                  'Captive stop and matched disc by installed switch. Keep both calibrated positions independent'),
    'C3-CUP-A':('assembly','Station/A_J1801_C1_cup','One four-place holder. Targets separate in LAND23'),
    'C3-CUP-B':('assembly','Station/B_J1802_C1_cup','One four-place holder, four seats. P70 separate'),
    'C3-CUP-K':('assembly','Cap/J1803_C2_cup','One holder. Only C2 and C3 occupied'),
    'C3-END-2':('assembly','Cap/Cover','Insulating shroud, coded blank and formed lid'),
    'C3-FEC-POD':('assembly','Station/501Pod Station/1101Pod','Two insulating glands and separate aperture per holder'),
    'C3-LAND23':('assembly',' '.join('Station/A_J1801_C'+str(i)+'_cup' for i in range(1,5))+
                 ' Cap/J1803_C2_cup Cap/J1803_C3_cup','Individual turned target, physical profile C3-CUP-A'),
    'C3-PANEL-GUARD':('partial','Station/Door_Panel','Cover, captive screw, key, hinge and STOP. Check retaining ring detail'),
    'C3-RAIL-A':('partial','Station/A_Body','Keeper and opposed shutters. Characterize float and captive bridge retention'),
    'C3-RAIL-B':('partial','Station/B_Body','Guides and opposed shutters. Characterize float and captive bridge retention'),
    'C3-START-PLUNGER':('partial','Station/StartStem','Captive return spring and stop. Measure force and release in guide'),
    'C3-THERM-FIX':('assembly',' '.join('Station/TS'+s+'Shoe' for s in
                    '414 415 503 504 9410 9411 9413 9414 9415'.split()),'Keeper plus dielectric interface, preload pending'),
    'C3-Y172-BLIND':('assembly','Station/APlug1','One pair of insulating blanks at Z66 and Z78'),
}
# Piece counts assigned by electrical kit. A separate carrier BOM is owned
# by Load. The INV and INVguard stock must never be added to these counts.
EXPECTED={'Station':3,'Pilot':1,'Member':2,'EndRole':1,'VacantRole':2,'Plug':3,
          'InletGuard':3,'LeadGuard':3,'Cap':1,'stationlock':2,'Keylock':1,
          'Power':3,'Control':3,'Aguard':1,'Aguardrear':1,'Aguardlock':1}


def allocation():
    poses=read(PACK/'Poses.csv')
    load=read(PHYSICAL/'Load'/'Exchange'/'Poses.csv')
    for state in ('Packed','Deployed'):
        group=[r for r in poses if r['Posture']==state]
        assert len(group)==len({r['Instance'] for r in group})
        pieces=Counter(r['Component'] for r in group)
        expected=Counter(EXPECTED)
        expected['Disengaged' if state=='Packed' else 'Engaged']=3
        if state=='Deployed':
            expected.update(('INV','INVlock','INVguard','INVrear'))
        assert pieces==expected,(pieces-expected,expected-pieces)
        partner=[r for r in load if r['Posture']==state]
        both=pieces+Counter(r['Component'] for r in partner)
        for k in ('INV','INVlock','INVguard','INVrear','Aguard','Aguardrear','Aguardlock','LoadParking','Pilot'):
            assert both[k]==1,(k,both[k])
        assert [r['Instance'] for r in group if r['Component']=='Pilot']==['S02_Pilot']
        for r in group:
            assert r['State']=='HOLD' and r['Quantity']=='1'
            u,v,w=[[float(r[c+k]) for k in 'xyz'] for c in 'UVW']
            for a in (u,v,w):
                assert isclose(sum(x*x for x in a),1.,abs_tol=1.e-8)
            for i in range(3):
                assert abs(u[i-2]*v[i-1]-u[i-1]*v[i-2]-w[i])<1.e-8
    return Counter(r['Component'] for r in poses if r['Posture']=='Packed')


def count():
    multiplier=allocation()
    entries=read(PACK/'StationParts.csv')+read(PACK/'Parts.csv')
    active={r['Assembly']+'/'+r['Instance']:r for r in entries if multiplier[r['Assembly']]}
    units={k:multiplier[r['Assembly']] for k,r in active.items()}
    def subtotal(matches):
        return sum(units[k] for k in matches)
    poses=read(PACK/'Poses.csv')
    limits=[min(float(p[axis])+float(r[axis+'0_mm']) for p in poses
                if p['Posture']=='Packed' and p['Frame']=='Row'
                for r in entries if r['Assembly']==p['Component']) for axis in 'XYZ']
    limits.extend(max(float(p[axis])+float(r[axis+'1_mm']) for p in poses
                      if p['Posture']=='Packed' and p['Frame']=='Row'
                      for r in entries if r['Assembly']==p['Component']) for axis in 'XYZ')
    assert all(abs(a-b)<.0001 for a,b in zip(limits,(-11.70,.35,.60,403.10,203.6,86.30))),limits
    cuts=read(HERE/'KeyHarness.csv')
    assert {r['Net'] for r in cuts}=={'END_H','END_L','END_Y','END_Z'}
    assert {r['Crimp'] for r in cuts}=={'J9107.S1','J9107.S2','J9107.S11','J9107.S12'}
    offerings=read(INTERCONNECT/'Kit.csv')
    bom=read(INTERCONNECT/'BOM.csv')
    table=io.StringIO()
    w=csv.writer(table,lineterminator='\n')
    w.writerow(('Item','Unit','Scheduled','Mechanical_basis','Matched','Owners','Instances','Note','State'))
    totals=Counter()
    assert set(OUTSIDE)<={r['Item'] for r in offerings}
    for r in offerings:
        key=r['Item']
        qty=int(r['Quantity'])
        assert qty==sum(int(b['Kit']) for b in bom if b['Item']==key)
        who='Station'
        basis='geometry'
        note=''
        refs=[k for k,v in active.items() if v['Part']==key]
        length=0.
        if key in OUTSIDE:
            assert not refs,key
            who,basis,note=('Case' if key in LEADS else 'Harness'),'assigned',OUTSIDE[key]
        elif r['Unit']=='mm':
            basis='allowance'
            who='Harness + Case' if key=='C3-K10' else 'Harness'
            note='Use route cut records by owner, including termination and slack'
            if key=='C3-FLEX-24':
                assert set(refs)=={'Cap/'+c['Net'] for c in cuts}
                who='Station + Harness + Case'
                length=sum(float(c['NominalCut_mm']) for c in cuts)
                note=f'Cap includes {length:.3f} nominal of 168 scheduled. Rough 207 nominal, 211 upper in Purchase.csv. Count once'
            else:
                assert not refs
        elif key in SPECIAL:
            basis,codes,note=SPECIAL[key]
            refs=codes.split()
        elif key=='NTCLE100E3103JB0':
            who='Station + Case'
            basis='split'
            note='One RT1401 inlet probe per station. Case adds RT101 and RT102 at the jaws'
            assert subtotal(refs)==3 and qty==9
        total=subtotal(refs)
        if basis in ('geometry','assembly','partial'):
            assert total==qty,(key,total,qty)
        totals[basis]+=1
        matched=total
        if r['Unit']=='mm':
            matched=round(length,3) if length else 0
        w.writerow((key,r['Unit'],qty,basis,matched,who,' | '.join(refs),note,'HOLD'))
    for r in read(PHYSICAL/'Power'/'Assembly.csv'):
        if r['Population']=='CHASSIS':
            assert active['Station/'+r['Ref']]['Part']==r['MPN']
    print(len(offerings),'kit rows plus four Power chassis placements.',dict(totals),flush=True)
    return table.getvalue()


if __name__=='__main__':
    table=count()
    if '--write' in sys.argv:
        OUTPUT.write_text(table)
    assert table==OUTPUT.read_text()
