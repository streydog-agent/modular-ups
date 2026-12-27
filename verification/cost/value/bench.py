"""Delta-only personal-kit study. No connection to any physical equipment."""
from collections import Counter
from decimal import Decimal as D
import sys

import fit
from study import (board_schedule, build, keylist, money, rows, summary,
                   suppliers, total)

GATE = 'TPSI3050DWZR'
POSITIVE = 'LM74502DDFR'
RIBBON = '3365/26'
# One passive discharge per terminal pair. Do not combine the two rails.
POSITIVES = (
    ('Cpin', 'C1206C224K1RACTU', 2, 'VS and VCAP. Require effective capacitance'),
    ('Ren', 'RC0603FR-0710KL', 1, 'EN default low'),
    ('Rref', 'RT0603BRD0710KL', 1, '10 kΩ OV lower'),
    ('Rgs', 'RC0603FR-071ML', 2, 'Direct gate discharge. Check source current'),
    ('Rg', 'RC0603FR-0710RL', 2, 'Individual damping'),
    ('Zg', 'BZT52C12-7-F', 2, 'Individual gate clamps'),
)


def population(original, wiring):
    """One equipment set. Overlay before counting repeated gate components."""
    index = {(x['zone'], x['site']): x for x in original if int(x['per'])}
    used = set()
    for q in rows('BenchDelta'):
        site = q['zone'], q['site']
        if site in used or index.get(site, {}).get('item', '') != q['old']:
            raise ValueError('Duplicate or stale delta ' + str(site))
        used.add(site)
        if q['item']:
            index[site] = {k: q[k] for k in ('zone', 'site', 'per', 'process', 'item', 'function')}
        elif int(q['per']) == 0:
            del index[site]
        else:
            raise ValueError('Missing replacement ' + str(site))

    for move in rows('BenchMoves'):
        old = move['from'], move['site']
        new = move['to'], move['site']
        if old not in index or new in index:
            raise ValueError(move)
        index[new] = index.pop(old)
        index[new]['zone'] = move['to']

    # A wire cut is a continuous run. Three per-station leads land at the
    # preceding header. One tail with captive termination completes the line.
    replaced = {('H', 'SIG'), ('T', 'SIG'), ('S', 'THRU')}
    wires = [v for v in wiring if (v['host'], v['site']) not in replaced]
    if len(wiring) - len(wires) != len(replaced):
        raise ValueError('Unmatched chain loom')
    for zone, mm in (('S', 180), ('T', 95)):
        wires.append(dict(host=zone, site='IDC', mpn=RIBBON, per=1, mm=mm))
    wires.append(dict(host='S', site='Precharge', mpn='1881', per=2, mm=120))
    return list(index.values()), wires


def components(raw):
    alias = keylist(rows('BenchAliases'), 'before')
    for row in raw[:]:
        if row['item'] == POSITIVE:
            upper = {'P': ('RT0603BRD07100KL', 'RT0603BRB07180KL'),
                     'H': ('RT0603BRD07100KL', 'RT0603BRD0710KL'),
                     'B': ('RT0603BRD07470KL',)}[row['zone']]
            # Each physical positive switch needs its own charge pump and divider.
            for j,item in enumerate(upper):
                raw.append(dict(zone=row['zone'], site=row['site']+'.Rov'+str(j+1), item=item,
                                per=int(row['per']), process='smt', function='LM74502 upper divider'))
            for suffix, item, n, spec in POSITIVES:
                if row['site']=='U5014' and suffix in ('Rgs', 'Rg', 'Zg'):
                    n=1
                raw.append(dict(zone=row['zone'], site=row['site']+'.'+suffix, item=item,
                                per=int(row['per'])*n, process='smt', function=spec))
    for r in raw:
        if r['item'] in alias:
            r['item'] = alias[r['item']]['item']
    if len({(r['zone'], r['site']) for r in raw}) != len(raw):
        raise ValueError('Duplicate group')
    return raw


def kit(n=3):
    return total('Guarded', n, sys.modules[__name__])


def boards(n):
    stock = [r for r in rows('Boards') if r['host'] != 'D']
    for r in stock:
        if r['host']=='P':
            r.update(d_mm=145)
        if r['host']=='C':
            r.update(w_mm=77, d_mm=141)
    return fit.boards(stock,n)


class SourcesOnly:
    """Reprice unchanged Guarded hardware where the same MPN is carried."""
    GATE=GATE

    @staticmethod
    def population(raw, wiring):
        return raw,wiring

    @staticmethod
    def components(raw):
        return raw


class Substitutions(SourcesOnly):
    @staticmethod
    def components(raw):
        return components(raw)


TIERS=('low','plan','stress')
FREIGHT=(25,55,120)
DUTY=(D('0'),D('.25'),D('.50'))
BROKER=(0,20,60)
# Separate provisional adders. No removal credit, no stock or fit assumption.
K1=3*(6*D('2.50')+59*D('.10'))
R1=4*(4*D('4.00')+16*D('.25'))


