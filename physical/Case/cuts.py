"""Wire form cards, source-end paths and installed electrical cross-checks."""
from tempfile import TemporaryDirectory
from datum import *
from loom import CORES,FREE,packed,deployed
from breakout import STRIP,BARE,INS,PARTS,tag,breakout,mouth,flex
from bead import NTC,PTF
from lead import CLIPS,LINK,HOLDER,SPLICE,BODY_X,BODY_L,ENTRY
import holder


def electrical(fused,hot):
    # FUSED_P intentionally has two conductor classes joined at SP101.
    # Keep the two factory ends separate from the rough stock allocations.
    legs=[r for r in rows(EL/'Wires.csv') if r['Scope']=='Station']
    ordinary=[r for r in legs if r['Group']!='FH101 tail']
    wires={r['Net']:r for r in ordinary}
    tails=[r for r in legs if r['Group']=='FH101 tail']
    assert len(tails)==2 and 'TOOTH_P' not in wires
    assert sum(r['Net']=='FUSED_P' for r in ordinary)==1
    for net,a,b,length in (('TOOTH_P','JAW1.2','F101.1',hot),
                           ('FUSED_P','F101.2',SPLICE+'.A',fused)):
        leg,=[r for r in tails if r['Net']==net]
        assert set(leg['Terminals'].split(' / '))=={a,b}
        assert (leg['Material'],leg['AWG'],leg['Segments'],leg['State'])==(HOLDER,'14','1','HOLD')
        assert abs(float(leg['mm_each'])-length)<.001
        assert abs(float(leg['mm_total'])-length)<.001
    pins={r['Pad']:r for r in rows(EL/'Pins.csv') if r['Scope']=='Station'}
    bill=rows(EL/'Kit.csv')
    kit={r['Item']:int(r['Quantity']) for r in bill}
    for ref,item in [('JAW1',CLIPS[0]),('JAW2',CLIPS[1]),('FH101',HOLDER),('SP101',SPLICE)]:
        row,=[r for r in bill if r['Item']==item]
        assert (row['Locations'],row['State'])==('Station/'+ref,'HOLD')
    assert not any(k in kit for k in ('C3-SOURCE-314','C3-CLIP-P','C3-CLIP-N'))
    contacts={r['Instance']:r['Part'] for r in rows(STATION/'Exchange'/'StationParts.csv')
              if r['Assembly']=='Plug'}
    def pin(p,net,part):
        a=pins[p]
        assert (a['Net'],a['Item'],a['State'])==(net,part,'HOLD'),(p,a)
    def direct(net,a,b,part):
        wire=wires[net]
        assert set(wire['Terminals'].split(' / '))==set([a,b])
        assert wire['Material']==part and wire['State']=='HOLD'
        return wire
    paths={}
    assert kit[HOLDER]==kit[SPLICE]==kit[LINK]==3 and contacts['J110_body']=='43020-1000'
    assert kit['C3-CLIP-SLEEVE']==6
    for idx in (1,2,3,6,7,8):
        pin('J110.'+str(idx),'NC','43020-1000')
        assert 'J110_C'+str(idx) not in contacts
    assert kit[PTF]>=12 and kit[NTC]>=6
    for i,pole in enumerate('PN'):
        n=str(i+1)
        end='JAW'+n
        cable='W10'+n
        connector='JBAT1.'+n
        post='POST_'+pole
        tooth='TOOTH_'+pole
        link='CABLE_'+pole
        clamp=CLIPS[i]
        assert kit[clamp]==3
        pin(end+'.1',post,clamp)
        pin(end+'.2',tooth,clamp)
        direct(post,'BT101.'+n,end+'.1','integral')
        if i==0:
            pin('F101.1',tooth,LINK)
            pin('F101.2','FUSED_P',LINK)
        hot='FUSED_P' if i==0 else tooth
        crimp=SPLICE+'.B' if i==0 else end+'.2'
        pin(cable+'.1',hot,'Boundary')
        pin(cable+'.2',link,'Boundary')
        pin(connector,link,'C3-PP-2')
        direct(link,cable+'.2',connector,'integral')
        force=direct(hot,cable+'.1',crimp,'C3-K10')
        assert contacts['JBAT1_'+n+'_contact']=='261G3-LPBK'
        paths[i,'F']=(connector,'261G3-LPBK',crimp,cable,link,hot,force)
        for j,k in enumerate('AB'):
            idx=str(4+5*i+j)
            entry='J110.'+idx
            device='RT10'+n+'.'+str(j+1)
            resistor='R'+str(10106+10*i+j)
            net='CLIP_'+pole+'_T'+'HL'[j]
            inner='RT_'+'HL'[j]+'_'+pole
            pin(entry,net,'43020-1000')
            pin(device,inner,NTC)
            pin(resistor+'.1',inner,PTF)
            pin(resistor+'.2',net,PTF)
            assert contacts['J110_C'+idx]=='43031-0002'
            duo=direct(net,entry,resistor+'.2','C3-FLEX-24')
            paths[i,k]=(entry,'43031-0002',resistor+'.2',device,net,net,duo)
        for k in CORES:
            wire=paths[i,k][-1]
            assert wire['AWG']==('10' if k=='F' else '24')
            assert wire['Segments']=='1' and wire['mm_each']=='650'
    return paths


