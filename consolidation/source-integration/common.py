"""Local libraries and deterministic capture helpers used by the two R1 boards."""
from pathlib import Path
import os,re,csv,sys,json,hashlib
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
P=D.parent
K=Path(os.environ.get('KICAD_DATA','/usr/share/kicad'))
OUT=Path(os.environ.get('R1_OUT',D)).resolve()
def replace(text,old,new,n=1):
    assert text.count(old)==n, (old,text.count(old),n)
    return text.replace(old,new)
def rows(path):
    with open(path) as f:return list(csv.DictReader(f))
def write(path,header,items):
    with open(path,'w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(header.split());w.writerows(items)
def kelvin(library):
    # Keep the outer edge at +/-4.13, the 3.68 force gap and the 0.51 lateral slot.
    old='R_Shunt_Vishay_WSK2512_6332Metric_T1.19mm'
    s=(K/'footprints/Resistor_SMD.pretty'/(old+'.kicad_mod')).read_text()
    s=replace(s,'3.43 1.27','3.28 1.27')
    s=replace(s,'3.43 -1.27','3.28 -1.27')
    s=replace(s,'(size 1.4 0.76)','(size 1.7 0.76)',2)
    s=s.replace('-2.5 1.7','-2.1 1.7').replace('2.53 -1.7','2.1 -1.7')
    (library/'WSK2512_T119_R1.kicad_mod').write_text(s.replace(old,'WSK2512_T119_R1',1))
def pins(names,nets,types={}):
    if type(nets)==str:nets=nets.split()
    if type(names)==str:names=names.split()
    if names is None:names=[str(i+1) for i in range(len(nets))]
    assert len(names)==len(nets),(names,nets)
    return {str(i):(name,net,types.get(i,'passive')) for i,(name,net) in enumerate(zip(names,nets),1)}
def mut(s,ref,func):
    v,fp,t,x,y,a,key=s[ref]
    s[ref]=func(v,fp,t,x,y,a,key)
WIRE='WireHands:SolderWirePad_1x01_SMD_1x2mm'
R0402='Resistor_SMD:R_0402_1005Metric'
R0603='Resistor_SMD:R_0603_1608Metric'
C0402='Capacitor_SMD:C_0402_1005Metric'
C0603='Capacitor_SMD:C_0603_1608Metric'
C0805='Capacitor_SMD:C_0805_2012Metric'
SOT5='Package_TO_SOT_SMD:SOT-23-5'
SOT6='Package_TO_SOT_SMD:SOT-23-6'
SO8='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'