def lock(result):
    quotes=keylist(rows('AlternateOffers'),'mpn')
    orders=keylist(result['Orders'],'mpn')
    terms=keylist(rows('ImportTerms'),'mpn')
    if set(terms)!={m for m in orders if orders[m]['vendor']=='LCSC'}:
        raise ValueError('import manifest')
    for m,q in quotes.items():
        if (len(q['digest'])!=64 or not q['listing'].startswith('https://') or
                orders[m]['sku']!=q['sku'] or orders[m]['vendor']!=q['dist']):
            raise ValueError(m)
    weight=D(0)
    for m,x in terms.items():
        o=orders[m]
        if (x['currency']!='USD' or x['sku']!=o['sku'] or o['buy']%int(x['split'])
                or not int(x['minimum'])<=o['buy']<=min(int(x['immediate']),int(x['sz']))):
            raise ValueError('unavailable split '+m)
        weight+=D(x['weight_g'])*o['buy']
    return dict(seller='LCSC',rows=len(terms),goods_g=weight,
                USD=sum(o['cash'] for o in orders.values() if o['vendor']=='LCSC'),
                territory='Shenzhen and immediate snapshot only. Destination unverified',
                condition='No tariff shipping or brokerage quote')


def demand(label,listed,imports,fixed,tax=D('0'),duty=D('0')):
    # Ask what reduction in all priced items at an unchanged seller mix
    # would hit the ceiling. Duties follow the reduced import value.
    raw=money(listed+fixed+duty*imports)
    gross=raw+money(raw*tax)
    allowed=(2000/(1+tax)-fixed)/(1+duty*imports/listed)
    return dict(stage=label,list_USD=listed,fixed_USD=fixed,import_USD=imports,
                duty_rate=duty,duty_USD=money(duty*imports),tax_rate=tax,
                tax_USD=money(raw*tax),gross=gross,over_2000=gross-2000,
                remaining_list_limit=money(max(0,allowed)),
                cut_list_pct=money(100*(1-allowed/listed)),
                achievable_by_goods_alone=allowed>=0)


def landed(result,fab,base,imports):
    fees=keylist(rows('Assembly'),'id')
    for r in build(result,fab,base):
        t=r['tier']
        i=TIERS.index(t)
        freight=r['shipping']-D(fees['Parcel'][t])+FREIGHT[i]
        fixed=r['parts']-base['listed']+freight+r['supplies_setup']+r['conversion']+BROKER[i]
        d=demand(t+' '+r['route'],base['listed'],imports,fixed,D(fees['tax'][t]),DUTY[i])
        yield dict(**{k:r[k] for k in ('tier','route','parts','fabrication_included',
                                       'SMT','hand','parcels','supplies_setup','conversion')},
                   imports_freight_included=FREIGHT[i],freight=freight,broker=BROKER[i],**d)


def ladder(base,imports,scenarios):
    lo=scenarios[0]
    goods=base['listed']
    parts=base['low']-goods
    for tag,charge in [('List only',0),('With boards',base['fab']),
                       ('With low unpriced',parts),
                       ('With self supplies',parts+lo['supplies_setup']),
                       ('With freight',lo['fixed_USD'])]:
        yield demand(tag,goods,imports,charge)
    for tag,charge,duty in [('With sales tax',0,0),('With import and brokerage',20,DUTY[1]),
                            ('Gross K1 sensitivity',20+K1,DUTY[1]),
                            ('Gross K1 and R1 sensitivity',20+K1+R1,DUTY[1])]:
        yield demand(tag,goods,imports,lo['fixed_USD']+charge,D('.08'),duty)


def groups(before,after,lo):
    old=keylist(before['Groups'],'zone')
    new=keylist(after['Groups'],'zone')
    for title,zones in [(v['name'],k) for k,v in new.items()]+[
            ('All station sites','JPCS'),('Both controller boards','HB'),
            ('Both logic populations','CH'),('All boards','PCHB'),('All','JPCSHBDTRK')]:
        def sumfield(data,key):
            return sum(data[z][key] for z in zones)
        a=sumfield(old,'paid_share')
        b=sumfield(new,'paid_share')
        yield dict(group=title,zones=zones,original_list_share=a,bench_list_share=b,
                   change=b-a,original_smt=sumfield(old,'smt'),bench_smt=sumfield(new,'smt'),
                   share_needed_pct=money(100*lo['over_2000']/b),
                   low_cash_if_free=lo['gross']-b)


def labor(r):
    smt=sum(x['smt'] for x in r['Groups'])
    hand=sum(x['holes'] for x in r['Groups'])
    crimp=sum(x['crimps'] for x in r['Groups'])
    direct=2*(3*(50+30+2)+40)
    for tier,s,h,c,d,i,enclosure,prep,shadow in [
            ('quick',180,20,35,50,300,25,10,25),
            ('mid',90,10,20,25,180,60,18,40),
            ('slow',45,5,10,15,90,120,30,60)]:
        hours=smt/s+hand/h+crimp/c+direct/d+(smt+hand)/i+enclosure+prep
        yield dict(tier=tier,smt=smt,hole=hand,crimp=crimp,direct_ends=direct,
                   SMT_per_h=s,PTH_per_h=h,crimps_per_h=c,ends_per_h=d,inspect_per_h=i,
                   placement_h=round(smt/s,2),sheet_loom_fit_h=enclosure,setup_h=prep,
                   self_h=round(hours,2),value_per_h=shadow,shadow_cost=round(hours*shadow,2),
                   provisional_added_h=round((65*3+4*20)*(1/s+1/i),2))


