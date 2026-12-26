"""Read-only compilation by default. --write replaces P01 generated ledgers after source checks."""
from collections import defaultdict
from decimal import Decimal as D, ROUND_CEILING, ROUND_HALF_UP
import csv
import io
import sys
import re
from inputs import A,B,C,I,M,P,R,W,HERE,ROOT,CARDS,load,unique,validate,hashes
from leads import research
from screens import pin_checks,prior
from sourcing import (AS_OF,APL,BARE,CHECKS,DOCS,FACTORY,LOOM,MAKERS,
                      distributor,estimate,fallback_link,interface_rate,placement_rate,prefix)

SCENARIOS=('instrument','prototype','kit','spares')
DESIGN='Engineering'
DRAFT='OPEN'
TERMS=dict(as_of=AS_OF,currency='USD',approved_substitute='NONE',quote_status='NOT REQUESTED',
           availability='UNKNOWN',lead_days='UNKNOWN',release_qty=0,status='HOLD')


def text_csv(rows):
    out=io.StringIO()
    writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def price(v):
    return D(v).quantize(D('.01'),rounding=ROUND_HALF_UP) or D('0.00')


def pack(q,moq,step):
    assert q>=0 and moq>0 and step>0
    return (max(q,moq)/step).to_integral_value(rounding=ROUND_CEILING)*step if q else D(0)


def show(q):
    return format(q,'f').rstrip('0').rstrip('.') if '.' in str(q) else str(q)


def distinct(a):
    return ' | '.join(dict.fromkeys(str(x) for x in a if x))


def machine_group(material):
    if material.startswith(('VMQ','PET','PC FR','Nomex','GAP PAD','Polyester')):return 'SoftGoods'
    if material.startswith(('PEEK','PC-ABS','PA12','G10','FR4','UV PC')):return 'Insulators'
    return 'Metal'


