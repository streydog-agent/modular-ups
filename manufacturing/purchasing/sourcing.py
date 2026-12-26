"""Commercial assumptions. All rates are USD planning inputs, not current distributor prices."""
from decimal import Decimal as D
from urllib.parse import quote
import re

AS_OF = '2026-12-26'
APL = 'APL90A821LH080'
APL_LINK = 'https://www.mouser.com/en/ProductDetail/KEMET/APL90A821LH080?qs=bDnubaabCY8jnjsp51zCOw%3D%3D'
# Candidate prefixes. Unbranded or multi-source entries remain unidentified.
MAKERS = {
 'Yageo':'RT0603 RC0603 RC1206', 'Murata':'GRM BLM UWS-', 'Texas Instruments':'SN74 TPS ISO ISOW ADS REF INA UCC LM CSD OPA TLV',
 'Vishay':'TNPW WSK SQJ NTCLE', 'Bourns':'SRN PWR263', 'Diodes Incorporated':'AP63 BSS138W-7-F DFLS',
 'STMicroelectronics':'STM32 STPS', 'Infineon':'BSC0 IPP0', 'Lattice Semiconductor':'LCMXO', 'Microchip':'MCP',
 'Analog Devices':'LTC LT3', 'Panasonic':'ECA1', 'Nexperia (confirm)':'74HC390', 'onsemi':'BAT54HT',
 'Abracon':'ASE-', 'Omron':'B3F- G7SA-', 'MEAN WELL':'NTS- SCW03', 'Nichicon':'LLS', 'Lite-On':'LTV',
 'TDK-Lambda':'iQE', 'IDEC':'XA1E', 'Sanyo Denki':'9GA', 'KEMET':'APL90', 'Mueller Electric':'BU-',
 'Amphenol Industrial':'C10- ZH-', 'JST':'XHP- SXH-', 'OPEN multi-source':'SS34',
}
DOCS = {
 'Kemet':'APL90', 'INA':'INA241', 'TLV':'TLV3201', 'SN':'SN74LVC1G04', 'TV':'TLV9032', 'TV9':'TLV809E',
 'VCC':'ISO1450', 'Ref':'REF35', 'LT':'LTC1968','Hot':'LM74930','Motor':'LM5170','CSD':'CSD19536',
 'D511':'DFLS1100','Carrier':'iQE','ST':'STPS30100','SQ':'SQJQ112','PWR':'PWR263','Pan':'ECA1',
 'ISO':'ISO1042','SCW':'SCW03','AI':'ISO7710','SD':'UCC5350','HS':'LTC7001','UC':'UCC12050',
 'EF':'TPS25947','TGH':'UCC27511A','TNPW4':'TNPW','ASE':'ASE-', 'MeanWell':'NTS-450','Bank':'LLS',
 'WSK':'WSK','Mueller':'BU-', 'NTC':'NTCLE413','Amp':'C10- ZH-'
}
# Only if a document identifies the OEM package. Do not infer distributor MOQ.
FACTORY = {'ISO1450DW':'tube 40','CSD19536KCS':'tube 50','ISO1042DWR':'reel 2000','ISO1042DWVR':'reel 1000',
 'NTS-450-148US':'carton 8','LM5170QPHPRQ1':'reel 1000','UCC12050DVER':'reel 2000'}
for val,parts in {
 2500:'ISO7710DR ISO7710FDR UCC5350SBDR TLV9032DGKR',
 3000:'INA241A4IDDFR INA241A3IDDFR INA241A2IDDFR TLV3201AIDBVR UCC27511ADBVR LM74930QRGERQ1 TPS259470LRPWR DFLS1100Q-7 SN74LVC1G04DBVR REF35250QDBVR TLV809EA29DCKR'
}.items():
    FACTORY.update({part:'reel '+str(val) for part in parts.split()})
