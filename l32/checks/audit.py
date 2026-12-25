"""Fail closed on missing cross-domain evidence. Pure offline checks of supplied files."""
import base64,csv,io,json,re,subprocess,shutil,zipfile,zlib
import xml.etree.ElementTree as ET
from pathlib import Path
p=Path(__file__).resolve().parents[1]
def table(name):
    with (p/name).open() as stream: return list(csv.DictReader(stream))
def xml(s):
    report=p/('electrical/verification/kicad_'+s+'_L32.rpt')
    assert 'ERC messages: 0  Errors 0  Warnings 0' in report.read_text()
    doc=ET.parse(report.with_name('net_'+s+'_L32.xml'))
    nodes={(r.get('ref'),int(r.get('pin'))):n.get('name').split('/')[-1] for n in doc.findall('nets/net') for r in n.findall('node') if r.get('pin').isdecimal()}
    for key,pin,net in [
        ('U617',6,'FAST_PLUS'),('U617',11,'CLK_OK'),('U617',12,'CLK_HELD'),('U617',13,'COOL_OK'),
        ('U617',14,'SOURCE_OK'),('U612',4,'FAST_PLUS'),('U634',8,'FAST_PLUS'),('U634',1,'FAST_TRIP'),
        ('U634',2,'BRANCH_TRIP'),('U634',5,'CK_LOST'),('U634',10,'INPUT_LOSS'),('U534',3,'BR_CLEAR'),
        ('U630',8,'BR_CLEAR'),('U501',40,'SYNCIN'),('U501',41,'SYNCOUT'),('R1801',2,'SYNCIN'),
        ('U1803',2,'SYNCIN'),('U1804',4,'CLK_OK'),('B1401',3,'FAN_RPM'),('U1405',8,'COOL_OK')]:
        assert nodes[key,pin]==net,(key,pin,net,nodes[key,pin])
    for ref in range(502,510):
        assert [nodes[f'C{ref}',j] for j in [1,2]]==['HV_LOCAL','PGND']
    for key in ('J3801','J1801','J1802','J1803'):
        for j,net in enumerate(contacts,1):
            if key!='J1803' or j in [2,3]:assert nodes[key,j]==net
    assert len(doc.findall('components/comp'))==821
    print(s,'821 references, ERC, M05 storage, M12-M14 trip and M18 synchronization paths PASS')
def cad(kind,n):
    root='mechanical/review/'+kind
    r=table(root+'_inventory.csv')
    fc,st=table(root+'_audit.csv')
    assert fc['Reload']=='FreeCAD' and st['Reload']=='STEP'
    for k in list(fc)[1:]:assert fc[k]==st[k],k
    assert int(fc['Features'])==len(r) and int(fc['Solids'])==sum(int(q['Solids']) for q in r),(kind,len(r),fc)
    assert not int(fc['Source overlaps >1e-5 mm3'])
    assert sum(q['Description'].startswith('B1401 | 9GA') for q in r)==n
    f=p/('mechanical/models/L32_'+kind+'.FCStd')
    with zipfile.ZipFile(f) as z:assert z.testzip() is None and 'Document.xml' in z.namelist()
    assert f.with_suffix('.step').read_bytes().rstrip().endswith(b'END-ISO-10303-21;')
    if kind=='Packed':
        assert [float(fc[k+' mm']) for k in ['Width','Depth','Height']]==[314,282,224]
        assert all(any(q['Group']==j for q in r) for j in ('Head','Inverter','Tail','Harness1','Harness2','Harness3'))
    # Source assembly is translated intact when packed. Its head stores separately.
    keys={(q['Group'],q['Description']):q for q in r}
    checked=0
    for i in range(int(kind=='Packed'),n+1):
        a=('Source'+str(i),'J1802') if i else ('Head','J3801')
        b=('Source'+str(i+1),'J1801') if i<n else ('Tail','J1803')
        for j,name in enumerate(contacts,1):
            def get(t):return keys.get((t[0],t[1]+'.'+str(j)+' | '+name))
            u,v=get(a),get(b)
            if i==n and j in (1,4):
                assert u and not v
                continue
            assert u and v and u['Xmax']==v['Xmin'] and all(u[k]==v[k] for k in ('Ymin','Zmin','Ymax','Zmax')),(kind,i,j,u,v)
            checked+=1
    print(kind,fc['Solids'],'solids, matching reload reports,',checked,'aligned clock contacts,',n,'fan frames PASS')
def viewer():
    html=(p/'mechanical/review/L32_viewer.html').read_text()
    script=html.split('<script>')[1].split('</script>')[0]
    items=json.loads(script.split('const meta=')[1].split(',views=')[0])
    assert {a[1] for a in items if a[0]=='Deployed'}>={'Source1','SourceCore','Head','HeadCore','Tail'}
    blob=base64.b64decode(script.split("atob('")[1].split("'")[0])
    length=0
    for state,g,start,size,bounds in items:
        assert start==length and size>0 and size%3==0 and len(bounds)==6
        length+=size
    assert len(zlib.decompress(blob))==length*10
    if shutil.which('node'):subprocess.run(['node','--check','--input-type=module'],input=script,text=True,check=True)
    print('Viewer payload',length//3,'triangles, group ranges and payload PASS')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    contacts=['CLK5_ISO','CLK_A','CLK_B','CLK_R_ISO']
    for variant in ('Battery','Upgrade','Instrument'):xml(variant)
    b={r['Ref']:r for r in table('electrical/population.csv')}
    for ref in ('JP401','JP601','JP602','R523'):
        assert all(b[ref][k]=='omit' for k in ['Schematic','Instrument','Upgrade'])
    for file,n in [('dispatch/Veto',350),('dispatch/Dispatch',116),('protection/Waves',1550),('protection/Bench',186),
          ('thermal/Stress',200),('thermal/Chain',416),('thermal/Ripple',300),('checks/Stability',95),('checks/Skew',150),('checks/Range',848),('clock/Profiles',136)]:
        rows=table(file+'.csv')
        assert len(rows)==n,(file,len(rows))
        assert all(float(r.get('authorized_W','0'))==0 for r in rows)
    print('Study counts and open links PASS')
    viewer()
    for kind in ('Deployed','Upgrade','Packed','Expansion'):cad(kind,14 if kind=='Expansion' else 3)
