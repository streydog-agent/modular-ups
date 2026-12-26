"""P01 research only. Never backfill the original AVL or silently combine unlike footprints."""
from decimal import Decimal
import re
from sourcing import fallback_link

# Explicit code, page. Verified occurrence, not suitability for a circuit.
MLCC = {
 9:("C1005X7R1H104K050BB",34), 22:("C1005X7R1H104K050BB",34),
 24:("C2012X7R2A104K125AA",21), 25:("C1005X7R1H104K050BB",34),
 29:("C1608C0G2A101J080AA",12), 30:("C1608C0G2A101J080AA",12),
 41:("C1608X7R2A103K080AA",20), 42:("C2012X5R1E106K125AB",24),
 60:("C1608C0G2A102J080AA",13), 62:("C1005C0G1H102J050BA",18),
 64:("C1005C0G1H102J050BA",18), 65:("C1005X5R1E105K050BC",22),
 66:("C1608X7R1E105K080AB",35), 67:("C1608X7R1E105K080AB",35),
 73:("C1608X7R1E224K080AC",34), 74:("C1608C0G1H221J080AA",17),
 76:("C1608X7R1H223K080AA",34), 77:("C1608C0G1H220J080AA",16),
 78:("C2012X5R1A226K125AB",27), 88:("C1608X5R1E225K080AB",22),
 89:("C2012X7R1E225K125AB",35), 99:("C1608C0G1H332J080AA",18),
 103:("C1608X7R1E474K080AB",34), 104:("C2012X7R1E474K125AA",34),
 113:("C1608X5R1C475K080AC",26), 114:("C2012X7R1C475K125AB",38),
 115:("C3216X7R1E475K160AC",35), 117:("C3216X7R1E475K160AC",35),
 118:("C3216X7R1E475K160AC",35)
}
# Vishay pp 1–3 D/CRCW e3 and pp 2–4 TNPW e3. Only ranges and grammar.
STANDARD = {7:'100K',31:'10K0',33:'10K0',36:'10K0',47:'120R',52:'18K2',55:'1R10',
 56:'1K00',57:'1K00',72:'20K0',81:'24R9',83:'2R20',84:'2R20',85:'2K20',86:'2K20',
 92:'33R0',94:'39K2',96:'3R30',97:'3K32',105:'47K0',111:'4K70',121:'536R',127:'95K3'}
PRECISION = {6:'100R',34:'10K0',35:'10K0',37:'10K0',38:'10K0',46:'11K0',49:'12K0',
 51:'18K2',59:'1K80',75:'22K0',80:'249K',90:'30K1',93:'34K8',98:'3K92',101:'40K2',
 102:'442R',120:'52K3',122:'68K1',123:'69K8',125:'76K8',126:'90K9',129:'9K09',130:'9K53'}
REOPEN = {
 2:'0.50 Ω matched pair requires joint tolerance, parasitic inductance and fault energy.',
 3:'D501 flywheel. Define repetitive and failed-on decay stress. STPS30100ST study requires a new land and insulation.',
 4:'D502. Establish stand-off and worst-case clamp at measured peak and loop inductance before TVS selection.',
 27:'Define allowed time-constant error across bias, aging and temperature. No quantified meaning of stable.',
 28:'Define installed tolerance, dielectric absorption and RMS-path timing. Stable is not an acceptance limit.',
 45:'110 kΩ exceeds TNPW0402 range. Seek a different qualified family or review footprint.',
 48:'120 kΩ exceeds TNPW0402 range. Seek a different qualified family or review footprint.',
 53:'1907 pF installed. Establish parasitic allowance, lot selection and trim. A nominal 1.9 nF is insufficient.',
 54:'1 Ω is below TNPW0603 B/E minimum. Need low-ohmic precision family, pulse and hot limits.',
 70:'C530 must follow actual L/R tracking over temperature. Await coil and current-chain data.',
 71:'1 µF is an effective target. Obtain bias curve and installed capacitance limits first.',
 79:'No C3216 X7R 22 µF 25 V match in reviewed TDK general table. Review footprint or other family.',
 91:'31.2 kΩ off E192 grid. Require special value confirmation or ratio redesign.',
 95:'3.548 MΩ requires HV divider, matching, drift and voltage-coefficient proof.',
 100:'400 kΩ exceeds TNPW0402. Require tracking and working-voltage review.',
 109:'4.080 MΩ requires HV divider, matching, drift and voltage-coefficient proof.',
 116:'No C1608 X7R 4.7 µF 10 V match in reviewed TDK general table. X5R cannot replace X7R by assumption.',
 119:'4.7 µF is an effective target. Require bias, ESR and settling evidence.'
}
for n in (39,50,58,82,110,128):
    REOPEN[n]='Ratio group. Specify tracking, paired limits and selection process before requesting discrete values.'


