#!/usr/bin/python3
"""I1 schematic writer. Flat partition sheets exchange named interfaces only."""
from hardware import *
from collections import Counter
import subprocess,json,uuid,tempfile,xml.etree.ElementTree as ET,os,re
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'modular-ups/I1/'+s))
def esc(s):return str(s).replace('"',"'").replace('\\','/')
def run(*cmd):
    return subprocess.run(cmd,check=True,capture_output=True,text=True)
def txt(size=1.27,anchor='',hide=False):
    return f'(effects(font(size {size} {size}))'+(f'(justify {anchor})' if anchor else '')+('(hide yes)' if hide else '')+')'
def prop(k,v,x,y,hide=False):
    return f'(property "{k}" "{esc(v)}"(at {x} {y} 0){txt(1.15,hide=hide)})'
def symbol_type(part,name):
    # Unknown blocks are functional passive ports, never assertions of verified drive.
    if name.startswith(('NC','DNU')):return 'passive'
    if part['mpn'].startswith(('SN74LVC','TLV','ISO77','UCC53','LTC7001')):
        if name in ('Y','Q','Q_N','OUT','OUT1','OUT2','OUTH','OUTL','TGUP','TGDN'):return 'output'
    return 'passive'
def sheet(pg,folder,pro,allnets):
    assembled=pg=='Carrier'
    folder.mkdir(exist_ok=True,parents=True)
    members=[p for p in P.values() if p['page']==pg]
    ns=Counter(n for p in members for _,_,n in p['pins'] if n!='-')
    interfaces=sorted(n for n in ns if ns[n]<allnets[n])
    # Symbolic off-page buses alone are excluded from every quantity.
    if not assembled:
        for j in range(0,len(interfaces),10):
            bundle=interfaces[j:j+10]
            members.append(dict(ref='X'+str(9801+j//10),value='Off sheet',mpn='PORT',role='Match labels using Pins.csv',
                                 pins=[(str(i+1),'NET',n) for i,n in enumerate(bundle)],kind='BOUNDARY',url=''))
    lib=[];items=[];root=uid(pg);w=236 if assembled else 1000
    def note(x,y,body,size=1.7):
        items.append(f'(text "{esc(body)}" (exclude_from_sim no)(at {x} {y} 0){txt(size,"left")}(uuid "{uid(pg+body)}"))')
    def line(x,y,u,v):
        items.append(f'(polyline(pts(xy {x} {y})(xy {u} {v}))(stroke(width 0.4)(type default)(color 11 112 121 1))(fill(type none))(uuid "{uid(pg+str((x,y,u,v)))}"))')
    note(12,11,'I1    /    '+assemblies[pg][0],2.6 if assembled else 3.6)
    note(12,19,'HOLD    /    OFFLINE ONLY    /    NO FABRICATION, TEST OR DRIVE',1.65)
    line(12,25,w-12,25)
    ncol=2 if assembled else 9
    cy=[32]*ncol
    for p in members:
        ref=p['ref'];pins=p['pins'];k=len(pins)
        name='I1_'+ref
        is2=k==2 and ref.startswith(('R','C')) and not ref.startswith('RT')
        half=1.27 if is2 else max(2.54,2.54*((k+1)//2))
        col=cy.index(min(cy))
        x=round(15+(col+.5)*(w-30)/ncol,3);y=round(cy[col]+half+4,3)
        x,y=(round(round(t/1.27)*1.27,3) for t in (x,y))
        cy[col]+=2*half+13
        ft=({'U':'Quarter','R':'Open','J':'Wire'}[ref[0]] if assembled else '')
        land='Carrier:'+ft if ft else ''
        flags=f'(exclude_from_sim no)(in_bom {"no" if p["kind"] in ("BOUNDARY","PORT","EXCLUDED") else "yes"})(on_board {"yes" if assembled else "no"})'
        z='(pin_names(hide yes))(pin_numbers(hide yes))' if is2 else '(pin_names(offset 0.7))'
        sy=f'(symbol "{pro}:{name}"{z}{flags}'
        sy+=prop('Reference',re.match('[A-Z]+',ref).group(),0,half+2.54)+prop('Value',p['value'],0,-half-2.54)
        sy+=prop('Footprint',land,0,0,True)+prop('Datasheet',p['url'],0,0,True)
        stroke='(stroke(width 0.22)(type default))'
        if is2:
            if ref.startswith('C'):pic=''.join(f'(polyline(pts(xy {l} -1.6)(xy {l} 1.6)){stroke}(fill(type none)))' for l in [-.76,.76])
            else:pic=f'(rectangle(start -2.54 1.02)(end 2.54 -1.02){stroke}(fill(type none)))'
        else:pic=f'(rectangle(start -17.78 {half})(end 17.78 {-half}){stroke}(fill(type background)))'
        sy+=f'(symbol "{name}_0_1" {pic})(symbol "{name}_1_1"'
        st=f'(symbol(lib_id "{pro}:{name}")(at {x} {y} 0)(unit 1){flags}(dnp {"yes" if p["kind"]=="DNP" else "no"})(uuid "{uid(pg+ref)}")'
        st+=prop('Reference',ref,x,y-half-2.5)+prop('Value',p['value'],x,y+half+2.5)
        st+=prop('Footprint',land,x,y,True)+prop('Datasheet',p['url'],x,y,True)
        st+=prop('MPN',p['mpn'],x,y,True)+prop('Role',p['role'],x,y,True)+prop('Status',p['kind']+' HOLD',x,y,True)
        for j,(num,pin,net) in enumerate(pins):
            sign=-1 if j*2<k else 1
            dx=(5.08 if is2 else 21.59)*sign
            dy=0 if is2 else round(half-2.54-min(j,k-1-j)*5.08,3)
            length=(4.32 if ref.startswith('C') else 2.54) if is2 else 3.81
            sy+=f'(pin {symbol_type(p,pin)} line (at {dx} {dy} {180 if sign>0 else 0})(length {length})(name "{esc(pin)}" {txt(1.02)})(number "{num}" {txt(.94)}))'
            ident=pg+ref+'.'+num
            st+=f'(pin "{num}" (uuid "{uid(ident)}"))'
            xx=round(x+dx,3);yy=round(y-dy,3)
            if net=='-':
                items.append(f'(no_connect(at {xx} {yy})(uuid "{uid(ident+"nc")}"))')
            else:
                zz=round(xx+sign*3.81,3)
                items.append(f'(wire(pts(xy {xx} {yy})(xy {zz} {yy}))(stroke(width 0)(type default))(uuid "{uid(ident+"wire")}"))')
                items.append(f'(label "{net}"(at {zz} {yy} {0 if sign>0 else 180}){txt(1.12,"left" if sign>0 else "right")}(uuid "{uid(ident+"net")}"))')
        lib.append(sy+'))')
        items.append(st+f'(instances(project "{pro}"(path "/{root}"(reference "{ref}")(unit 1)))))')
    yy=round(max(cy)+7,2);line(12,yy,w-12,yy)
    note(12,yy+8,'Open enable R2504. Wire pairs on rear. No load authorization.' if assembled else
         'X98xx carries off-sheet names. RFQ blocks have functional pins. Check the individual MPN and scope before using any terminal number.',1.65)
    note(12,yy+15,'S05 only. Local sense connections at U2501 pins 4 and 8.' if assembled else
         'Never tie negative returns by name similarity. One station sheet set per source. Inverter alternatives and pod require separate populations.',1.65)
    height=round(yy+31,2)
    header=f'(kicad_sch(version 20250114)(generator "eeschema")(uuid "{root}")(paper "User" {w} {height})(title_block(title "{pg} / HOLD")(rev "I1")(company "Modular UPS"))'
    path=folder/(pro+'.kicad_sch')
    path.write_text('\n'.join([header,'(lib_symbols',*lib,')',*items,'(sheet_instances(path "/"(page "1")))(embedded_fonts no))','']))
    (folder/(pro+'.kicad_sym')).write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'+'\n'.join(lib).replace(pro+':I1_','I1_')+')\n')
    (folder/'sym-lib-table').write_text('(sym_lib_table(version 7)\n (lib(name "'+pro+'")(type "KiCad")(uri "${KIPRJMOD}/'+pro+'.kicad_sym")(options "")(descr "I1 review symbols")))\n')
    (folder/(pro+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':pro+'.kicad_pro','version':1},'sheets':[[root,pg]]},indent=2)+'\n')
    return path,members
def verify(path,members):
    with tempfile.TemporaryDirectory() as t:
        f=Path(t)/'erc.json'; out=Path(t)/'nets.xml'
        run('kicad-cli','sch','erc','--severity-all','--format','json','-o',str(f),str(path))
        issues=[v for pg in json.loads(f.read_text())['sheets'] for v in pg['violations']]
        if issues:print(path.name,len(issues),issues[:2])
        run('kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(out),str(path))
        tree=ET.parse(out)
        actual={(pin.get('ref'),pin.get('pin')):net.get('name').strip('/') for net in tree.findall('./nets/net') for pin in net.findall('node')}
        expected={(p['ref'],i):n for p in members for i,a,n in p['pins'] if n!='-'}
        found={k:v for k,v in actual.items() if not v.startswith('unconnected-')}
        assert expected==found,(list(expected.items()-found.items())[:5],list(found.items()-expected.items())[:5])
        return [len(members),len(expected),len(issues),'MATCH','HOLD']
def build():
    system()
    nodes=Counter(n for p in P.values() for _,_,n in p['pins'] if n!='-')
    assert min(nodes.values())>=2,[n for n,v in nodes.items() if v==1]
    reports=[]
    with tempfile.TemporaryDirectory() as t:
        pdf=[]
        for pg in assemblies:
            path,members=sheet(pg,D/'Carrier' if pg=='Carrier' else D/'schematics'/pg,pg,nodes)
            reports.append([pg,*verify(path,members)])
            page=Path(t)/(pg+'.pdf')
            run('kicad-cli','sch','export','pdf','--exclude-drawing-sheet','-o',str(page),str(path))
            pdf.append(str(page))
        run('pdfunite',*pdf,str(D/'Schematics.pdf'))
    write('Audit.csv','Page Symbols Connected_pins ERC Pin_parity Status',reports)
    assert all(not r[3] for r in reports)
if __name__=='__main__':build()
