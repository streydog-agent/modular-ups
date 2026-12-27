"""One-head installed quantity screen. Never infer purchasing from it."""
from collections import Counter
from decimal import Decimal
from capture import read
from fit import HERE
from over import P
from budget import VERIFY


def sets():
    for scope,base in [('IO1','Head'),('OV1','Over')]:
        items=Counter(r['MPN'] for r in read(P/(base+'Pins.csv')) if r['Kind']!='ALIAS')
        yield scope,items


def scale():
    rates={}
    for source,col in [('cost/Rates','rate'),('transfer/Estimates','family')]:
        for item in read(VERIFY/(source+'.csv')):
            rates[item[col]]=tuple(Decimal(item[k]) for k in ('low','plan','high'))+(source,)
    return rates


def unit(mpn,n):
    for item in read(HERE/'Offers.csv'):
        if item['mpn']==mpn:
            return ((Decimal(item['USD_at_1']),)*3+('Offers',item['stock'],1))
    for source in ('cost/Offers','cost/Benchmarks','transfer/Catalog'):
        for r in read(VERIFY/(source+'.csv')):
            if r['mpn']!=mpn or r.get('channel','Catalog')!='Catalog':continue
            if int(r['moq'])>n or int(r['increment'])>1:continue
            tiers=[t.split('@') for t in r.get('USD_each',r.get('USD','')).split()]
            eligible=[(int(q),Decimal(d)) for q,d in tiers if int(q)<=n]
            if not eligible:continue
            level,price=max(eligible)
            return (price,)*3+(source,r['stock'],level)
    # Include an unavailable reel scale only as an explicit estimate.
    keys=[('PLT','PLT'),('TNPW','TNPW'),('LTC6993','LTC6993'),('CRCW','RES'),
          ('RC2512','HV'),('RC','RES'),('C1206','BULK'),('C','CAP'),('GRM','BULK'),
          ('SS24','TVS'),('SMCJ','TVS'),('2N7002','LOGIC_IC'),('LTV','OPTO'),
          ('SN74LV165','SUP'),('SN74LVC','LOGIC_IC'),('TPS3808','SUP'),
          ('REF50','REF'),('RFQ-S01','SWITCH')]
    keys.extend([('RFQ-BOND','EARTH'),('RFQ-U','AC_ID'),('RFQ-ELECTRODE','CONTACT'),
                 ('RFQ-1G','HV'),('RFQ-NO','SWITCH'),('BSS84','BSS84'),('0467','FSIG'),
                 ('ATTINY','ATTINY'),('ADS131','ADCM'),('OPA','AMP'),('TPS','PASS'),
                 ('RT06','PRECR'),('LTO','PULSE'),('DRV','AMP'),('P70','PILOT'),
                 ('TLV809','SUP'),('SN74','LOGIC_IC')])
    key=next((k for tag,k in keys if mpn.startswith(tag)),None)
    assert key,mpn
    lo,plan,hi,file=scale()[key]
    return (lo,plan,hi,file+'/'+key,'allowance',0)


def lines(name,count):
    for p,n in sorted(count.items()):
        if n==0:continue
        assert n>0
        lo,m,hi,key,state,q=unit(p,n)
        yield name,p,n,key,state,q,lo*n,m*n,hi*n


def summary():
    for name,items in sets():
        yield from lines(name,items)


def totals(scope,items,note):
    rows=list(lines(scope,items))
    return (scope,sum(items.values()),sum(i[2] for i in rows if i[5]),
            *(sum(r[k] for r in rows) for k in (6,7,8)),note)


def options():
    io,ov=(x[1] for x in sets())
    assert sum(io.values())==67 and sum(ov.values())==259
    yield totals('IO1',io,'HeadIO, includes S98603. Credit U2121 removal only in a new integrated ledger')
    yield totals('OV1',ov,'Shared Guardian host. Fuses and lead-end limiters included')
    for name,x in [('IO1',io),('OV1',ov)]:
        subset=Counter({p:n for p,n in x.items() if p.startswith('PLT')})
        yield totals(name+' PLT',subset,'Subset. Verify suffix, drift, sorting loss and price')
    # Same gate inventory with single packages instead of the 22 shared ones.
    # Each extra logic package consumes another bypass and requires placement.
    expanded=ov.copy()
    for part,replacement,copies in [
            ('11ABQAR','1G11DCKR',24),('32ABQAR','1G32DCKR',30),
            ('74ABQAR','1G74DCUR',4),('2G04DCKR','1G04DBVR',4),
            ('2G17DCKR','1G17DBVR',4)]:
        expanded.pop('SN74LVC'+part)
        expanded['SN74LVC'+replacement]+=copies
    extra=sum(expanded.values())-sum(ov.values())
    expanded['C0603C104K5RACTU']+=extra
    assert extra==44
    yield totals('OV1 single gates',expanded,'Electrical function count only. 44 more logic sites, 44 decouplers')
    # Keep two independent channels and overvoltage thresholds. RFQ four
    # resistor networks per lane instead of six window and two gain sites.
    trial=ov.copy()
    for v,n in [('2002',4),('5761',4),('1001',2),('2102',2),('1003',2)]:
        trial['PLT0805Z'+v+'LST1']-=n
    trial['TNPW12061M00BEEA']-=2
    low,plan,high=scale()['MATCH'][:3]
    row=totals('OV1 network scale',trial,'')
    yield row[0],row[1]+8,row[2],*(row[i+3]+16*t for i,t in enumerate((low,plan,high))),(
           'Unselected 8 matched pairs, 16 MATCH elements. Prove tracking, leakage, package, polarity and 4 mV window')


def tables():
    yield 'Increment','Scope MPN Sites Basis Availability Tier Low_USD Plan_USD High_USD',summary()
    yield 'Trade','Scope Sites TierSites Low_USD Plan_USD High_USD Limit',options()
