"""Window and tail marks. One 12/3 cord, one separate PE frame lead."""
from earth import *
from cord import routes

STRIP_END=25.4*9/16
HUSK=25.4*7/4
SHORT=25.4*5/4
CAPTURE=14.4
MID_WIDTH=12.

def window():
    s=0.
    p=V(EARTH_X[0],PEY,PE_UPPER)
    for r in through_pe().reaches:
        if not r.rad and (r.tangent-Y).Length<1.e-6:
            dp=p-r.start
            if dp.cross(Y).Length<1.e-6 and 0<dp.y<r.length:
                assert min(dp.y,r.length-dp.y)>MID_WIDTH/2+.3
                return s+dp.y
        s+=r.length
    raise ValueError('Lay-in must be on the first straight PE arm.')

def marks():
    active=routes(False)
    cold=routes()
    q=through_pe()
    jacket=[]
    out=[]
    def push(ref,mark,number,unit,kind,datum,tool):
        out.append((ref,mark,mm(number),unit,kind,datum,tool,HOLD))
    for i,label in enumerate(['J9301','J9302']):
        assert abs(cold[i].length-active[i].length)<1.e-4
        f=case_mouth(i)
        length=CAPTURE+cold[i].length+f.length
        jacket.append(length)
        push(label,'Jacket between strip lines',length,'mm','fixture target',
             'QF end to jacket cut under husk','Gauge installed lengths and cable lay')
        push(label,'Exterior loop',cold[i].length,'mm','finished arc',
             'Husk exit to branch grip opening','R56.50 centre minimum geometry')
        push(label,'Grip in branch',f.length,'mm','fixture target',
             'Outer plane to jacket split','Retain complete jacket under both split shoes')
        push(label,'Grip in elbow',CAPTURE,'mm','trial',
             'Husk exit inward to strip line','Confirm with supplier or received sample')
        fig=5 if i==0 else 1
        push(label,'End jacket strip',HUSK,'mm','manufacturer',
             'Factory end','PK-A3159 Fig '+str(fig)+' Table 1')
        for net,terminal,hot in [('L',1,'brass'),('N',2,'silver'),('PE',3,'green')]:
            tag=label+'.'+str(terminal)
            keep=HUSK if (net=='PE')==bool(i) else SHORT
            push(tag,'Core trim '+net,keep,'mm','manufacturer',
                 'Jacket edge to tip','Fig '+str(fig)+' · '+hot)
            push(tag,'Insulation strip',STRIP_END,'mm','manufacturer',
                 'Conductor tip','Copper only in clamp. No tinning')
        for term in ('Terminal screws','Grip screws'):
            push(label,term+' minimum',12.,'in lbf','manufacturer',
                     'Direct terminal or paired grip','Confirm approved 550396 exact lot')
            push(label,term+' maximum',14.,'in lbf','manufacturer',
                     'Direct terminal or paired grip','Calibrated driver. Alternate grip screws')
    push('W90001','Full 12/3 stock before end trims',sum(jacket)+q.length+2*HUSK,
         'mm','unity-lay estimate','One cord only',
         'Replace window by 654.39 / measured core-to-jacket lay factor before cutting')
    push('W90001','Green free insulated length',q.length,'mm','finished arc',
         'Between QF jacket strip lines','Do not sever or nick. Keep insulation except at contact')
    push('W90001','Contact centre',window(),'mm','finished arc',
         'Along uncut green from incoming jacket edge','LIAC4-22-C approval for Class K open')
    push('W90001','Contact strip window',MID_WIDTH,'mm','trial',
         'Centred on contact','Insulation faces outside lay-in shoe. Sleeve transition after inspection')
    for net,n in [('L',1),('N',3)]:
        pieces=[feed(net),drop(net)]
        for j,a in enumerate(pieces):
            name='QF90001.'+str(n+j)
            push(name,'Core trim '+net,a.length,'mm','finished arc',
                 ('Incoming' if not j else 'Outgoing')+' jacket edge to terminal tip',
                 'Includes insertion. No PE cut')
            push(name,'Insulation strip',LAND,'mm','trial',
                 'Tip at pole entry','Confirm ABB 12 AWG acceptance for class and exact strip')
            push(name,'Terminal torque',17.7,'in lbf','manufacturer',
                 'Pole screw','PZ2 · verify rating for exact device and conductor')
        push('QF90001','Middle scrap '+net,q.length-sum(a.length for a in pieces),
             'mm','derived','Within opened jacket','Do not trim either PE end in the box')
    a=free()
    assert abs(a.length-folded().length)<1.e-4
    push('PE90001','Separate 12 AWG green/yellow',a.length,'mm','finished arc',
         'Frame clamp tip through ring barrel','Grade and dynamic acceptance open')
    push('PE90001','Ring end strip',LUG_STRIP,'mm','conditional manufacturer',
         'TE 33457','49935 12–10 once. 6.35–7.14 per 408-1542 U. Gauge 65/30')
    push('INV90001.FG','Frame clamp strip',SLEEVE,'mm','trial',
         'OEM side','Confirm direct Cu clamping and torque at actual FG')
    return out

if __name__=='__main__':
    cols='Ref Feature Value Unit Basis Datum Control State'
    schedule(HERE/'AcStock.csv',cols,marks(),'--write' in sys.argv)
    print('One cord and separate PE frame lead. All dimensions on HOLD.')
