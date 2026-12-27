"""Independent terms for pilot, running, interruption and quoted build-up."""
from collections import Counter
from itertools import product
from math import log
from peer import data
from materials import MPNS


def draw():
    # Active current pressure. Do not charge these through the sink again.
    items=[('tail','OPA2836 four amplifiers',6.0,'1.5 mA each upper'),
           ('tail','TLV3511 six comparators',12.,'2 mA each low output, characterize high'),
           ('tail','ISO7720F transmitting',4.2,'DC high maximum'),
           ('tail','six input arms',4.6,'Installed bound including local feedback and MID load'),
           ('tail','REF4 feed',(5.16-4.07)/(.562*.99),'562 ohm at low tolerance'),
           ('tail','divider',5.16/19.98,'ATL431 reference legs'),
           ('tail','reset pull',5.16/9.90,'Only while held, conservative concurrent'),
           ('tail','logic and UV',.20,'Static includes input and pull loading'),
           ('tail','ATL431 minimum',.035,'Excess returns through ATL431, qualify stability'),
           ('V5','isolation receiver',2.1,'Default F grade and DC high'),
           ('V5','seven exposed pulls',7*5.30/(22*.99),'Includes arm edge and bias request'),
           ('V5','two B1 veto pulls',2*5.30/9.90,'Counted here once'),
           ('V5','logic',.16,'Includes four remote NAND inputs and two latches'),
           ('V5','dynamic',.5,'Arming and transition allocation, no chatter')]
    for key,cap in [('tail',1.225/39.2/1.01*1e3),('V5',5.75)]:
        ss=[r for r in items if r[0]==key]
        for row in ss:
            yield *row,cap,None
        total=sum(r[2] for r in ss)
        assert total<cap
        yield key,'sum',total,'Validate peak and static loads',cap,cap-total


def bias():
    # VREF range covers temperature and differential in the 3-40 V range.
    for vin,tol,tamb in product((10.4,14.6,24.,29.2,31.5,35.,52.5),(.01,.025),(55,70,85,105)):
        r=39.2*(1-tol)
        i=1.27/r+.000100
        imin=1.225/(39.2*(1+tol))
        vdrop=vin-4.84-1.225
        pw=i*max(vdrop,0.)
        temp=tamb+59.6*pw
        dissip=i*vin
        room=vin-5.16-1.27-.2-3.
        good=vin<=31.5 and temp<125 and room>=0. and i<=.033 and imin>=.0309
        yield (vin,tamb,tol*100,imin*1e3,i*1e3,dissip,room,pw,temp,1.27**2/r,
               'screen' if good else 'reject')


def pilot():
    for row in data('overvoltage/Pilot.csv'):
        if row['model']!='B1' or row['case'] not in ('screen','meter','hot_FETs'):
            continue
        v=float(row['post_V'])
        cold=float(row['total_mA'])
        c=float(row['pilot_uF'])*1.e-6
        # 0.5 uA at 25 C only. Hot values are adversarial tests, not predictions.
        for name,leak in [('room_IDSS',.5),('selected_hot',12.),('hot',75.),('leaky',100.),('stuck_on',33000.)]:
            ma=cold+leak*.001
            target=23.3*ma
            delay=None
            if target<90:
                rc=23.3*c*log((1000*v-target)/(90-target))+.1
                delay=rc+2.+.5*c*(48.4**2-(v-4.5)**2)/(24.-.04*48.4)
            okay=ma<=3.75 and delay and delay<=20 and v<=29.2
            yield (row['case'],row['pilot'],v,cold,name,leak,ma,1000*(3.75-ma),target,delay,
                   'RC_only' if okay else 'reject')


def combined():
    for row in data('overvoltage/Concurrent.csv'):
        if row['method'] not in ('M1','M1_upper'):
            continue
        assert float(row['station_5_mA'])==5.75 and float(row['extra_post_mA'])==33.
        cmd=float(row['request_A'])
        assert abs(cmd+.033-11.485)<1e-9
        post=cmd+.033+.075+.1+.6
        mean=cmd+.033+.075+.1+.1
        for case,vsource,hot_r in [('24V',24.,.065),('29V2',29.2,.065),('tired',24.,.105)]:
            v=vsource-post*hot_r
            room=float(row['spare_W'])
            yield (row['case'],row['method'],case,vsource,hot_r*1000,cmd,post,mean,v,
                   .033*v,post*post*hot_r,float(row['SYS12_W']),room,
                   'capacity_only' if room>0 and v>=21.6 else 'reject')


def links():
    # Compare the fuse and wire resistor alternatives with the same bolted
    # fault sources. No credit for terminals above the stated DC interrupt.
    for kind,r in [('bare_10R',10.),('451_before_wire',.4541),('1k5_HP',1500.)]:
        for v,source,ambient in product((24.,31.5,35.,52.5),(.046,.105),(70,85,105,125)):
            hot=r*(1-.01-100e-6*abs(ambient-25))
            i=v/(source+hot)
            power=i*i*hot
            rating=result=None
            if kind=='451_before_wire':
                rating=300 if v<=32 else 50
                result='interrupt_unproven' if i<=rating else 'reject_interrupt'
            else:
                rating=(.1 if r==10 else 1.5)*min(1.,(155-ambient)/85)
                result='thermal_only' if power<rating else 'reject_hot'
            yield kind,v,source*1e3,ambient,hot,i,power,rating if r!=.4541 else None,(
                rating if r==.4541 else None),(.0442/i**2*1e6 if r==.4541 else None),result


def costs(folder,refs,labels):
    rates={r['MPN']:r for r in data(folder+'/Offers.csv')}
    assert set(rates)==set(refs.values()),sorted(set(rates)^set(refs.values()))
    for group in sorted(set(labels.values())):
        counts=Counter(v for k,v in refs.items() if labels[k]==group)
        for kit in (1,10,100):
            money=need=excess=rfq=off=0
            for part,c in sorted(counts.items()):
                r=rates[part]
                n=kit*3*c
                if not r['MOQ']:
                    assert r['Seller']=='RFQ'
                    rfq+=1
                    yield group,kit,part,c,n,None,None,None,None,None,None,'no_price'
                    continue
                assert len(r['SHA256'])==64 and r['URL'].startswith('https://')
                step=int(r['Step'] or 1)
                q=step*((max(n,int(r['MOQ']))+step-1)//step)
                tiers=[a.split('@') for a in r['USD_tiers'].split()]
                price=[float(p) for k,p in tiers if int(k)<=q][-1]
                live=q<=int(r['Qty_on_hand'])
                off+=not live
                money+=q*price
                need+=n*price
                excess+=q-n
                yield group,kit,part,c,n,q,q-n,price,n*price,q*price,q*price/kit,'listed' if live else 'stock_unverified'
            yield group,kit,'priced_subtotal',sum(counts.values()),3*kit*sum(counts.values()),None,excess,None,need,money,money/kit,(
                f'{rfq}_no_price_{off}_stock_unverified')


def prices():
    extra={r['Ref']:r['Candidate_MPN'] for r in data('../electronics/distribution/SharedStation/SenseParts.csv')
           if r['Sheet'] in ('SensePeak','SenseHalt') and int(r['Units_per_station'])}
    assert len(extra)==102 and len(MPNS)==7
    labels={k:'retained_shunts' for k in MPNS} | {k:'M1' for k in extra}
    yield from costs('metrology',extra|MPNS,labels)
