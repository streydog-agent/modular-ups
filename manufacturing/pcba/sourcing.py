"""Group unresolved scheduled values without silently approving other assemblies' parts."""
from collections import defaultdict
import re

from boards import HERE, SRC, table, write


def unresolved():
    buckets=defaultdict(list)
    for r in table(HERE/'Procurement.csv'):
        if r['status']=='FIT' and not r['candidate']:
            buckets[r['value'],r['footprint']].append(r)
    i1={r['Ref']:r['MPN'] for r in table(SRC/'interfaces/Parts.csv')}
    supervisor={r['Reference']:r['MPN'] for r in table(SRC/'controller/Parts.csv')}
    rows=[]
    for i,((value,fp),sites) in enumerate(sorted(buckets.items()),1):
        lead=source=''
        part=fp.split(':')[1]
        if part.startswith('R_0603'):
            ref={'0R':'R2215','10k':'R2206','4k7':'R2220','100k':'R2113'}.get(value)
            if ref:
                lead=supervisor[ref]
                source='consolidation/controller/Parts.csv '+ref
            elif value in ('100R','47k','47k fail high','47k fail low'):
                ref='R90016' if value=='100R' else 'R90017'
                lead=i1[ref]
                source='consolidation/interfaces/Parts.csv '+ref
        elif part.startswith('C_0603'):
            if re.fullmatch(r'100n( X7R( 25V)?| 16V X7R| U5\d\d)?',value):
                lead=i1['C90002']
                source='consolidation/interfaces/Parts.csv C90002'
            elif value in ('1n C0G','1n 50V C0G','10n X7R'):
                ref='C2630' if value.startswith('10n') else 'C2150'
                lead=supervisor[ref]
                source='consolidation/controller/Parts.csv '+ref
        elif part.startswith('C_0805') and value in ('1u X7R','1u U532'):
            lead=i1['C90001']
            source='consolidation/interfaces/Parts.csv C90001'
        elif part.startswith('C_1206') and value=='10u X7R':
            lead=i1['C90023']
            source='consolidation/interfaces/Parts.csv C90023'
        elif part.startswith('C_1210') and value=='2u2 100V':
            lead='GRM32ER72A225KA35L'
            source='l32/thermal/Parts.csv C502 bypass only'
        elif value=='SRN4018-4R7M':
            lead=value
            source='consolidation/aux/README.md L8200'
        task={'C':'Check dielectric, tolerance, bias, aging, voltage, leakage and ripple',
              'R':'Check ratio, tolerance, TCR, working voltage, drift, pulse and dissipation',
              'L':'Verify hot DCR, saturation, core loss and footprint',
              'D':'Review clamp or flywheel function, energy, polarity, SOA and package',
              'O':'Verify bypass mode, supply, OE, startup, stability, jitter and 10 MHz frequency'}[part[0]]
        if 'matched' in value or 'ratio' in value or 'eff' in value:
            task='Design owner must define installed target and matching or trim before selection'
        rows.append([f'M{str(i).zfill(3)}',value,fp,len(sites),sum(int(s['compact_review']) for s in sites),
                     ' '.join(s['board']+'.'+s['reference'] for s in sites),lead,source,task,'HOLD'])
    assert len(rows)==132 and sum(r[4] for r in rows)==833
    return rows


def build():
    write(HERE/'Unresolved.csv','group value footprint locations compact_qty sites research_lead basis decision release',unresolved())


if __name__=='__main__':
    build()
