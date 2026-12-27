"""Independent channel and truth-table audit using actual package numbers.

This treats energized proof comparators as correctly reporting their inputs
except for the named injected defect. It cannot establish their accuracy.
"""
from itertools import product
from collections import Counter


def unpack(rows):
    nets={}
    for r in rows:
        for n,token in enumerate(r['Pin_order'].split(),1):
            number,_,signal=token.rpartition('=')
            key=r['Ref']+'.'+(number or str(n))
            assert key not in nets
            nets[key]=signal.split('/')[-1]
    return nets


def inspect(rows):
    n=unpack(rows)
    def pins(ref,names):
        for i,net in enumerate(names.split(),1):
            assert n[f'{ref}.{i}']==net,(ref,i,net)
    pins('U91001','VIN_PRI EN_Q_N PRI_RET HEAD_RET_SHARED HEAD_RET_SHARED NC RUN12 RUN12')
    pins('U91101','HOT_SENSE START_P HOT_UV HOT_OV START_N HOT_TIME HOT_PWR HOT_PG COLD_IN HOT_GATE')
    pins('Q91109','HOT_GATE HOT_SENSE COLD_IN')
    pins('Q91209','R_LIMIT RUN_DS RUN_IN')
    pins('R2501','RUN_SW AUX_KP RUN_DS AUX_KN')
    pins('F2501','BUS48_HEAD RUN_F')
    assert [n['K2501.'+k] for k in '11 14 21 22 A1 A2 12 24'.split()]==[
        'RUN_F','RUN_SW','MIRROR_HI','RUN_OPEN','RUN12','COIL_N','NC','NC']
    pins('U91373','C_RAW5 START_N C_LIVE OPEN_P OPEN_N C_LOCK C_RAW5 START_N '
        'HEAD_RET_SHARED SYS5 LOCK_COLD N_PROOF COLD_OPEN COLD_READY HEAD_RET_SHARED SYS5')
    pins('U91370','PULSE_I C_INADC START_N C_RAW5 C_ZERO NO_PILOT CPG HOT_PG C_ON '
        'CBA CBB C_LIVE C_LOCK C_Q CPOFF CNOFF SHOT_P SHOT_N FIRE BOOST C_KEEP CNV_REQ NC C_POR START_N')
    pins('U91480','BUS_X8 ADC_DV HEAD_RET_SHARED SYS5 RAMP R_SAFE COLD_READY TRAIN_CMD '
        'CLK_OK REQ_OK FRESH LOCK_COLD WINDOW OPEN_TRUE R_ON RBA K_CMD ARM_EDGE CUT_CMD R_KEEP BY_CMD CONFIRM NC R_VALID_INT HEAD_RET_SHARED')
    pins('U91362','C_ALLOW C_START FIRE C_RAW5 C_Q NO_C START_N NC C_SHUNT C_RAW5 BOOST C_Q C_ALLOW C_RAW5 START_N')
    pins('U91463','ARM_CLEAR PRE_OK ARM_EDGE SYS5 R_ARM NC HEAD_RET_SHARED NC LOCK_COLD SYS5 CUT_EDGE SYS5 R_POR SYS5 HEAD_RET_SHARED')
    pins('U91468','VALID_CLR SYS5 CONFIRM SYS5 R_VALID_INT NC HEAD_RET_SHARED NOT_SEEN NC SYS5 R_DRIVE SYS5 R_POR SYS5 HEAD_RET_SHARED')
    pins('R91488','DELTA ADC_DV')
    pins('R91489','RUN_VALID HEAD_RET_SHARED')
    assert [n[f'U91470.{i}'] for i in (3,4,5,6)]==['R_VALID_INT','VALID_N','VALID_N','RUN_VALID']
    pins('R91199','C_Q C_PAIR')
    pins('R91299','R_DRIVE R_PAIR')
    pins('R2504','EN_Q_N EN_DRIVE_N')
    pins('Q91120','START_N START_P DEPL')
    pins('R91121','DEPL START_N')
    pins('D91118','COLD_IN LDO_AN LDO_AN')
    for family,x,branch in (('C',91300,91100),('R',91400,91200)):
        for polarity,j,mid in (('P',0,'PLUS_SS'),('N',20,'MINUS_SS'),('B',40,None)):
            driver=x+j
            k=family+polarity
            source=family+mid if mid else 'VIN_PRI'
            assert n[f'U{driver}.9']==n[f'U{driver}.14']==source
            assert n[f'U{driver}.16']==k+'D'
            assert n[f'U{driver}.1']==family+('_PAIR' if mid else '_SHUNT')
            assert n[f'U{driver}.6']==k+'A' and n[f'U{driver}.7']==k+'B'
            pins('C'+str(driver+1),k+'17 '+k+'5')
            pins('C'+str(driver+2),k+'5 '+source)
            for q in ({0:(1,2),20:(3,4),40:(6,)})[j]:
                name='Q'+str(branch+q)
                gate=n[name+'.4']
                assert n[name+'.1']==n[name+'.2']==n[name+'.3']==source
                pull=branch+{1:10,2:13,3:11,4:14,6:9}[q]
                pins(f'R{pull}',gate+' '+source)
                r=driver+3+(q in (2,4))
                pins(f'R{r}',k+'D '+gate)
                if not mid:
                    assert n[name+'.5']==family+'_PRE'
                    continue
                leg=int(q in (2,4))
                diode=driver+leg
                anode=n[f'D{diode}.1']
                assert n[f'D{diode}.3']==n[f'D{diode}.2']==n[name+'.5']
                pins(f'R{driver+8+leg*4}',anode+' '+n[f'U{driver}.{12-leg}'])
    return n