def exposure(r):
    # Manufacturing sensitivity only. Includes SMT and hand placements.
    for g in r['Groups']+[dict(zone='Kit',copies=1,
                               smt=sum(v['smt']+v['holes'] for v in r['Groups']),holes=0)]:
        count=(g['smt']+g['holes'])/g['copies']
        if count<1:
            continue
        for ppm in (10,50,100,500):
            yield dict(host=g['zone'],placements=int(count),illustrative_ppm=ppm,
                       expected_defects=round(ppm*count/1e6,5),
                       chance_clean_pct=round((1-ppm/1e6)**count*100,4),
                       ppm_for_90pct=round(1e6*(1-.9**(1/count)),3))


def aluminium():
    blanks=[(int(r['w']),28 if r['tag']=='S02' and i>3 else int(r['d']),r['tag']+'.'+str(i))
            for r in rows('Blanks') if r['stock']=='Al' for i in range(1,1+int(r['count']))]
    return fit.nest('Al',blanks+[(75,19,'FIN.'+str(i+1))for i in range(42)])


def reports():
    import absorption
    r=kit()
    a=total('Guarded')
    f=boards(3)
    manifests=lock(r)
    base=summary(r,f,'Bench',3)
    cases=[summary(inp,board_schedule('Guarded',3),label,3) for label,inp in [
            ('Guarded',a),('Same items',total('Guarded',3,SourcesOnly)),
            ('Selected substitutions',total('Guarded',3,Substitutions))]]
    cases.extend([base,summary(kit(4),boards(4),'Bench',4)])
    basket=list(landed(r,f,base,manifests['USD']))
    out=dict(r)
    out.update(Cases=cases,Fab=f,Suppliers=suppliers(r['Orders']),Build=basket,
               Density=list(fit.occupation('Bench',r['Placement'],f)),
               Steps=list(ladder(base,manifests['USD'],basket)),Labor=list(labor(r)),
               Sectors=list(groups(a,r,basket[0])),Yield=list(exposure(r)),
               Import=[manifests],Al=aluminium(),Phases=list(phases(r,f)),Drivers=list(drivers(r['Orders'])))
    out.update(absorption.reports())
    return {'Bench'+k:v for k,v in out.items()}


def phases(result,fab):
    """One pilot station and two repeats. No credit for a future order."""
    from study import screen
    q=keylist(rows('Offers'),'mpn')
    q.update(keylist(rows('AlternateOffers'),'mpn'))
    g=keylist(rows('Gaps'),'id')
    g.update(keylist(rows('AlternateGaps'),'id'))
    excess=Counter()
    total=D(0)
    orders=keylist(result['Orders'],'mpn')
    committed=Counter()
    for stage,zones,count,pools in [('Inert first station','JPCS',1,'PC'),
            ('Inert remaining station sets','JPCS',2,''),('Inert head','HB',1,'HB'),
            ('All stock looms rack and dock','TRKD',1,'')]:
        needs=Counter()
        for site in result['Placement']:
            if site['zone'] in zones:
                needs[site['item']]+=int(site['per'])*count
        items=allowance=D(0)
        for m,n in needs.items():
            committed[m]+=n
            if m in g:
                allowance+=D(g[m]['low'])*n
                continue
            received=min(n,excess[m])
            excess[m]-=received
            if n>received:
                o=screen(q[m],n-received)
                excess[m]+=o['buy']-n+received
                items+=o['cash']
        blanks=sum((r['pool'] for r in fab if r['host'] in pools),D(0))
        subtotal=items+allowance+blanks
        total+=subtotal
        yield dict(phase=stage,listed=items,low_allowance=allowance,
                   boards_including_repeats=blanks,materials=subtotal,cumulative=total,
                   permission='No assembly or live tests')
    if any(committed[m]!=o['need'] for m,o in orders.items()):
        raise ValueError('unpriced stage')


def drivers(order):
    """Disjoint subsets for auditing the largest potential design changes."""
    remaining=keylist(order,'mpn')
    for label,prefixes in [
            ('Precision gain and hardware thresholds','INA241 OPA REF TLV32 TLV35 LM290'),
            ('Protection and switch drivers','TPSI LM745 LM749 LM748 LM506 TPS266 TPS259'),
            ('AC','NTS-'),('Power switches and main shunts','CSS4J IPT CRSM BSC0'),
            ('Sheet and copper','19856 7126 mp-'),('Storage','FS32X GYC1 LLS1'),
            ('Converters and coils','LM517 SER29'),('Brick','UWE-'),
            ('MCUs','STM32 ATTINY'),('Other','')]:
        matches=[m for m in remaining if not prefixes or m.startswith(tuple(prefixes.split()))]
        dollars=sum(remaining.pop(m)['cash'] for m in matches)
        yield dict(bucket=label,MPN_prefixes=prefixes,offers=len(matches),listed=dollars)