def inputs_to_sites(t,leads):
    """Each scheduled requirement has a unique primary owner. All other rows are exclusions."""
    allocations=[]; skips=[]; expansion=[]
    groups={site:g for g in leads for site in g['sites'].split()}
    supplier_parts=unique(t[R],'Reference')
    project_rates=defaultdict(list)
    for r in t[R]:
        if r['Compact']=='FIT': project_rates[r['MPN']].append(D(r['USD_each']))
    for r in t[I+'Parts.csv']:
        if int(r['Compact_qty']) and r['Estimate_USD']: project_rates[r['MPN']].append(D(r['Estimate_USD']))
    existing={k:max(v) for k,v in project_rates.items()}
    docs=unique(t[P+'Evidence.csv'],'id')
    def skip(owner,key,ref,reason):
        skips.append(dict(owner=owner,assembly=key,ref=ref,disposition=reason,kit_qty=0,release_qty=0,status='HOLD'))

    def add(uid,owner,assembly,ref,rev,source,description,proto,kit,kind,packet,
            code='',drawing='',unit='ea',raw='',basis='',alt=None,inst=0,spares=0,info='',
            g=None,url='',problem='',scope='Product'):
        qty=[D(x) for x in (inst,proto,kit,spares)]
        assert qty[2]>0 and qty[2]>=3*qty[1] and min(qty)>=0
        assert unit=='mm' or all(q==int(q) for q in qty)
        usd,method=estimate(raw,basis,code,existing,alt)
        assert usd>0
        manufacturer=doc=link=study=orig=''
        line=uid
        state='SPEC'
        if g:
            line='Study.'+g['group']
            study,manufacturer,doc=g['study_code'],g['manufacturer'],g['evidence']
            if study:link=distributor(study)[1]
            problem=distinct([g['review_note'],g['decision']])
            state='NO MPN'
        elif code:
            orig=code
            manufacturer=prefix(code,MAKERS)
            assert manufacturer,(uid,code)
            if kind=='BUY':
                packet,link=distributor(code)
                line='Cat.'+re.sub('[^A-Za-z0-9.-]','_',code)
                state='CANDIDATE'
            else:
                line='Set.'+code
                link=distributor(code)[1]
            doc=prefix(code,DOCS)
            if code in CHECKS:
                study,warning=CHECKS[code]
                problem=distinct([warning,problem])
                state='REVIEW'
            if code==APL:state='REVIEW'
        elif kind=='MAKE': state='DRAWING'
        elif kind=='CONSUMABLE':state='YIELD'
        elif kind=='GAP': state='MISSING'
        if doc:url=docs[doc]['url']
        if not url:url=fallback_link(code or study)
        assert not url or url.startswith('https://'),(uid,url)
        assert (ROOT/source).is_file() and (not drawing or (ROOT/drawing).is_file()),(uid,drawing)
        allocations.append(dict(id=uid,line=line,scope=scope,owner=owner,assembly=assembly,ref=ref,revision=rev,
            kind=kind,unit=unit,instrument=qty[0],prototype=qty[1],common=qty[2]-qty[1]*3,kit=qty[2],
            spares=qty[3],expansion_active=0,description=description,spec=info,
            candidate=orig,study_code=study,manufacturer=manufacturer,review=state,
            packet=packet,design_USD=raw,plan_USD=usd,basis=method,source=source,drawing=drawing,doc=doc,
            reference_url=url,supplier_search=link,follow_up=problem,release_qty=0,status='HOLD'))

    packages=unique(t[B+'Packages.csv'],'board','ref')
    for board,(revision,inst,proto,kit) in CARDS.items():
        data=B+'HOLD/'+board+'/'
        if board!='Carrier':
            entry=unique(t[B+'Inventory.csv'],'board')[board]
            desc=f"{board} {entry['width_mm']} × {entry['height_mm']} mm, {entry['layers']} layers"
            add('Fab.'+board,'PCB',board,'Bare-'+board,revision,B+'Inventory.csv',desc,proto,kit,
                'MAKE','Bare',drawing=data+'Drawing.pdf',alt=(BARE[board],'prototype board allowance'),
                inst=inst,info='PCBA-01 stack + drill and X2 indexed by Plots.csv',problem='Quote stack, coupons, drill fill, net test, finish and panel yield.')
        for item in t[data+'Assembly.csv']:
            ref=item['reference']
            if item['status']!='FIT' or board=='Carrier':
                skip('PCBA',board,ref,'Already allocated in I1' if ref=='U2501' else item['status'])
                continue
            part=packages[board,ref]
            g=groups.get(board+'.'+ref)
            assert bool(g)!=bool(item['candidate'])
            r0=supplier_parts[ref] if board=='Supervisor' else {}
            site=board+'.'+ref
            add('P.'+site,'PCBA',board,ref,revision,data+'Assembly.csv',
                item['value']+' / '+item['role'],proto,kit,'RESEARCH' if g else 'BUY','Studies',
                item['candidate'],data+'Drawing.pdf',raw=r0.get('USD_each',''),basis='R0 · '+R,
                alt=placement_rate(g) if g else None,inst=inst,info=item['footprint'],g=g,
                url=r0.get('Datasheet',''),problem=part['task'])

    for filename,owner in [(I+'Parts.csv','I1'),(W+'Parts.csv','Harness')]:
        for r in t[filename]:
            kind,ref,assembly=r['Kind'],r['Ref'],r['Assembly']
            proto,kit,exp=[D(r[k+'_qty']) for k in ('Single','Compact','Expansion')]
            code=r['MPN']
            unit=r.get('Unit','ea')
            if exp:
                expansion.append(dict(owner=owner,ref=ref,assembly=assembly,code=code,
                    description=r['Description'],unit=unit,study_qty=exp,source=filename,
                    active_qty=0,release_qty=0,status='HOLD'))
            if not kit:
                skip(owner,assembly,ref,'Expansion only' if exp else kind)
                continue
            if owner=='I1':
                packet='ControlRFQ' if ref.startswith(('U','INT','S','DS','RT')) else 'PowerRFQ'
                if ref=='PCB2501':packet='Bare'
                elif ref.startswith('M250'):packet='Insulators'
                drawing=(I+r['URL']) if r['URL'].startswith('Carrier/') else I+'Schematics.pdf'
                info='' if kind=='BUY' else ('I1 '+ref if kind=='RFQ' else code)
                warning='Unrouted partition. Resolve host, installation, pin proof, insulation and duty.'
                if assembly=='Carrier':warning='Verify S05 installed clearances, enable isolation and restraints.'
                if ref.startswith('INT'):warning='Integration only. Exclude listed components, stock, wiring and K01. No additional source PCB authorized.'
                if ref=='PCB2501':drawing=B+'HOLD/Carrier/Drawing.pdf'
                add('I.'+ref,'I1',assembly,ref,'I1',filename,r['Description'],proto,kit,kind,packet,
                    code if kind=='BUY' else '',drawing,raw=r['Estimate_USD'],basis='I1 · '+filename,
                    alt=interface_rate(r) if kind=='RFQ' else None,info=info,
                    url=r['URL'] if r['URL'].startswith('https://') else '',problem=warning)
            else:
                assert r['Owner']=='Harness'
                packet='FormedCopper' if kind=='MAKE' else 'Loom'
                price_input=(19,'formed strap') if kind=='MAKE' else (LOOM[ref],'wire per mm' if unit=='mm' else 'harness item')
                add('W.'+ref,owner,assembly,ref,'H01–H08 / W01',filename,r['Description'],proto,kit,kind,
                    packet,code if kind!='MAKE' and code!='OPEN' else '',W+'Harness.pdf',unit,
                    alt=price_input,info=distinct([code if kind=='MAKE' else '',r['Material'],r['Source']]),
                    url=r['URL'],problem='Confirm drawings, contacts, strain relief, terminations and qualification per Tooling.csv.')
    for r in t[M+'Order.csv']:
        key,kind,material=r['id'],r['type'],r['material_or_candidate']
        packet=machine_group(material) if kind=='MAKE' else 'Hardware'
        if kind=='CONSUMABLE': packet='SoftGoods'
        code=material if key=='B1401' else ''
        add('M.'+key,'K01','Mechanical',key,r['rev'],M+'Order.csv',r['description'],r['per_source'],
            r['compact_qty'],kind,packet,code,r['drawing'],raw=r['unit_USD'] if key!='H23' else '',
            basis=r['estimate_basis'],alt=(55,'unrouted blank'),spares=r['spares'],info=material,
            problem='Apply K01 ECNs. Resolve grade, finish, tolerance, fixture, first article and installed proof.')
    for r in t[C+'Order.csv']:
        add(r['id'],'C01','Reactor',r['ref'],r['rev'],C+'Order.csv',r['description'],r['per_source'],
            r['compact_qty'],'RFQ','Magnetics',drawing=r['drawing'],info=r['material_or_candidate'],
            alt=(240,'finished reactor'),problem='Includes A5 bond kit. Exclude S27, W01 M05/M08, test tooling and I1 sensors.')
    # Deliberately outside the active kit roll-up, pending owner dispositions.
    for key,topic,description,source,qty,rate in [
        ('C501','Front','External 470 µF input reservoir study across BOOST_IN and PGND',
         'consolidation/limits/input/README.md',1,8),
        ('M3501','Panel','Compact pod-key insulating cover with two proof targets',I+'Parts.csv',0,45)]:
        add('Gap.'+key,'Gap',topic,key,'OPEN',source,description,qty,3 if qty else 1,
            'GAP','Gaps',alt=(rate,'gap reserve only'),scope='Gap',
            problem='Absent in primary ownership schedules. Resolve mapping, placement and integration before allocation.')
    unique(allocations,'id')
    unique(skips,'owner','assembly','ref')
    return allocations,skips,expansion


