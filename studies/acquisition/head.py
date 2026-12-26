"""Supervisor R0 read-only MCP3204 scan fixture. No bus or GPIO."""
import csv
from dataclasses import dataclass,replace
from host import ROOT

@dataclass(frozen=True)
class Sample:
    channel:int
    sequence:int
    clocks:int
    code:int
    time_ns:int
    reference_uv:int=3300000
    bias_uv:int=3300000
    valid:bool=True

def scan(seq,values):
    # CH0 mV, then mA. Use the 0.2, 0.2 and 5 mOhm shunt hypotheses.
    levels=[values[0]*1000/20.06]+[1650000+k*i for k,i in zip((10,10,250),values[1:])]
    return tuple(Sample(i,seq,24,round(v*4096/3300000),
                   500000*seq+(24*2560+2000)*(i+1)) for i,v in enumerate(levels))

def read(seq,frames,now):
    if len(frames)!=4:
        return None
    out=[]
    for i,x in enumerate(frames):
        if (x.channel!=i or x.sequence!=seq or x.clocks!=24 or x.valid is not True or
            type(x.code)!=int or not 0<x.code<4095 or not 0<=now-x.time_ns<500000 or
            not 3250000<=x.reference_uv<=3350000 or not 3250000<=x.bias_uv<=3350000 or
            abs(x.bias_uv-x.reference_uv)>500 or
            not seq*500000<=x.time_ns<(seq+1)*500000 or
            (i and not 61440<=x.time_ns-frames[i-1].time_ns<=70000)):
            return None
        uv=x.code*x.reference_uv/4096
        out.append(round(uv*.02006 if i==0 else (uv-x.bias_uv/2)/(10 if i!=3 else 250),3))
    v,src,load,aux=out
    if not 46000<=v<=50000 or not 0<=src<=54400 or not 0<=load<=64000 or not 0<=aux<=6000:
        return None
    return out

def test(lib,save):
    with (ROOT/'consolidation/controller/Pins.csv').open() as f:
        nets={int(x['pin']):x['net'] for x in csv.DictReader(f) if x['reference']=='U2103'}
    assert [nets[n] for n in (1,2,3,4,8,9,10,11,13)]==[
        'V_BUS','I_SRC','I_LOAD','I_AUX','SEL_N','DIN','DOUT','CLK','BUS_3V3']
    result=[]
    for k,values in enumerate([(47900,9300,8100,1200),(47920,9500,8250,1250)]):
        captures=scan(k,values)
        now=captures[-1].time_ns
        obs=read(k,captures,now)
        for j,(given,actual) in enumerate(zip(values,obs)):
            assert abs(given-actual)<(9,41,41,2)[j]
            x=captures[j]
            result.append(dict(frame=k,channel=j,complete_us=x.time_ns/1000,age_us=(now-x.time_ns)/1000,
                code=x.code,stimulus=given,nominal=actual,unit='mA' if j else 'mV',
                authorized_W=lib.authorized_w()))
            for change in (dict(code=0),dict(code=4095),dict(channel=(j+1)%4),dict(sequence=k-1),
                           dict(valid=False),dict(clocks=23),dict(reference_uv=0),dict(bias_uv=3200000),
                           dict(time_ns=now+1)):
                assert read(k,[*captures[:j],replace(x,**change),*captures[j+1:]],now) is None
        assert read(k,captures,captures[0].time_ns+500000) is None
    for bad in ((45000,1000,500,500),(47800,-200,0,0),(47900,55000,20000,1000)):
        assert read(0,scan(0,bad),300000) is None
    save('acquisition/Head.csv',result)