def exported(directory):
    fused,hot,_=holder.tails(Model('Loop'))
    paths=electrical(fused,hot)
    cards=[]
    schedule=[]
    segments=['State','Frame','Instance','Feature','Operation','Radius','Angle_deg',
              'X','Y','Z','Tx','Ty','Tz','Developed','Revision']
    for i,pole in enumerate('PN'):
        m,plug,rows=breakout(i)
        schedule.extend([['Both','Plug',pole,*r,'HOLD'] for r in rows])
        base={}
        for state,u in [('Packed',packed(i)),('Deployed',deployed(i))]:
            heel,tail,records=mouth(i,state)
            schedule.extend([[state,'Jaw'+pole,pole,*r,'HOLD'] for r in records])
            for j in ([None] if state=='Packed' else range(3)):
                path=u if j is None else deployed(i,j)
                label='Lane' if j is None else 'S0'+str(j+1)
                for k,(v,w,od) in {'Sleeve':(0.,0.,6.80),**CORES}.items():
                    bend=path.path(tag(i,k),od,v,w)
                    if k=='Sleeve':
                        assert abs(bend.length-FREE[i])<1.e-7
                    else:
                        assert abs(bend.length-u.developed(k))<1.e-7
                    schedule.extend([[state,label,pole,*r,'HOLD'] for r in bend.rows])
            for k in CORES:
                full=round(plug[k]+u.developed(k)+tail[k],8)
                if state=='Packed':
                    base[k]=full
                assert base[k]==full
                start,contact,end,link,net1,net2,wire=paths[i,k]
                assert full<float(wire['mm_each']) and wire['Material']==PARTS[k]
                target=round(full,1)
                rough=target if k=='F' else round(full+7.)
                cards.append([state,tag(i,k),3,'Alpha '+('6719' if k=='F' else '6712'),
                    PARTS[k],wire['AWG'],INS[k],BARE[k],start,contact,net1,STRIP[k],
                    end,net2,(holder.WET if i else holder.STRIP) if k=='F' else 3.,link,*[round(a,6) for a in (
                        plug[k],u.developed(k),tail[k],flex(i,state,k),full,3.*full)],wire['mm_each'],rough,1.5,target,1.5 if k=='F' else 1.,
                    'Fixed' if k=='F' else 'Add actual neutral minus %g and fit PTF'%FREE[i],
                    0.,'HOLD'])
        print(pole,base,flush=True)
    for r in schedule:
        if r[4]=='Bend':
            low=42. if r[3].endswith('Sleeve') else (19.1 if '_F_' in r[3] or r[3].startswith('Source') else 8.)
            assert r[5]>=low-1.e-6,r
        if isinstance(r[5],float):
            r[5]=round(r[5],7)+0.
    with (directory/'Cuts.csv').open('w',newline='') as f:
        data=csv.writer(f,lineterminator='\n')
        data.writerow(['State','Piece','Sets','Candidate','Allocation','AWG','MaxOD','BareGauge',
            'MovingPad','Contact','PlugNet','PlugStrip','JawPad','JawNet','JawStrip','Boundary_or_RT',
            'Plug','Free','Heel','IncludedBow','EachCut','ThreeCuts','BudgetEach','Rough','RoughPlusMinus','Fitted','FittedPlusMinus','Adjustment','FinalEndSlip','Revision'])
        data.writerows(cards)
    with (directory/'Lays.csv').open('w',newline='') as f:
        data=csv.writer(f,lineterminator='\n')
        data.writerow(segments)
        data.writerows(schedule)

    assert fused+hot<19*25.4
    assert abs(fused-(BODY_X-holder.A_END+holder.STRIP))<1.e-6
    assert hot>ENTRY[0]-BODY_X-BODY_L+17.
    with (directory/'TailCuts.csv').open('w',newline='') as f:
        data=csv.writer(f,lineterminator='\n')
        data.writerow(['Item','Sets','Net','AWG','From','To','CutFromOuterFace','Strip','Fit','Revision'])
        for net,u,v,n,d in [('FUSED_P','F101.2',SPLICE+'.A',fused,holder.STRIP),
                            ('TOOTH_P','F101.1','JAW1.2',hot,holder.WET)]:
            data.writerow([HOLDER,3,net,14,u,v,round(n,6),d,
                           'One loop per lead. Trim from actual fit with seated fuse. Keep factory ends.','HOLD'])


if __name__=='__main__':
    if '--write' in sys.argv:
        exported(HERE)
    else:
        with TemporaryDirectory() as d:
            target=Path(d)
            exported(target)
            for k in ('Cuts.csv','Lays.csv','TailCuts.csv'):
                assert (target/k).read_bytes()==(HERE/k).read_bytes(),k