def rollup(sites):
    grouped=defaultdict(list)
    for s in sites: grouped[s['line']].append(s)
    result=[]
    for key,items in grouped.items():
        a=items[0]
        invariant='scope packet kind manufacturer candidate study_code unit review supplier_search doc'.split()
        for k in invariant:
            assert len({x[k] for x in items})==1,(key,k)
        if len(items)>1:assert key.startswith(('Cat.','Set.','Study.')),key
        if key.startswith('Cat.'):
            footprints={x['spec'] for x in items if x['owner']=='PCBA'}
            if len(footprints)>1:
                assert a['candidate'] in ('STM32G474RET6','SN74LVC1G123DCUR') and a['review']=='REVIEW'
        if key.startswith('Study.'):assert len({x['spec'] for x in items})==1
        # Shared MPNs get one rate and one rounding operation, including mixed R0/I1 inputs.
        rates={x['plan_USD'] for x in items}
        rate=max(rates)
        multiple=D(1000 if a['unit']=='mm' else 1)
        mode='metre' if a['unit']=='mm' else 'unit'
        if a['kind']=='CONSUMABLE':mode='dose only'
        if key=='Set.C10-781688-000':mode='set only'
        measures={}
        for variant in SCENARIOS:
            need=sum(x[variant] for x in items)
            gross=pack(need,multiple,multiple)
            measures[variant+'_required']=need
            measures[variant+'_plan']=gross
            active_rate=max((x['plan_USD'] for x in items if x[variant]),default=rate)
            measures[variant+'_unit_USD']=active_rate
            measures[variant+'_USD']=price(gross*active_rate)
        code=a['candidate']
        rec=dict(line=key,packet=a['packet'],scope=a['scope'],kind=a['kind'],review=a['review'],
            manufacturer=a['manufacturer'] or DRAFT,candidate=code,study_only=a['study_code'],
            description=a['description'] if len(items)==1 else (
                a['description'].split(' / ')[0]+' / '+a['spec'] if key.startswith('Study.') else
                code+' / '+str(len(items))+' sites in Allocation.csv'),
            spec=distinct(x['spec'] for x in items),unit=a['unit'],**measures,expansion_active=0,
            plan_MOQ=multiple,plan_multiple=multiple,rounding=mode,factory_pack=FACTORY.get(code,'UNKNOWN'),
            supplier_MOQ='UNKNOWN',supplier_multiple='UNKNOWN',basis=('MAX of '+' / '.join(map(str,sorted(rates)))+' · ' if len(rates)>1 else '')+distinct(x['basis'] for x in items),
            revisions=distinct(x['revision'] for x in items),sites=' '.join(x['id'] for x in items),
            drawing=a['drawing'] if a['drawing'] and len({x['drawing'] for x in items})==1 else P+'Allocation.csv',
            data_id=a['doc'],data_link=next((x['reference_url'] for x in items if x['reference_url']),''),
            supplier_search=a['supplier_search'],follow_up=distinct(x['follow_up'] for x in items),**TERMS)
        result.append(rec)
    return sorted(result,key=lambda x:(x['packet'],x['line']))


