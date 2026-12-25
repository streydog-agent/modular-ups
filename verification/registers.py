"""Rebuild controlled Rev D issue, protection and traceability registers."""
from pathlib import Path
import re
import csv

OUT = Path(__file__).resolve().parent
DOC = (OUT.parent / 'references' / 'Battery_Module_Design_RevD.md').read_text(encoding='utf-8')


def write(name, title, rows):
    fields = title.split('|')
    rows = list(rows)
    assert all(len(r)==len(fields) for r in rows), name
    with (OUT / (name+'.csv')).open('w',encoding='utf-8',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(fields)
        writer.writerows(rows)


# Owner roles denote review responsibility. No individual sign-off assigned.
issues = '''01|Source and installation|System safety|01 02 03 18 31|H01 M03 M04 M08|Admit no battery. Pack identity, limits, grounding and fault current unknown.|Signed standalone profile, attachment and harness, BMS, installation envelope and fault study.
02|Power-path safety|Metrology|04 05 06 07 08 09 22|H01 M02P/N M03|Jaws, protection, leakage, raw thresholds and ADC island timing lack evidence.|Off-post fit, retention and insulation, calibration, powered-off injection, ADC fault bands and drift records.
03|Control|Instrumentation|15 20 28 31 39|M04 M05 M06 fixture|M05 omitted removes Q_ISO_OK. Fixture PATH_OK and K_OUT substitutes alone do not authorize EN_FRONT.|Keep EN_FRONT and PWM low. Resolve the hardware boundary in independent review with energy and isolation limits, key exclusion, aborts and proof of no unintended enable.
04|Power-path safety|Input protection|10 11 21|M03 M04 M06|U401 pad and shunt routing, protection FETs, F_SRC, transient and latch coordination provisional.|Supplier pin review, isolated RTN land and continuity, VS corners, actual DC breaking duty, SOA and signed stress.
05|Power-path safety|Input protection|11 15 21|M04 M06|Bypass closure lacks a signed residual error and leakage budget. Five time constants fail the example threshold.|Validate contact opening, residual monitor uncertainty, timeout, hot pulse energy, parallel drains, welded bypass and inrush at extremes.
06|Power-path safety|Converter|12 13 14 19 20 39 51|M05 M06|Switches, driver, shunts, magnetics, both diodes and clamps remain unqualified. No PWM.|Resolve LM5170 CH2 pin treatment, nonlinear switching study, passive checks, pre-arm injection, independent cutoff, proof of freewheel, signed pin and energy limits, reviewed waveforms.
07|Control|Embedded|08 09 13 14 15 17 22 38 50|M02P/N M03 M06 M07 S02|Pin allocation, default states, ADC slots, comparator timing, watchdog, CAN latency and loop stability open.|Pin-mux audit, hold-up, timing with contamination and clock tolerances, v4 event budget, immunity and loop margins. Test independent shutdown with CPU halted.
08|Source and installation|Mechanical|34 46 47 48 52 54|H02 H03 H04|No verified cavity translation, float, travel, contact crimp limits, sealed stack, mating sequence or service lock.|Controlled supplier drawings and real-pair continuity in both views. Qualify strain relief, assembly tolerances, wear, drop, ingress and trapped lock.
09|Power-path safety|Distribution|16 34 49 51 53|H02 H03 M05 M06 S01|Through wiring, fuse selectivity, isolated-segment energy, joint resistance and thermal limits unmeasured.|Bidirectional fault and interruption study, hot aged four-wire data including head, crest waveform, calibrated seam trips and derating. Resolve 125 A study against 120 A catalog ceiling.
10|Power-path safety|Service safety|35 36 37 45 48 50 54|M08 S05 S06 H02 H03 H04|Field black start and live-port release locked out. No proof of key exclusion, containment or safe current on all branches.|Review independent RUN channels, paired contact challenges, alternate returns, zero-current uncertainty and rebound. Demonstrate no release on loss of evidence.
11|Load|System control|16 17 23 40 41 44 49|M07 S01 S02|No measured dispatch, stored energy, transients, step admission or continuous rating.|Bound startup, worst order, single losses and in-flight commands, brake duty, crest, endurance and reserve using real loads and uncertainties.
12|Load|Output safety|24 25 26 27 42|S01 S03 S04 S06|No appliance authorization. External inverter input compatibility, inrush, voltage class, isolation and restart behavior open.|Separate qualification of both AC variants and accessory branches. Document grounding, shock protection, rated interruption, limiter and feedback, failure response and independent stop.'''
issues = [s.split('|') for s in issues.splitlines()]

protections = '''F1|19 20|M05 M06|Q503 D-S short, D503 A at LEG_H and K at HV_LOCAL, U503 PATH_OK|D503 blocks HV bank discharge. Reject proof failure, latch off, discharge isolated nodes.|V08 V11|06
F1|20 39|M05 M06|Q502 D-S short, R501 S_IN and S_OUT, U502 FAST_TRIP|Drop both drives, Q501 and front path. D501 supports decay. Prove independent isolation and signed pin limits.|V11 V18|06
F2|17 23 40 49|M07 S01 S02|U2101 I_SRC, U2105 I_LOAD, U2203 V_BUS and CAPACITY|Deny or derate for missing bounds, excessive rise or reserve shortfall. Recompute after every loss.|V09 V12 V17 V21 V31|11
F2|16 41 51|H02 M06 S01 S06|U1101 TAP_TRIP, U2104 BUS_TRIP, U2102 BRAKE_TRIP|Local fast inhibit and isolate, trip loads, absorb and bleed energy on each side of a break.|V10 V12 V20 V32|09
F3|06 07 08 22|H01 M02P/N M03 M06 M07|J102 and J103 pins 1–5, ADS1220 pins 11/10, 7 and 14, TEMP_OK|Withhold stale proof on either side. Raw trip bypasses MCU. Drop EN_FRONT and EN_PWM, latch and require inspection.|V01 V02 V03 V04 V13 V22|02
F4|10 21|M03 M04 M06|U401 pins 4 UVLO, 5 OV, 3 SW open and RTN isolated. Independent post, raw and LV windows.|Block unsupported starts. Inhibit violations. Require fresh arm after safe recovery.|V05 V06 V14|04
F5|24 25|S01 S02 S03|ACC_A_TRIP, ACC_B_TRIP and K2101 LOAD_PERMIT|Stop faulty branch and trip common load on stuck switch. Shed AC, then B, then A when reserve falls.|V15 V17 V20|12
F5|26 27 42|S02 S04 S06|J404 1–4 dual permits, 5–8 feedback, 9–12 proof and limit. INV_TRIP|Drop both permits and DC feeds. Verify off. Reject bad variant and prevent automatic restart.|V16 V17 V19|12'''
protections = [s.split('|') for s in protections.splitlines()]

# Cross-reference the complete, unchanged test wording from the design basis.
mapping = '''01|H01 M08|J101 J102 J103|01 02
02|H01 M02P/N M07|AIN0 AIN1 DRDY|02 07
03|H01 M02P/N M03 M06|J102 J103 TEMP_OK|02 03 07
04|H01 M02P/N M06|RT101 RT102 AIN2|02
05|M03 M04 M06 M07 M08|BAT_RAW CMD_A EN_FRONT|01 03 04
06|M03 M04 M06|PROT LV_IN K_MAIN K_PRE|04 05
07|M04 M05 M06|SW1 GL GH|06 07
08|M05 M06 H02|K501 D504 F1101|06 09
09|M07 S01 S02 H02|BUS48 R2101|07 11
10|H02 M06 S01 S06|U2103 BUS_TRIP|09 10 11
11|M05 M06|Q503 D503 LEG_H|06
12|S01 S02|R2101 U2102 BUS48|11
13|H01 M02P/N M06 M07|J102 J103 PROOF_OK|02 03 07
14|M03 M04 M05 M06|U401 RTN UVLO OV|04 06
15|S01 S02 S03|ACC_A_TRIP ACC_B_TRIP K2101|12
16|S04 S06|J402 J404 INV_TRIP|12
17|S01 S03 S04|R2102 INV_I|11 12
18|M05 M06|Q501 Q502 D501 R501|06
19|S02 S04 S06|J404 AC_PROOF|12
20|H02 S01 S04|R2101 R2102 INV_I|09 11 12
21|M04 M07 S01 S02|PROT LV_IN I_SRC|05 11
22|M02P/N M06 M07|DRDY DOUT CS_N|02 07
23|M08 S05|K8104 AUX12 AUX_R|10
24|H02 H03 H04 M06 S06|J105 S3–S10|10
25|M08 S02|I_PORT_P I_PORT_N RELEASE_OK|01 10 11
26|M05 S01 S02 S03 S04|BUS48 INV_I ACC_I|01 09 11 12
27|H02 H03 H04|J105A J105B J106 J107|08
28|H02 H03 H04|S1101 S1102 S1103|08
29|H02 H03 H04 S06|R1302 R1303 DOCK_OK|08 10
30|H02 H03|P1–P4|08 09
31|H02 M07 S01 S02|V_BUS I_SRC TEE_P|09 11
32|H02 M05 M06 S01|P1 P2 U1101 TAP_TRIP|06 09
33|H02 M08 S05|P3 P4 K8104|10
34|H02 H03 H04 M07 S02|S1 S2 R1201 R1301|07 08
35|H02 H03 H04|A and B seals, caps and vents|08
36|H02 H03 H04|Guides, locks and stops|08
37|H02 H03 M06 M05|RT1101–1104 RT1201–1202|06 09
38|H02 M08 S02 S06|K8101 K8104 RELEASE_OK|08 10'''
review = {1:[11,18],2:[15,16,17,19],3:[17,20],4:[9,12,21],5:[6,21],6:[3,13,22]}
tests = []
source = re.findall(r'^\| V\d\d [^\n]*',DOC,re.M)
assert len(source)==38
for index,(line,data) in enumerate(zip(source,mapping.splitlines(),strict=True),1):
    number,sheets,point,ids = data.split('|')
    tag,*detail = [x.strip() for x in line.strip('|').split('|')]
    test = 'V'+number
    assert tag.startswith(test+' ') and int(number)==index
    gate = 29 if index<=10 else 30 if index<=17 else 43 if index<=26 else 55
    fs = ' '.join(sorted({p[0] for p in protections if test in p[-2].split()}))
    track = ' '.join(str(k) for k,affected in review.items() if index in affected)
    tests.append([test,tag[6:],gate,fs,track,sheets,point,ids,
                  detail[0] if len(detail)>1 else '',detail[-1],'OPEN',''])
for i in issues:
    i.extend([' '.join(t[0] for t in tests if i[0] in t[7].split()),'OPEN'])
    assert i[-2]
write('traceability','ID|Topic|Section|Core finding|Section 43 finding|Sheets|Signals or features|Issue IDs|Stimulus if separate|Test and required evidence|Hardware status|Evidence reference',tests)
write('issues','ID|Section 31 category|Review role|Sections|Sheets|Open condition|Evidence to close|Related tests|Status',issues)
write('protections','Finding|Sections|Sheets|Pins or functional points|Required containment|Tests|Issue ID',protections)
print(f'{len(tests)} hardware tests open, {len(issues)} issue groups, {len(protections)} protection paths.')
