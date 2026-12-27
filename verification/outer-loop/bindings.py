"""Read-only comparison points in the electronic design exports."""
from csv import DictReader
from collections import defaultdict
from bridge import ROOT
from records import row


def read(name):
    with (ROOT/'electronics'/name).open() as stream:
        return list(DictReader(stream))


def bindings():
    searches={
        'Power': 'U501 R528 R628 C516 C616 C517 C520 C513 C519 R525 R570 R518 C514 R516 R517 R519 R520 R526 R521 R522 R524 R607 Q570 R573 R574 J572 J573 J574 J581 '
                 'R591 R592 R571 R572 R671 R672 C521 C621 R610 R611 C601 '
                 'C502 C504 C505 C506 C507 C508 C509 R580 L501 L502 D503 D504 Q7801 U7821 J7823 J7824',
        'Control': 'U701 U8220 U8221 C8223 R8221 R8222 R8420 U618 U619 R609 R501 U505 U8210 '
                   'C551 J560 J561 Q561 Q562 U612 U617 U1807 JP602 J672 J673 J674 J681',
        'Supervisor': 'U2103 U2120 U2121 U2122 R2150 R2151 R2152 C2150 J2104 J2121',
        'Collector': 'R2102 F90003 F90004 J2121',
        'Front': 'U401 Q401 Q402 U405 U407 K401 K402 R414',
        'Bank': 'F2111 F2112 F2113 F2114 F2115 F2116 C2101 C2102 C2103 C2104 C2105 C2106',
        'Tee': 'K90007 RD7801 RD7802',
        'Disconnect': 'J104 K90012 R90203 Q90007 Q90008 Q90009 Q90010 F1101',
        'SharedHead': 'U92005 U92007',
        'SharedStation': 'J104',
    }
    parts={}
    for x in read('Parts.csv'):
        parts[x['board'],x['reference']]=(x['value'],x['pins'])
    pins=defaultdict(list)
    for x in read('Supervisor/Pins.csv'):
        pins['Supervisor',x['reference']].append(x['pin']+'='+x['net'])
    for x in read('Supervisor/Parts.csv'):
        key='Supervisor',x['Reference']
        parts[key]=(x['MPN']+' '+x['Value'],' '.join(pins[key]))
    for x in read('interfaces/Pins.csv'):
        pins[x['Assembly'],x['Ref']].append(x['Pin']+'='+x['Net'])
    for x in read('interfaces/Parts.csv'):
        key=x['Assembly'],x['Ref']
        parts[key]=(x['MPN']+' '+x['Description'],' '.join(pins[key]))
    for x in read('distribution/Pins.csv'):
        key=x['project'],x['ref']
        pins[key].append(x['pin']+'='+x['net'])
        parts[key]=(x['value'],' '.join(pins[key]))
    for board,refs in searches.items():
        for ref in refs.split():
            value,wires=parts[board,ref]
            assert wires, (board,ref)
            yield row(assembly=board,reference=ref,export_value=value,export_pins=wires)
