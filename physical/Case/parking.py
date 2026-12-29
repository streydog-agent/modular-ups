"""Flush, marked cover positions for a stationary empty case."""
from datum import *
from tempfile import TemporaryDirectory


def positions():
    # Reference, X/Y lower left, width, depth, return position.
    for j in range(3):
        x=126.*j
        s=f'S0{j+1}_'
        yield s+'InletGuard',x+29.5,16.5,50.,39.,'Station '+str(j+1)+' · inlet',SEAL
        yield s+'LeadGuard',x+83.5,18.,27.,30.,'Lead '+str(j+1)+' · plug',ACCENT
        yield s+'JawBlindP',x+33.,164.50,28.,34.,'Lead '+str(j+1)+' · red jaw',RED
        yield s+'JawBlindN',x+71.,164.50,28.,34.,'Lead '+str(j+1)+' · return jaw',SKIRT
    yield 'Ends',30.,66.5,86.,91.5,'Split pair · S01 A and load INV',AMBER


def apply(m,stock):
    for key,x,y,w,d,ret,rgb in positions():
        patch=roundrect(x,y,1.55,w,d,.15,2.)
        m.add('Mark'+key,'Park • '+ret,patch,rgb,'VMQ print','flush coat','CK-Mark-%g-%g'%(w,d),
              note='Return to '+ret+'. Empty case stationary only.')
        stock=bore(stock,patch)
    return stock


def mapping(directory):
    from composition import tab
    from sources import imported
    from clamp import blind
    end={'Paired_Aguard','Paired_Aguardlock','Paired_INVguard','Paired_INVrear','L01_LoadParking'}
    held=tr((620.,270.,2.1))
    live={}
    count=0
    for ref,k,f,layer in tab('Deployed'):
        if layer!='Park' or k in ('Base','Roof','Shelf','Seats','Folded'):
            continue
        shape=blind().shape if k=='JawBlind' else imported(k).shape
        a=held.inverse().at(f).apply(shape)
        live[ref]=dim(a)
        count+=len(a.Solids)
    assert count==57,count
    with (directory/'Parking.csv').open('w',newline='') as g:
        writer=csv.writer(g,lineterminator='\n')
        writer.writerow(['HandledUnit','X0','Y0','X1','Y1','Z0','ReturnedTo','Components','Status'])
        for key,x,y,w,d,destination,rgb in positions():
            members=sorted(end) if key=='Ends' else [key]
            boxes=[live.pop(name) for name in members]
            for a,b,z,c,e,h in boxes:
                assert a>=x and b>=y and c<=x+w and e<=y+d,key
            assert abs(min(b[2] for b in boxes)-1.70)<.001
            writer.writerow([key,x,y,x+w,y+d,1.70,destination,' '.join(members),'HOLD'])
    assert not live
    assert len(list(positions()))==13
    print('Vacated tray',count,'solids in 13 parking footprints')


if __name__=='__main__':
    if '--write' in sys.argv:
        mapping(HERE)
    else:
        with TemporaryDirectory() as d:
            mapping(Path(d))
            assert (Path(d)/'Parking.csv').read_bytes()==(HERE/'Parking.csv').read_bytes()