def summarize(order):
    rows=[]
    for scenario in SCENARIOS:
        for group in ['PRODUCT','GAP']+sorted({r['packet'] for r in order if r['scope']=='Product'}):
            items=[r for r in order if r[scenario+'_required'] and (group==r['scope'].upper() or group==r['packet'])]
            if not items: continue
            row=dict(variant=scenario,group=group,lines=len(items))
            for unit in ('ea','mm'):
                for metric in ('required','plan'):
                    row[unit+'_'+metric]=sum(x[scenario+'_'+metric] for x in items if x['unit']==unit)
            total=sum(x[scenario+'_USD'] for x in items)
            row.update(plan_USD=price(total),unquoted_USD=price(total),quoted_lines=0,
                       release_qty=0,status='HOLD')
            rows.append(row)
    return rows


def supplier_rows(items):
    for row in items:
        keys='line packet kind manufacturer candidate study_only description spec unit kit_required kit_plan prototype_required prototype_plan instrument_required instrument_plan spares_required spares_plan revisions sites drawing follow_up'
        yield dict(**{k:row[k] for k in keys.split()},as_of=AS_OF,requested_currency='USD',
            supplier='',offered_code='',quote_id='',quote_date='',valid_until='',MOQ='',multiple='',unit_price='',
            availability='',lead_days='',deviation='',evidence='',release_qty=0,status='HOLD')