CHECKS = {
 'INA241A4DDFR':('INA241A4IDDFR','Unlisted spelling. Check DDF-8 gain 100 and grounded pin 4.'),
 'INA241A3DGKR':('INA241A3IDGKR','Unlisted spelling. DGK-8 gain 50. Check reserved pin 4.'),
 'TLV3201DBVR':('TLV3201AIDBVR','Unlisted spelling. Validate delay, offsets, rails and DBV package.'),
 'SN74LVC1G04':('SN74LVC1G04DBVR','Family stem only. Verify DBV-5 and pin 1 NC.'),
 'WSK25125L000DEA':('','R501 1 W part fails 2 W requirement. R2501 must be reviewed independently. No Q01 swap.'),
 'SQJQ112E':('SQJQ112E-T1_GE3','See SQORDER. PowerPAK 8 x 8L vs LFPAK88 copper. Require numbered overlay, package and order suffix.'),
 'LTC1968IMS8':('','Verify exact lead-free suffix, paste and order format.'),
 '74HC390D':('','Confirm manufacturer, supply range and SO16 ordering suffix.'),
 'C10-781688-000':('','Set count only. Confirm M4 screw count and hardware per floating mount.'),
 'SS34':('','Select manufacturer, voltage margin, current and package. SS34 alone is ambiguous.'),
}
# The 0805 strings in R0 use numeric value codes. Request confirmation of encoding.
for code,standard in {'9532':'95K3','1002':'10K0','2942':'29K4','1003':'100K','4872':'48K7'}.items():
    CHECKS['TNPW0805'+code+'BEEA']=('TNPW0805'+standard+'BEEA','Confirm numeric encoding against TNPW letter-decimal grammar. Verify exact listing.')

def prefix(code, groups, default=''):
    matches=[k for k,prefixes in groups.items() if code.startswith(tuple(prefixes.split()))]
    assert len(matches)<=1, (code,matches)
    return matches[0] if matches else default


def distributor(code):
    if code == APL:
        return 'Mouser',APL_LINK
    if code.startswith(('C10-','ZH-')):
        return 'Amphenol','https://amphenol-industrial.com/'
    return 'DigiKey','https://www.digikey.com/en/products/result?keywords='+quote(code,safe='')


# Single-lot engineering allowances, listed as individual units unless otherwise marked.
# Retain existing project amounts where they exist. All other rough rates are deliberately editable here.
EXTRA = {
 '74HC390D':1,'AP63200WU-7':2,'ASE-100.000MHZ-LC-T':4,'ASE-16.000MHZ-LC-T':3,
 'BAT54HT1G':.25,'BSC035N10NS5ATMA1':6,'DFLS1100Q-7':.7,'INA241A2IDDFR':4,'INA241A3IDDFR':4,
 'INA241A4DDFR':4,'ISO1042DWVR':7,'ISO1450DW':7,'LCMXO2-1200HC-6SG32I':19,'LM2733XMF/NOPB':3,
 'LM5170QPHPRQ1':13,'LTC1968IMS8':16,'OPA333AIDBVR':3,'REF35250QDBVR':2.5,'REF5025EID':6,
 'SQJQ112E':8,'STPS30100ST':3,'TLV3201DBVR':1.5,'TLV809EA29DCKR':1,'TLV9032DGKR':2,
 'UCC27511ADBVR':2,'WSK25125L000DEA':4,'WSK2512R0100DEA':4,'NTS-450-148US':225,
 'G7SA-3A1B DC12':55,'PWR263S-35-3R00J':5
}
BARE = {'Power':115,'Control':235,'Supervisor':180,'ClockHead':65,'Tail':20}
LOOM = {
 'H01-P':18,'H01-N':18,'H01-P6':75,'H01-N6':75,'H01-T':5,'H01-KJ':1,'H01-V':1,'H01-RT':1,
 'H01-F':42,'H01-M':85,'H01-J':95,'H01-JT':40,'H02-104':36,'H02-PT':36,'H02-ST':55,
 'H02-TH':16,'H02-CK':22,'H03-J':85,'H03-C':28,'H04-X':5,'H04-C':12,'H05-30':.004,
 'H03-26':.005,'H05-J':45,'H05-F':35,'H05-G':25,'H05-X':150,'H03-X':275,
 'H06-401':95,'H06-404':145,'H06-405':38,'H06-J':1,'H06-T':.25,'H06-X':80,'H04-TS':1.5,
 'H02-AH':70,'H02-AP':9,'H02-AC':45,'H02-AZ':1.5,'H02-AS':1.5,
}
for owner in ['H02-','H03-']:
    LOOM.update({owner+'B'+key:cost for key,cost in zip('HPCZFS',[90,11,45,1.5,18,1.5])})


