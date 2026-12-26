"""Selected pin screens support procurement rejection. They confer no electrical or fit approval."""
from sourcing import PROJECT_LINKS
from inputs import B,I,P,R,ROOT,unique


def prior(t):
    sources={R:unique(t[R],'Reference'),I+'Parts.csv':unique(t[I+'Parts.csv'],'Ref')}
    for x in t[B+'Unresolved.csv']:
        lead=x['research_lead']
        if not lead:continue
        path,ref=x['basis'].split(' ',1)
        if path in sources:
            assert sources[path][ref]['MPN']==lead
        elif path=='l32/thermal/Parts.csv':
            assert ref=='C502 bypass only' and lead=='GRM32ER72A225KA35L'
            assert f'C502 bypass,6 proposed,Murata,{lead},' in (ROOT/path).read_text(encoding='utf-8')
        else:
            assert path=='consolidation/aux/README.md' and ref=='L8200'
            assert lead=='SRN4018-4R7M' and lead in (ROOT/path).read_text(encoding='utf-8')


def pin_checks(t):
    docs=unique(t[P+'Evidence.csv'],'id')
    def log(key,ref,code,pins,evidence,condition,src):
        return dict(board=key,ref=ref,candidate=code,
                    numbered_design=' | '.join(f'{i} {f} [{net}]' for i,(f,net) in sorted(pins.items())),
                    screen=condition,evidence=evidence,url=docs[evidence]['url'] if evidence in docs else PROJECT_LINKS[code],source=src,
                    result='DESIGN MATCH ONLY',release_qty=0,status='HOLD')
    for item in t[B+'Procurement.csv']:
        code=item['candidate']
        key,ref=item['board'],item['reference']
        src=B+'HOLD/'+key+'/Pads.csv'
        def pads():
            pins={}
            for row in t[src]:
                if row['ref']==ref and row['pin']:
                    n=int(row['pin'])
                    pair=row['function'],row['net']
                    assert pins.setdefault(n,pair)==pair
            assert sorted(pins)==list(range(1,len(pins)+1))
            return pins
        if code.startswith('TLV3201'):
            pins=pads()
            doc='TLV'
            functions='OUT GND IN+ IN- VCC'
            note='DBV pin 3 positive, pin 4 negative. Confirm complete ordering suffix.'
        elif code.startswith('INA241'):
            pins=pads()
            doc='INA'
            assert pins[4][1]==pins[2][1] and pins[2][1] in ('/BUS_RET','PGND')
            assert pins[4][0] in ('NC','NC_GND','RSV')
            functions='IN- GND REF2 '+pins[4][0]+' OUT VS REF1 IN+'
            note='Reserved pin 4 tied to local return. Preserve copper even where the symbol labels NC. Check gain and DDF versus DGK.'
        elif code.startswith('SN74LVC1G04'):
            pins=pads()
            doc='SN'
            functions='NC A GND Y VCC'
            assert pins[1][1].startswith('unconnected-')
            note='DBV option leaves pin 1 open.'
        elif code=='SQJQ112E':
            pins=pads()
            doc='SQ'
            functions='G S S S D'
            assert pins[2]==pins[3]==pins[4]
            note='Gate 1, source 2–4 and drain 5. LFPAK88 land remains unqualified.'
        elif code=='STPS30100ST':
            pins=pads()
            doc='ST'
            functions='A K A'
            assert pins[1]==pins[3]
            note='Anodes common. Verify live cathode tab insulation, lead forming and actual order code.'
        elif code in ('BAT54HT1G','DFLS1100Q-7'):
            pins=pads()
            functions='K A'
            pair={'D8200':('V10_AUX','AUX_SW'),'D511':('/HB1','/BOOT_R'),'D512':('/CSA_PROT','/CSB_PROT'),'D513':('/CSB_PROT','/CSA_PROT')}
            assert (pins[1][1],pins[2][1])==pair[ref]
            if code=='DFLS1100Q-7':
                doc='D511'
                note='Banded cathode on pad 1. Confirm PowerDI-123 toe, fillet and tape orientation.'
            else:
                doc='consolidation/boost/BAT54HT1G.csv'
                note='Opposed cathodes at pin 1 of each device. Max 320 mV at 1 mA exceeds 300 mV. No protection credit.'
        elif code=='APL90A821LH080':
            pins=pads()
            doc='Kemet'
            assert pins=={1:('','/CAP_P'),2:('','/PGND')}
            functions=''
            note='Pin 1 positive. Verify underside mirroring, sorted can and formed-lead gauge.'
        else:continue
        if functions:assert [pins[i][0] for i in sorted(pins)]==functions.split(),(ref,pins)
        yield log(key,ref,code,pins,doc,note,src)

    specs=unique(t[I+'Parts.csv'],'Ref')
    for ref in ['U2501','U401','U90074']+['C210'+str(x) for x in range(1,7)]:
        src=I+'Pins.csv'
        rows=unique([r for r in t[src] if r['Ref']==ref],'Pin')
        pins={int(k):(v['Function'],v['Net']) for k,v in rows.items()}
        code=specs[ref]['MPN']
        if ref=='U2501':
            doc='Carrier'
            assert code=='iQE48017A120V-001-R'
            assert [pins[i][1] for i in range(1,9)]==['RUN_IN','EN_Q_N','BUS_RET','AUX_R','AUX_R','-','RUN12','RUN12']
            physical=unique([r for r in t[B+'HOLD/Carrier/Pads.csv'] if r['ref']==ref],'pin')
            assert len(physical)==len(pins)
            for i,(function,net) in pins.items():
                p=physical[str(i)]
                assert function==p['function']
                assert p['net'].startswith('unconnected-') if net=='-' else p['net']=='/'+net
            note='Routed pad and I1 nets agree. Negative enable pin 2, open trim and local senses. Reject positive-enable variant.'
        elif ref=='U401':
            doc='Hot'
            assert code=='LM74930QRGERQ1'
            assert pins[25]==('RTN','-') and pins[13]==('GND','PGND')
            note='Floating exposed pad required. Verify isolated solder land and no thermal ties on future host.'
        elif ref=='U90074':
            doc='UC'
            assert code=='UCC12050DVER'
            assert pins[13]==('SEL','AC_RET') and pins[14]==('VISO','AC3')
            note='SEL strapped to secondary return for 3.3 V. Verify insulation, creepage and load on future host.'
        else:
            doc='Bank'
            assert pins=={1:('POS','BANK'+ref[-1]),2:('NEG','BUS_RET')}
            note='Pin 1 positive. Verify keyed footprint, vent clearance and individual discharge access.'
        yield log('I1',ref,code,pins,doc,note,src)