def allocation_bands(sites,order):
    """Assign every unit a single cost owner, retaining the gap between project rates and the plan."""
    groups=defaultdict(list)
    priced=unique(order,'line')
    for a in sites:
        owner=a['owner']
        if owner=='Gap':continue
        band={'PCB':'Board fabrication','C01':'Finished reactor','K01':'Housing and transport',
              'Harness':'Harness and clamps','PCBA':'Routed placements','I1':'I1 specified parts'}.get(owner)
        if owner=='I1':
            if a['ref']=='PCB2501':band='Board fabrication'
            if a['kind']=='RFQ':
                band='I1 other RFQs'
                if a['ref'].startswith('INT'):band='I1 host conversion'
                if a['ref'].startswith('K'):band='I1 contact devices'
                if a['ref'].startswith('U'):band='I1 function internals'
        assert band
        groups[band].append(a)
    rows=[]
    for band,items in groups.items():
        rate=lambda a:priced[a['line']]['kit_unit_USD']
        values={}
        for v in ('prototype','common','kit'):
            values[v+'_ea']=sum(a[v] for a in items if a['unit']=='ea')
            values[v+'_mm']=sum(a[v] for a in items if a['unit']=='mm')
            values[v+'_net_USD']=price(sum(a[v]*rate(a) for a in items))
        project=sum(a['kit']*D(a['design_USD'] or '0') for a in items)
        plan=sum(a['kit']*a['plan_USD'] for a in items)
        pack_delta=sum(priced[a['line']]['kit_USD']-a['kit']*rate(a) for a in items if a['unit']=='mm')
        rows.append(dict(band=band,site_rows=len(items),**values,upstream_USD=price(project),
            new_allowance_USD=price(plan-project),shared_rate_delta_USD=price(values['kit_net_USD']-plan),
            pack_delta_USD=price(pack_delta),kit_plan_USD=values['kit_net_USD']+price(pack_delta),
            release_qty=0,status='HOLD'))
    return sorted(rows,key=lambda x:-x['kit_plan_USD'])



def partitions(t,sites,order):
    """A package quote replaces just the scheduled sites it explicitly covers."""
    rows=unique(order,'line')
    for part in t[I+'Assemblies.csv']:
        key=part['ID']
        items=[a for a in sites if a['owner']=='I1' and a['assembly']==key]
        if not items:continue
        hosts=[a for a in items if a['ref'].startswith('INT')]
        listed=[a for a in items if a not in hosts]
        qty=lambda xs:sum(x['kit'] for x in xs)
        budget=lambda xs:price(sum(x['kit']*rows[x['line']]['kit_unit_USD'] for x in xs))
        assert len(hosts)==int(key!='Carrier')
        assert qty(items)==int(part['Compact_units'])
        assert qty([a for a in items if a['kind']=='RFQ'])==int(part['Compact_RFQ_units'])
        yield dict(partition=key,scope=part['Description'],per_source_ea=sum(x['prototype'] for x in items),
                   kit_ea=qty(items),kit_RFQ_ea=part['Compact_RFQ_units'],
                   host_id=distinct(a['id'] for a in hosts),host_ea=qty(hosts),
                   host_only_USD=budget(hosts),other_listed_USD=budget(listed),
                   full_coverage_credit_USD=budget(items),other_site_ids=' '.join(x['id'] for x in listed),
                   source=I+'Assemblies.csv',release_qty=0,status='HOLD')