def interface_rate(r):
    group = re.match('[A-Z]+',r['Ref'])[0]
    if group=='R':
        name = r['Description'].split(' / ')[0]
        if '4T' in name: return 25,'4-terminal shunt'
        if '25W' in name: return 18,'power resistor'
        if 'pulse' in name or '5W' in name: return 7,'pulse/dump element'
        if 'matched' in name or 'HV' in name or '1W' in name: return 1,'special resistor'
        return .4,'resistor'
    if group=='F': return (7,'signal fuse and holder') if 'Kelvin' in r['Description'] else (25,'protected fuse and holder')
    if group=='D': return (1,'indicator or signal clamp') if 'TVS' not in r['Description'] else (4,'TVS')
    if group=='K':
        return (95,'power interrupter') if r['Assembly'] in ['Collector','Disconnect','Front'] else (35,'contact assembly')
    if group=='INT': return 120,'partition host and assembly, no listed items'
    return {'U':(26,'unresolved function'), 'RT':(10,'isolated probe'),'DS':(24,'display'),
            'S':(15,'proof or control'),'C':(.8,'capacitor'),'M':(15,'restraint or film'),
            'J':(35,'outlet')}[group]


def placement_rate(g):
    k = g['footprint'].split(':')[1][0]
    v = g['value']
    if k=='C':
        if 'eff' in v or 'stable' in v or 'adjust' in v: return 1,'characterized capacitor'
        if '100V' in v or '22u' in v: return 1.5,'HV or bulk ceramic'
        return .2,'ceramic'
    if k=='R':
        if 'matched' in v or 'ratio' in v: return 1,'selected resistor'
        if '0.1%' in v or '0.5W' in v: return .45,'precision or power resistor'
        return .05,'chip resistor'
    return {'O':(4,'oscillator'),'D':(4,'clamp placeholder'),'L':(1.5,'shielded inductor')}[k]


def estimate(raw, basis, candidate, existing, fallback=None):
    if raw and D(raw)>0:
        return D(raw),basis
    if candidate==APL:
        return D('12.09'),'comparison only · consolidation/System.md'
    if candidate in existing:
        return existing[candidate],'same MPN · max active I1/R0 design estimate'
    if fallback is None:
        if candidate.startswith('SN74'): fallback=(.6,'logic')
        else: fallback=(EXTRA[candidate],'unit allowance')
    usd,tier=fallback
    return D(str(usd)),'P01 · '+tier


# Pinned document families in Evidence.csv
DOCS.update({
    'ADS1220':'ADS1220',
    'ADS131M02':'ADS131M02',
    'ISO1410':'ISO1410',
    'ISO7720':'ISO7720',
    'ISO7721':'ISO7721',
    'ISO7741':'ISO7741',
    'ISOW7741':'ISOW7741',
    'LM2733':'LM2733',
    'LM4040':'LM4040',
    'OPA333':'OPA333',
    'REF50D':'REF5025',
    'SN74HCS02':'SN74HCS02',
    'SN74HCS08':'SN74HCS08',
    'SN74HCS11':'SN74HCS11',
    'SN74HCS21':'SN74HCS21',
    'SN74HCS32':'SN74HCS32',
    'SN74HCS74':'SN74HCS74',
    'SN74LVC1G08':'SN74LVC1G08',
    'SN74LVC1G11':'SN74LVC1G11',
    'SN74LVC1G123':'SN74LVC1G123',
    'SN74LVC1G126':'SN74LVC1G126',
    'SN74LVC1G3157':'SN74LVC1G3157',
    'SN74LVC1G32':'SN74LVC1G32',
    'SN74LVC1G74':'SN74LVC1G74',
    'SN74LVC1G97':'SN74LVC1G97',
    'SN74LVC244A':'SN74LVC244A',
    'SN74LVC2G04':'SN74LVC2G04',
    'SN74LVC2G17':'SN74LVC2G17',
    'SN74LVC2G74':'SN74LVC2G74',
    'TLV3202':'TLV3202',
    'TLV9001':'TLV9001',
    'TPS2553':'TPS2553',
    'TPS3700':'TPS3700',
    'TPS3808':'TPS3808',
    'TPS54302':'TPS54302',
    'TPS7A20':'TPS7A20',
    'UCC27511':'UCC27511DBVR',
    'BSS':'BSS138W',
    'AP63200':'AP63200',
    'LT3092':'LT3092',
    'MCP':'MCP3204',
    'SRN6045':'SRN6045',
    'JSTX':'XHP- SXH-',
})
for code in (
    'ISOW7741DFMR',
):
    FACTORY[code]='reel 850'
