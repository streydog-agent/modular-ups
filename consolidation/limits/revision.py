"""Control C replaces Control B. Run with system Python and KiCad 9."""
from pathlib import Path
import os, sys, shutil
D=Path(__file__).resolve().parent
B=D.parent/'control'
C=D/'Control'
sys.path.insert(0,str(B))
import build, components3d, extension, schematic
dnp={'R535','R546','R8405','R8408'}
omit=set('TP1201 R539 R540 R542 R543 R8215 R8216 R8217 R8223 Q8220'.split())
bypass={'8401.6':8401,'8402.5':8402,'8403.5':8403}
rear=extension.components()
def legends(silk):
    silk(24,88,'CONTROL C   /   HOLD',1,True)
    silk(24,92,'POST   +   BOOST   +   BRANCH',.92,True)
    silk(2.5,25,'+',.8,True)
    silk(6.5,25,'-',.8,True)
    silk(2.5,38.9,'LIM',.8,True)
def text(t):
    return t.replace('CONTROL B      •      10 A BATTERY INPUT','CONTROL C      •      MEASURED CURRENT')
def panels(p):
    def update(pos,title,caption):
        p[pos-1]=(f'{pos:02}    /    '+title,caption)
    update(7,'M12   •   Branch crest and reverse','R535 open for review. Select from the qualified peak and shutdown delay.')
    update(8,'M12   •   Pack trip','U531 compares measured POST_AVG to the filtered pack setting. See 32.')
    update(9,'M12   •   Branch RMS','R546 open. Require hot path data, ripple transfer and delay before selection.')
    update(10,'M12   •   Supply and branch fault latch','U538 combines post and boost faults. U634 adds the pack fault. See 16.')
    update(16,'M13   •   Direct trip merge','U634.11 asserts SUPPLY_TRIP. U537 ORs it with output trips before storage.')
    update(20,'M05   •   Boost peak and total post current','FAST_TRIP stays direct. U8211.7 now compares POST_AVG to POST_REF.')
    update(22,'M06   •   Single command range','U618 gain is 1.18. Independent current trips veto the command.')
def panels_extra(put,note,box,line):
    for x,n,title,cols,caption in [
        (23,30,'Total post current    /    TP8401 +   TP8402 -',
         [('TP8401 TP8402 R8401 R8402',18,10),('U8401 C8401',27,20),('C8400 R8404 C8404 TP8404',18,10)],
         'External 2 mOhm R8400 ahead of all loads. POST_AVG = 100 mV/A.'),
        (286,31,'Independent boost average',
         [('U8403 C8403',27,20),('R8407 C8407',21,16),('R8408 R8409',21,16)],
         'TRIP_I uses R501 force taps. Calibrate path gain and offsets.'),
        (549,32,'Pack setting    /    external proof required',
         [('U8402 C8402',27,20),('TP8403 R8403',21,16),('TP8405',24,0)],
         'A missing PWM pulls low. Gate HARD_OK on freshness and readback.')]:
        box(x,748,259,64)
        note(x+4,754,f'{n}    /    '+title,2.22)
        line(x,759,x+259,759)
        for i,(names,start,dy) in enumerate(cols):
            for j,ref in enumerate(names.split()):put(ref,x+45+84*i,748+start+j*dy)
        note(x+4,806,caption,1.52)
    note(823,757,'HOLD     /     JP602 OPEN',2.55)
    note(823,769,'R535, R546, R8405 and R8408 are DNP. No live use.',1.8)
    note(823,779,'External pack shunt, rail proof and interruption required.',1.8)
def kelvin(fixed,groups,layer):
    # Mirror through the differential capacitor. No vias and no plane references in the pair.
    for sign,x,dirn in [('P',2.5,1),('N',6.5,-1)]:
        k='POST_K'+sign
        n='POST_'+sign
        fixed(k,[(x,27),(x,29.775)],layer)
        fixed(n,[(x,31.425),(x,31.875),(x+dirn*1.225,33.1),
                 (x+dirn*1.225,33.8),(x+dirn*.7,34.325),(x+dirn*.7,35.025)],layer)
        del groups[n],groups[k]