def support(t):
    services=[]
    for row in t[P+'Support.csv']:
        costs={}
        assert (ROOT/row['source']).is_file()
        for v in SCENARIOS[:3]:
            costs[v+'_USD']=price(D(row['model_USD'])*D(row[v])) if row['model_USD'] else ''
        services.append(dict(**row,**costs,**TERMS))
    for r in t[M+'Ownership.csv']:
        if r['order_treatment']!='unpriced': continue
        services.append(dict(id=r['id'],category='Open scope',description=r['scope'],scope=r['verification'],
            unit='TBD',instrument='0',prototype='',kit='',model_USD='',source=r['location'],
            price_return='Identify net extra quantity and pack yield before pricing',instrument_USD='',prototype_USD='',kit_USD='',**TERMS))
    unique(services,'id')
    return services


def service_summary(services):
    for variant in SCENARIOS[:3]:
        for key in sorted({s['category'] for s in services}):
            batch=[r for r in services if r['category']==key and r[variant]!='0']
            if batch:
                yield dict(variant=variant,category=key,rows=len(batch),
                    missing_qty=sum(r[variant]=='' for r in batch),missing_cost=sum(r['model_USD']=='' for r in batch),
                    estimated_portion_USD=sum((D(r[variant+'_USD']) for r in batch if r['model_USD']),D('0.00')) if any(r['model_USD'] for r in batch) else '',
                    status='HOLD',release_qty=0)


def gaps(t):
    for x in t[C+'Exceptions.csv']:
        yield dict(id=x['id'],affected=x['feature'],issue=x['gap'],existing=x['coverage_in_current_drawings'],
                   action=x['proposed_followup'],source=C+'Exceptions.csv',release_qty=0,status='HOLD')
    for x in t[M+'Ownership.csv']:
        if x['order_treatment']=='unpriced':
            yield dict(id=x['id'],affected=x['scope'],issue='No confirmed net usage',existing='No separate release',
                       action='Mechanical #68. '+x['verification'],source=M+'Ownership.csv',release_qty=0,status='HOLD')
    for uid,label,issue,existing,action,path in [
        ('C501','External input reservoir','No active site or host','C551 alone is local bypass','Power #21 and #23 to review mapping, retention, precharge and C551 interaction.','consolidation/limits/input/README.md'),
        ('M3501','Pod-key cover','No positive K01 ownership','I1 boundary with S90011 and S90012','Mechanical #68 to identify captive insulating blank and qualify both proof channels. No automatic G07 credit.',I+'Parts.csv'),
        ('W2401','Inverter return','No detailed bar stock','H03-X allowance only','Wiring #70. Reconcile HC24 and HC25 with two lug ends. Keep separate from J401 set.',W+'Connections.csv'),
        ('A08','Cold dock','Electrical mates unfinished','H06-401/404/405 and A08','Wiring #70 with #75 to reconcile both halves with shutters and targets. No contacts in A08.',W+'Parts.csv'),
        ('H11-H12','Head dry blanks','Terminated variant unresolved','K01 dry blanks only','Head #67 must replace or formally adapt the blank design before approving through connections.',M+'Ownership.csv'),
        ('H02-BF','M4 float screws','No per-set count','H02-BF and H03-BF are four mount sets','Wiring #70 must verify screws per support, panel side, keeper, torque and clearances.',W+'Tooling.csv'),
        ('SCHED','I1 hosts','Unrouted integration','37 host allowances in compact','Systems #23. Identify each remaining host, all constituent parts, installed interfaces and independent tests. Preserve two PCBs per source.',I+'Assemblies.csv'),
        ('WIRE','Unallocated buses','No released length or termination','Remainders H03-X H05-X H06-X','Wiring #70 to reconcile every guarded access port and unsized run. Name all additional hardware before conversion.',W+'README.md')]:
        yield dict(id=uid,affected=label,issue=issue,existing=existing,action=action,source=path,release_qty=0,status='HOLD')