def logic(rows):
    # Read the actual SN74 pin map and evaluate only combinational sections.
    # Explicit FF outputs model one sampling instant, not a propagation proof.
    n=inspect(rows)
    two=((1,2,3),(4,5,6),(9,10,8),(12,13,11))
    gates={'08':(two,all),'32':(two,any),
           '21':(((1,2,4,5,6),(9,10,12,13,8)),all),
           '02':(((2,3,1),(5,6,4),(8,9,10),(11,12,13)),lambda v:not any(v)),
           '14':(((1,2),(3,4),(5,6),(9,8),(11,10),(13,12)),lambda v:not any(v))}
    expressions={}
    for row in rows:
        if row['MPN'].startswith('SN74HCS'):
            family=row['MPN'][7:9]
            if family=='74':
                continue
            for *inputs,out in gates[family][0]:
                dest=n[row['Ref']+'.'+str(out)]
                if dest!='NC':
                    assert dest not in expressions
                    expressions[dest]=gates[family][1],[n[row['Ref']+'.'+str(i)] for i in inputs]
    def evaluate(bit,values):
        if bit in values:
            return values[bit]
        fn,args=expressions[bit]
        return fn(evaluate(arg,values) for arg in args)
    result=[]
    cold='CPA CPB CNA CNB C_PAIR C_SHUNT CBB C_KEEP C_POR HOT_PG CPG C_ZERO C_LOCK'.split()
    count=Counter()
    for state in product((False,True),repeat=len(cold)):
        values=dict(zip(cold,state))
        p=evaluate('OPEN_P',values)
        m=evaluate('OPEN_N',values)
        assert (p and m)==(not any(state[:6]) and all(state[6:]))
        if p or m:
            assert not evaluate('C_ALLOW',dict(values,NO_C=True,C_EARLY=True))
        count[(int(p),int(m))]+=1
    for (p,m),cases in sorted(count.items()):
        result.append(dict(phase='live cold proof',a=p,b=m,combinations=cases,
             accepted=cases if p and m else 0,criterion='P and N required'))
    bits='R_ARM WINDOW STEP_TIME COLD_OPEN N_PROOF LOCK_COLD RBA RBB'.split()
    # R_VALID_INT is clear until a separate successful loaded observation.
    for valid in (False,True):
        count=Counter()
        for state in product((False,True),repeat=len(bits)):
            v=dict(zip(bits,state),R_VALID_INT=valid)
            gate=evaluate('R_DRIVE',v)
            bypass=v['RBA'] and not v['RBB']
            correct=(v['R_ARM'] and (v['WINDOW'] or valid) and (v['STEP_TIME'] or bypass)
                     and ((v['COLD_OPEN'] and v['N_PROOF']) or valid) and v['LOCK_COLD'])
            assert gate==correct
            count[(int(v['LOCK_COLD']),int(gate))]+=1
        for (lock,gate),cases in sorted(count.items()):
            result.append(dict(phase='post valid' if valid else 'before valid',a=lock,b=gate,
                combinations=cases,accepted=cases if gate else 0,criterion='LOCK_COLD and run drive'))
    for target,requirements in (
            ('PRE_OK','RPA- RPB- RNA- RNB- RBA RBB COLD_READY COLD_OPEN- N_PROOF- FEED_N-'),
            ('PATH_OK','RPA RPB RNA RNB RBA RBB- FINE R_PAIR'),
            ('R_SAFE','R_POR CLK_OK REQ_OK R_KEEP RPG SW_SAFE DIAG_OK'),
            ('C_LIVE','CPA CPB CNA CNB CBB- CBA C_POR HOT_PG CPG C_KEEP C_Q C_SHUNT CNV_REQ'),
            ('R_SHUNT','R_PAIR COARSE BY_CMD PROVEN')):
        req={a.rstrip('-'):not a.endswith('-') for a in requirements.split()}
        count=0
        for args in product((False,True),repeat=len(req)):
            v=dict(zip(req,args))
            ok=evaluate(target,v)
            assert ok==(v==req),(target,v)
            count+=int(ok)
        result.append(dict(phase=target,a='-',b='-',combinations=2**len(req),
                   accepted=count,criterion=requirements))
    return result


def drain_cases():
    rows=[]
    poles=(91101,91103,91201,91203)
    for ref in (n+j for n in poles for j in (0,1)):
        for state in product((0,1),repeat=4):
            i=(ref-91101)//100*2+(ref%100-1)//2
            # One stuck-on device lets current in one direction through its
            # partner's body diode. Loss of an inactive contact is hazardous
            # even if the other pole is not connected.
            opposed=bool(state[i^2])
            local=bool(state[i])
            simple=state in ((0,0,0,0),(1,1,0,0),(0,0,1,1))
            response=('reject state' if not simple else 'test at next opening' if local
                      else 'refuse entry or trip on low anode')
            rows.append(dict(short='Q'+str(ref),poles=''.join(map(str,state)),
                short_pole_requested=int(local),opposite_source_same_pole=int(opposed),
                harmful_link_if_undetected=int(opposed),
                diode_direction='input to primary' if ref%2 else 'primary to input',
                response=response))
    assert len(rows)==128
    return rows