def resistance(text):
    text = text.split()[0]
    for ch,mult in [('R',1),('k',1000),('K',1000)]:
        if ch in text:
            return Decimal(text.replace(ch,'.')) * mult
    raise ValueError(text)


def suggest(r):
    n = int(r['group'][1:])
    value = r['value']
    fp = r['footprint'].split(':')[-1].split('_')[1]
    if n in REOPEN:
        ev = 'TNPW4' if n in (45,48,54,91,100) else 'TDK' if n in (79,116) else ''
        return '', 'DESIGN', ev, REOPEN[n]
    if n in MLCC:
        code, page = MLCC[n]
        assert {'1005':'0402','1608':'0603','2012':'0805','3216':'1206'}[code[1:5]] == fp
        m = re.match(r'(\d+)([pnu])(\d*)',value)
        nominal = Decimal(m[1]+'.'+m[3])*{'p':1,'n':1000,'u':1000000}[m[2]]
        assert int(code[10:12])*10**int(code[12]) == nominal
        assert all(d not in value or d in code for d in ['C0G','X7R'])
        rated = {'1H':50,'1E':25,'1C':16,'1A':10,'2A':100}[code[8:10]]
        assert all(int(v)<=rated for v in re.findall(r'(\d+)V',value))
        return code,'TABLE','TDKV' if rated==100 else 'TDK',f'Page {page}, {rated} V nominal, {code[5:8]}. Verify bias, tolerance and height at each site.'
    if n in STANDARD or n in PRECISION:
        precise = n in PRECISION
        stem = (PRECISION if precise else STANDARD)[n]
        assert resistance(stem)==resistance(value) and ('0.1%' in value)==precise
        pk = {'0402':'ED','0603':'EA','0805':'EA','2010':'EF'}[fp]
        code = ('TNPW' if precise else 'CRCW')+fp+stem+('BE' if precise else 'FK')+pk
        return code,'GRAMMAR','TNPW4' if precise else 'CRCW','Family range and code grammar only. Confirm order string and grade with Vishay.'
    if n in (43,124,132):
        return {43:'SRN4018-100M',124:'SRN4018-6R8M',132:'SRN4018-4R7M'}[n], 'TABLE','SRN','Inductance in µH. Verify DCR, peak switching current and temperature.'
    if n == 131:
        return 'ASE-10.000MHZ-LC-T','GRAMMAR','ASE','Check option syntax, oscillator enable and clock error at startup.'
    if n == 87:
        return 'C3225X7R2A225K230AB','TABLE','TDKV','Page 23. Research alternative only. Check 2.30 mm thickness against modeled 2 mm body and verify bias.'
    if r['research_lead']:
        return r['research_lead'],'PRIOR','','Prior project proposal only. Verify against current manufacturer data.'
    raise ValueError(r['group'])


def research(unresolved,evidence):
    for r in unresolved:
        code,status,doc,note = suggest(r)
        row=dict(r)
        row.update(review=status,study_code=code,
                   manufacturer=evidence[doc]['manufacturer'] if doc else 'Yageo' if code.startswith('RC') else 'Murata' if code else '',
                   evidence=doc,url=evidence[doc]['url'] if doc else fallback_link(code),review_note=note,
                   approved_substitute='NONE',release_qty=0)
        yield row