def quote_catalog(rows):
    for r in rows:
        if r['candidate']:
            keys='line candidate manufacturer packet review sites kit_required factory_pack supplier_search data_id data_link study_only follow_up'
            yield dict(**{k:r[k] for k in keys.split()},approved_suppliers='NONE',**TERMS)


def generate(t):
    validate(t)
    prior(t)
    leads=list(research(t[B+'Unresolved.csv'],unique(t[P+'Evidence.csv'],'id')))
    sites,skips,expansion=inputs_to_sites(t,leads)
    all_rows=rollup(sites)
    order=[r for r in all_rows if r['scope']=='Product']
    separate=[r for r in all_rows if r['scope']=='Gap']
    services=support(t)
    outputs={'Order.csv':order,'Allocation.csv':sites,'Totals.csv':summarize(all_rows),
             'Leads.csv':leads,'AVL.csv':list(quote_catalog(order)),'Bridge.csv':allocation_bands(sites,order),
             'Partitions.csv':list(partitions(t,sites,order)),
             'Gaps.csv':separate,'Actions.csv':list(gaps(t)),'PinChecks.csv':list(pin_checks(t)),'Bench.csv':services,
             'SupportTotals.csv':list(service_summary(services)),
             'Exclusions.csv':skips,'ExpansionStudy.csv':expansion}
    for k in sorted({r['packet'] for r in order}):
        outputs['Packets/'+k+'.csv']=list(supplier_rows(r for r in order if r['packet']==k))
    files=list(t)
    for table in (sites,services,outputs['Actions.csv']):
        files.extend(s[k] for s in table for k in ('source','drawing') if s.get(k) and s[k]!='BUILD_PACKAGE.md' and not s[k].startswith(P))
    # Pin the technical sources referenced by supplier packet instructions.
    files.extend([B+'Process.md',B+'Payload.csv',W+'Connections.csv',W+'Ends.csv',W+'FixtureMatrix.csv',
        'consolidation/boost/BAT54HT1G.csv','consolidation/boost/README.md','boards/clock/README.md',
        'studies/clock-validation/README.md','studies/thermal-design/README.md',
        W+'PortMap.csv',I+'README.md',I+'Handoff.csv',I+'Breakout.csv',I+'Carrier/Bridge.step',I+'Carrier/Installed.step',
        'studies/apl90-mount/AP90.step','studies/source-wiring/Vertices.csv','studies/source-wiring/README.md',
        'manufacturing/kit-hardware/Operations.csv','manufacturing/kit-hardware/DrawingIndex.csv',
        'manufacturing/kit-hardware/RFQ.csv','manufacturing/kit-hardware/Parts.csv',
        'studies/housing-process/README.md','consolidation/System.md','consolidation/aux/README.md',
        'l32/thermal/Parts.csv','compact-kit/Packed.csv',C+'L501.step',C+'FormTools.step',C+'ProbeTips.step'])
    outputs['Inputs.csv']=list(hashes(files))
    return outputs


def render(outputs):
    from report import report
    files={path:text_csv(data) for path,data in outputs.items()}
    files['index.html']=report(outputs)
    return files


def main():
    assert __debug__
    if sys.argv[1:]!=['--write']:
        raise SystemExit('Run verify.py for a read-only audit. Use build.py --write only in a scratch checkout.')
    files=render(generate(load()))
    for name,data in files.items():
        path=HERE/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(data,encoding='utf-8')
    print(len(files),'local planning files. All purchasing, fabrication and powered activity on HOLD.')


if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    main()