for code in (
    'ISO7720FDWVR',
    'ISO7721DWVR',
    'LM2733XMF/NOPB',
):
    FACTORY[code]='reel 1000'
for code in (
    'ADS131M02IPWR',
    'ISO1410DWR',
    'ISO7741DWR',
    'SN74HCS02PWR',
    'SN74HCS08PWR',
    'SN74HCS11PWR',
    'SN74HCS21PWR',
    'SN74HCS32PWR',
    'SN74HCS74PWR',
    'SN74LVC244APWR',
):
    FACTORY[code]='reel 2000'
for code in (
    'ADS1220IPWR',
    'TLV3202AIDGKR',
):
    FACTORY[code]='reel 2500'
for code in (
    'LM4040A25IDBZR',
    'OPA333AIDBVR',
    'REF5025EIDR',
    'SN74LVC1G08DCKR',
    'SN74LVC1G11DBVR',
    'SN74LVC1G123DCUR',
    'SN74LVC1G126DBVR',
    'SN74LVC1G3157DCKR',
    'SN74LVC1G32DBVR',
    'SN74LVC1G32DCKR',
    'SN74LVC1G74DCUR',
    'SN74LVC1G97DBVR',
    'SN74LVC2G04DCKR',
    'SN74LVC2G17DCKR',
    'SN74LVC2G74DCUR',
    'TLV9001IDBVR',
    'TPS2553DBVR',
    'TPS3700DDCR',
    'TPS3808G33DBVR',
    'TPS54302DDCR',
    'TPS7A2033PDBVR',
    'UCC27511DBVR',
    'BSS138W-7-F',
    'AP63200WU-7',
):
    FACTORY[code]='reel 3000'
FACTORY['XHP-2']='pack 1000'
for code in 'SN74HCS02PW SN74HCS08PW SN74HCS32PW SN74HCS74PW REF5025EID'.split():
    CHECKS[code]=(code+'R','Only the reel spelling was found in the TI addendum. Confirm complete order code and pack.')
CHECKS['STPS20L45D']=('','Confirm exact single-device suffix and package. A dual C variant needs separate land and polarity review.')


def fallback_link(code):
    if code in PROJECT_LINKS:return PROJECT_LINKS[code]
    if code.startswith(('GRM','BLM')):
        return 'https://www.murata.com/en-us/products/productdetail?partno='+quote(code,safe='')
    if code.startswith(('RC','RT')):
        return 'https://www.yageogroup.com/en/product/resistor/chip-resistor'
    return ''


# Additional links from the project. None is a captured price or a PDF-hash claim.
PROJECT_LINKS = {
    '74HC390D':'https://assets.nexperia.com/documents/data-sheet/74HC_HCT390.pdf',
    '9GA0412P6G001':'https://products.sanyodenki.com/en/sanace/dc/dc-fan/9GA0412P6G001/',
    'BAT54HT1G':'https://www.onsemi.com/download/data-sheet/pdf/bat54ht1-d.pdf',
    'LCMXO2-1200HC-6SG32I':'https://www.latticesemi.com/view_document?document_id=39442',
}
CHECKS.update({
    "SN74LVC1G123DCUR":("", "Shared DCU-8 candidate. Overlay Supervisor VSSOP and WireHands DCU lands before merging purchases."),
    "STM32G474RET6":("", "Shared LQFP-64 candidate. Check both Supervisor and Package_QFP libraries, pin one and ordering suffix."),
    'BAT54HT1G':('','D512/513 opposed. 320 mV max at 1 mA exceeds controller 300 mV limit. No broken-Kelvin protection credit.'),
    'BSC035N10NS5ATMA1':('','Verify exact Infineon package, stock suffix, tab and switching margin on Q7801 before use.'),
    'iQE48017A120V-001-R':('','Negative logic enable required. Reject -000-R positive polarity. Verify installed trim and insulation.'),
    'NTCLE413E2103F106A':('','Integral 1000 mm leads. Reconcile trim versus dedicated H01 loom. No assumed splice.'),
})
