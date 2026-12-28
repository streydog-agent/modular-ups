"""Cross-check the actual B4 shadow format and B5 recipient state machines."""
import sys
import subprocess
from pathlib import Path
import numpy as np
from model import HERE, TRIAL, replace

sys.path.insert(0,str(HERE.parent/'startup'))
import run as b4

def packets(d,transfer):
    for k,q in enumerate(d['q']):
        n=k+1
        origin=2 if n<transfer else 0
        voltage=d['vl' if origin else 'vb'][k]
        current=d['isum'][k]
        load=d['io'][k]
        if transfer-8<=n<transfer:
            frame=b4.observation(n,round(d['vb'][k]*1000),round(current*1000),round(load*1000))
            assert b4.check_shadow(frame,n,round(voltage*1000),196)
            assert not b4.check_shadow(frame,n+1,round(voltage*1000),196)
            assert not b4.check_shadow(frame,n,round(voltage*1000),197)
            assert not b4.check_shadow(frame,n,round(voltage*1000)+350,196)
        fields=b4.packet(n,origin,voltage,current,load,[int(i) for i in q])
        # Same wire format, different cold-prescribed transfer and ceiling.
        ready=fields[77:101]
        assert int.from_bytes(ready[16:18],'little')==600
        ready=ready[:16]+(540).to_bytes(2,'little')+ready[18:20]
        yield (bytes([n==transfer-1])+fields[1:77]+
               b''.join(b4.wire.encode(b4.wire.READY+i,ready) for i in (1,2))+fields[125:])

def run_recipients(d,tmp):
    # Original receiver under its original +16 restriction until pickup.
    # The second build is a test-only patch, never the as-drawn product.
    tmp=Path(tmp)
    b4.wire.headers(tmp)
    net=HERE.parent/'network'
    compiler=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',tmp,'-I',net,
              '-fsanitize=undefined','-fno-sanitize-recover']
    reader=(HERE.parent/'startup/review.c').read_text()
    assert 'ceiling[j]=600;' in reader
    # Even plausible observations, repeated start attempts and normal
    # rollover cannot revive a denied session. A cold reset is external.
    check='assert(state[1].pending[1]==160);'
    assert check in reader
    reader=reader.replace(check,check+'''
    for (unsigned i=0;i<3;i++) {
        assert(!stop(state+i));
        for (unsigned again=0;again<8;again++) {
            assert(!observe(state+i,handoff->sample,24,91));
            assert(!compare(state+i,1358));
            assert(!rollover(state+i,128,0,false));
            assert(state[i].phase==STOPPED && state[i].pending[i]==0);
        }
    }''')
    (tmp/'reader.c').write_text(reader.replace('ceiling[j]=600;', 'ceiling[j]=540;'))
    stream=list(packets(d,2000))
    assert len(stream)>11498
    for label,num in (('baseline',11498),('trial',len(stream))):
        src=(net/'round.c').read_text()
        if label=='trial':
            # A known appointment stands in for independent latched load consent.
            # Re-evaluate worst decoder and grant age against the new PWM frame.
            assert src.count('r->prior[i]+STEP')==src.count('now+10>slot+137')==1
            src=src.replace('r->prior[i]+STEP',
                    'r->prior[i]+(r->n==3 && !r->origin && r->epoch>11498 ? 300u:STEP)')
            src=src.replace('now+10>slot+137','now+50>slot+177')
        (tmp/'recipient.c').write_text(src)
        subprocess.run([*compiler,tmp/'reader.c',tmp/'recipient.c','-o',tmp/'receipt'],check=True,cwd=tmp)
        result=subprocess.run([tmp/'receipt'],input=b''.join(stream[:num]),check=True,cwd=tmp,capture_output=True)
        assert f'{num} successive'.encode() in result.stdout
    qdiff=np.diff(d['q'],axis=0)
    assert max(qdiff[:11497].flat)<=16 and 16<max(qdiff[11497:].flat)<=300
    assert np.max(d['q'])<=540

def flight(engine,tmp):
    # B4 10998 periods, with another 500 before pickup to let the upper
    # capacitance settle. Then apply real, unannounced 450 W input demand.
    c=replace(TRIAL,vstart=26.73-.75,pilot=1,event=1999*1500,duration=11900*1500)
    d=engine.run(c,150)
    assert len(d['us'])==11900 and d['pair'][-1]==8 and d['latch'][-1]<0
    assert np.max(abs(d['q'][1986:2000]-d['q'][1999]))==0
    assert np.max(abs(d['integral'][1986:2000]-d['integral'][1999]))==0
    assert not np.any(d['q'][:2000,::2])
    # Require 100+ ms within the 100 mV endpoint match window before bypass.
    assert max(abs(d['v'][5674:5742]-d['pre'][5674:5742]))<.1
    run_recipients(d,tmp)
    def record(k):
        i=k-1
        return dict(epoch=k,t_ms=d['us'][i]*.001,s01=d['q'][i,0],s02=d['q'][i,1],s03=d['q'][i,2],
                    pilot_V=d['vl'][i],bank_V=d['vb'][i],SUM_A=d['isum'][i],LOAD_A=d['io'][i],
                    pairs=d['pair'][i],integral_W=d['integral'][i],dock_pre_V=d['pre'][i],
                    supply_V=d['v'][i],NTS_V=d['pin'][i] if k>5742 else '')
    idx=[1,2,5,10,100,200,500,1000,1500,1987,1988,1991,*range(1992,2002),
         2226,2600,2951,3450,3646,3675,5675,5742,5766,5958,8700,9000,
         11498,*range(11499,11514),11600,11800,11900]
    return [record(k) for k in idx],d

def denied(engine):
    from model import UPPER
    c=replace(TRIAL,vstart=26.73-.75,pilot=1,event=1999*1500,duration=3020000)
    upper=replace(c,cap=UPPER.cap,rb=UPPER.rb)
    for name,q,good in [('missing',replace(c,bad=4),False),('offset',replace(c,offset=.10),False),
                       ('pilot lost',replace(c,fail=2),False),
                       ('upper C',upper,True),('upper original time',replace(upper,event=1499*1500),True)]:
        d=engine.run(q,150)
        j=q.event//1500
        held=d['latch'][-1]>=0
        assert held!=good
        if held:
            assert d['off'][-1]==7 and not np.any(d['q'][-8:])
        else:
            assert d['pair'][j]==8 and d['q'][j-1,1]==d['q'][j,1]
        yield dict(case=name,C_mF=q.cap/1000.,transfer=j+1,pairs=d['pair'][j],
                   pilot_before=d['q'][j-1,1],bank_V=d['vb'][j],pilot_V=d['vl'][j],
                   denial_us=(d['latch'][-1]-q.event if held else ''),
                   off_mask=d['off'][-1],final_tick=max(d['q'][-1]))