def prepare(s,old):
    for ref in omit:
        del s[ref],old[ref]
        rear.pop(ref,None)
    def change(r,pins=None,value=None):
        v,f,t,x,y,a,g=s[r]
        for pin,net in (pins or {}).items():
            name,_,kind=t[str(pin)]
            if (r,pin) in [('U538',10),('U538',13),('U634',11)]:kind='output'
            t[str(pin)]=(name,net,kind)
        s[r]=(value or v,f,t,x,y,a,g)
    def add(r,base,x,y,nets,value=None,angle=0):
        v,f,t,*_=s[base]
        names=nets.split()
        assert len(names)==len(t)
        pins={str(j):(t[str(j)][0],n,t[str(j)][2]) for j,n in enumerate(names,1)}
        s[r]=(value or v,f,pins,x,y,angle,'aux')
        old[r]=r
        rear[r]=dict(height=rear[base]['height'] if base in rear else 1.45)
    def resistor(i,x,y,pins,value='10k0 0.1%',angle=0): add('R'+str(i),'R8212',x,y,pins,value,angle)
    def cap(i,x,y,pins='V3V3 PGND',value='100n X7R',angle=0):add('C'+str(i),'C8210',x,y,pins,value,angle)
    def pad(i,x,y,name):add('TP'+str(i),'TP8200',x,y,name,name)
    pad(8401,2.5,27,'POST_KP')
    pad(8402,6.5,27,'POST_KN')
    resistor(8401,2.5,30.6,'POST_KP POST_P','1R 0.1%',90)
    resistor(8402,6.5,30.6,'POST_KN POST_N','1R 0.1%',90)
    cap(8400,4.5,33.1,'POST_P POST_N','1n 100V C0G',180)
    add('U8401','U8210',4.5,36,'POST_N PGND PGND PGND POST_I V3V3 PGND POST_P','INA241A3IDDFR',0)
    cap(8401,1.4,36,angle=90)
    resistor(8404,10.5,32,'POST_I POST_AVG')
    cap(8404,10.5,34.1,'POST_AVG PGND')
    pad(8404,10.5,37,'POST_AVG')
    pad(8403,2.5,41.5,'PACK_PWM')
    resistor(8403,2.5,44.3,'PACK_PWM PGND')
    add('U8402','U8221',6.5,42,'BR_REF PGND PGND PACK_CHOP V3V3 PACK_PWM')
    cap(8402,9.4,42,angle=90)
    pad(8405,12.3,42,'PACK_SET')
    change('R541',{1:'PACK_CHOP',2:'PACK_SET'},'10k0 0.1%')
    change('C537',{1:'PACK_SET'},'100n stable')
    change('U531',{1:'PACK_OC',3:'POST_AVG',4:'PACK_SET'})
    change('TP1216',{1:'PACK_OC'},'PACK_OC')
    change('U8211',{5:'POST_AVG',6:'POST_REF',7:'POST_OC'})
    resistor(8405,27.9,54,'BR_REF POST_REF','SELECT POST',90)
    resistor(8406,27.1,62.8,'POST_REF PGND',angle=90)
    add('U8403','U531',44.6,49.5,'BOOST_OC PGND BOOST_AVG BOOST_REF V3V3')
    cap(8403,44.6,46.5)
    resistor(8407,44.6,55,'TRIP_I BOOST_AVG')
    cap(8407,44.6,52.9,'BOOST_AVG PGND')
    resistor(8408,27.3,37.65,'BR_REF BOOST_REF','SELECT BOOST',90)
    resistor(8409,27.25,41.3,'BOOST_REF PGND',angle=90)
    change('U538',{8:'POST_OC',9:'BOOST_OC',10:'PATH_OK',11:'PATH_OK',12:'PATH_OK',13:'PATH_OC'})
    change('U634',{11:'SUPPLY_TRIP',12:'PACK_OC',13:'PATH_OC'})
    change('U537',{4:'SUPPLY_TRIP'})
    change('R535',value='SELECT CREST')
    change('R546',value='SELECT RMS')
    change('R8222',{1:'CMD_FB',2:'AGND'},'10k0 0.1%')
    change('U618',{4:'CMD_FB'})
    resistor(8420,4.6,61.55,'CMD_DRV CMD_FB','1k80 0.1%')
def main():
    spec,cards,byref=build.extract()
    prepare(spec,byref)
    C.mkdir(exist_ok=True)
    os.chdir(C)
    build.HERE=components3d.HERE=C
    shutil.copytree(B/'Shapes',C/'Shapes',dirs_exist_ok=True)
    rev=sys.modules[__name__]
    build.project(spec)
    schematic.write(spec,build.uid,revision=rev)
    build.build(spec,cards,byref,revision=rev)
if __name__=='__main__':main()
