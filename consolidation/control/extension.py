"""Load the physical bias and phase networks and their Power harness terminations."""
import csv,json
from pathlib import Path

D=Path(__file__).resolve().parent
def components():
    ports=list(csv.DictReader((D.parent/'boost/Interfaces.csv').open()))
    result={}
    for group in ['aux','phase']:
        for p in json.loads((D.parent/group/'parts.json').read_text()):
            assert p['ref'] not in result,p['ref']
            assert len(p['pins'])==len(p['names'])
            result[p['ref']]=dict(p,origin=group)
    for x,n in enumerate([671,670,672,676,677,681,675,673,678,674,682]):
        net=ports[n-670]['net']
        ref=f'J{n}'
        assert ref not in result
        result[ref]=dict(ref=ref,value=net,fp='WireHands:SolderWirePad_1x01_SMD_1x2mm',
            pins=[net],names=['1'],function=f'To Power J{n-100}',group='Harness',height=0,
            origin='Harness',xy=[3+x*2,74,0])
    return result

def append(spec,byref):
    placement=json.loads((D/'back.json').read_text())
    for ref,row in components().items():
        assert ref not in spec
        x,y,angle=row.get('xy') or placement[ref]
        types=row.get('types',['passive']*len(row['pins']))
        if ref=="J677":types=["power_out"]
        # The grounded switch throw is a passive contact.
        if ref in ("U619","U8221"):types[2]="passive"
        assert len(types)==len(row['pins'])
        pins={str(i+1):(row['names'][i],n or 'NC',types[i]) for i,n in enumerate(row['pins'])}
        spec[ref]=(row['value'],row['fp'],pins,x,y,angle,row['origin'])
        byref[ref]=ref
    return spec

def expected():
    return {r+'.'+str(i+1):net or f"unconnected-({r}-{p['names'][i]}-Pad{i+1})"
       for r,p in components().items() for i,net in enumerate(p['pins'])}
