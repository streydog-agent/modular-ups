"""Hash the fixture inputs and outputs used to exchange a reviewed station."""
from datums import HERE,PHYSICAL,INTERCONNECT
from pathlib import Path
import hashlib,csv,io,sys


OUT=HERE/'Basis.csv'


def sources():
    yield 'Datums',PHYSICAL/'Interface.csv'
    for k in ('Power','Control'):
        for f in ('Assembly.csv','Terminals.csv',k+'.step'):
            yield 'Electronics fit',PHYSICAL/k/f
    yield 'Electronics fit',PHYSICAL/'Power'/'Pairs.csv'
    for k in ('Kit','BOM','Seats','Mates','Wires','Pins','Links'):
        yield 'Frozen field circuit',INTERCONNECT/(k+'.csv')
    yield 'Dissipation probe',PHYSICAL/'Power/Evidence/Heat.csv'
    yield 'Dissipation probe',PHYSICAL.parent/'electronics/Control/Supply.csv'
    yield 'Dock registration',PHYSICAL/'Load'/'Exchange'/'Poses.csv'
    yield 'Shared drawing primitives',PHYSICAL/'Load/drawing.py'
    yield 'Candidate wire data',PHYSICAL/'Load'/'Sources.csv'
    for name in ('Wire.csv','Trial.csv','Shoulders.csv','Transfer.csv',
                 'Blanks.csv','Parking.csv','Static.csv',
                 'Exchange/Parts.csv','Exchange/Envelopes.csv','Exchange/Harness.step.gz'):
        yield 'Installed harness',PHYSICAL/'Harness'/name
    yield 'Support contact',PHYSICAL/'Case'/'Lands.csv'
    for f in sorted(HERE.glob('*.py')):
        yield 'Station source',f
    yield 'Station source',HERE/'run.sh'
    for f in sorted(HERE.glob('*.csv')):
        if f!=OUT:
            yield 'Station index',f
    for f in sorted((HERE/'Exchange').glob('*')):
        if f.suffix in ('.step','.csv'):
            yield 'Exchange',f
    for f in sorted((HERE/'Profiles').glob('*.dxf')):
        yield 'Flat pattern',f
    yield 'Native detail',HERE/'Station.FCStd'
    for f in sorted((HERE/'Views').glob('*.jpg')):
        yield 'Native illustration',f
    for f in ('Assembly','Fabrication','Machining'):
        yield 'Review drawing',HERE/(f+'.pdf')
    for f in sorted(HERE.glob('*.md')):
        yield 'Review notes',f


def basis():
    result=io.StringIO()
    w=csv.writer(result,lineterminator='\n')
    w.writerow(('Basis','File','Bytes','SHA256','State'))
    for purpose,f in sources():
        w.writerow((purpose,f.relative_to(PHYSICAL.parent).as_posix(),f.stat().st_size,
                    hashlib.sha256(f.read_bytes()).hexdigest(),'HOLD'))
    return result.getvalue()


if __name__=='__main__':
    text=basis()
    if '--write' in sys.argv:
        OUT.write_text(text)
    assert OUT.read_text()==text
    print('Checked',len(text.splitlines())-1,'station source and index digests. Compressed STEP hashes in Exchange/Envelopes.csv')
