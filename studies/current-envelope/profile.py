"""Offline synthetic profiles, independent integer reference vs core C11 receiver."""
from pathlib import Path
import math
import json
from tempfile import TemporaryDirectory
import subprocess
from itertools import product
from run import ROOT, emit, save
from jsonschema import Draft202012Validator

D=Path(__file__).parent
SRC=ROOT/'engineering/controls'
PATHS=('post','boost','branch')
FIELDS=('mean','rms','peak','ripple','above')
BASE=dict(serial=21,pack_id=3,profile_id=7,board_id=2,firmware=3,calibration=4,
          revision=2,age_us=950,valid_us=2000,min_mV=10400,max_mV=31500,
          soc_pct=75,ambient_C=30,battery_C=32,qualified_mA=15500,programmed_mA=0,
          characterized_mA=14900,bms_mA=14000,low_mV=24000,high_mV=24500,
          floor_mV=19500,margin_mV=300,impedance_mohm=150,
          sense_low_mA=1000,sense_high_mA=1150,wire_mA=15000,thermal_mA=14100,
          converter_mA=12100,reach_mA=11900,aux_mA=800,tracking_mA=100,
          branch_hot_mA=7700,branch_floor_mV=46000,efficiency_permille=945,
          schema='discharge/v1',policy='USE_QUALIFIED',evidence='synthetic',isolated=False,
          fresh=True,verified=True,revoked=False,ground='isolated',recovery='cold',
          mean_window_ms=1000,rms_window_ms=100,crest_bandwidth_kHz=5000,
          raw_record='example-unmeasured')
for p,values in zip(PATHS,[(15000,14500,19900,600,1100),(12500,12000,15000,900,1500),
                            (7500,7400,11400,1100,2300)]):
    BASE.update({p+'_'+k+'_mA':v for k,v in zip(FIELDS,values)})


def schema():
    props={}
    for k,v in BASE.items():
        if type(v)==int:
            props[k]={'type':'integer','minimum':-40 if k.endswith('_C') else 0,
                      'maximum':100 if k=='soc_pct' else 65535}
        else:
            props[k]={'type':'boolean'} if type(v)==bool else {'const':v}
    props['policy']={'enum':['USE_QUALIFIED','USER_LIMIT']}
    props['evidence']={'enum':['synthetic','unmeasured']}
    props['raw_record']={'type':'string','minLength':1}
    return {'$schema':'https://json-schema.org/draft/2020-12/schema','type':'object',
            'additionalProperties':False,'required':list(props),'properties':props}


def reference(p):
    zero=(0,0,0,0,0)
    if (not p['verified'] or not p['fresh'] or p['revoked'] or p['age_us']>=p['valid_us']
        or p['evidence']=='unmeasured' or not p['revision'] or not p['calibration']
        or p['policy']=='USE_QUALIFIED' and p['programmed_mA']):
        return zero,'invalid'
    if p['policy']=='USER_LIMIT' and not p['programmed_mA']:
        return (0,0,0,0,int(p['isolated'] and not p['sense_high_mA'])),'isolation_only'
    sag=p['low_mV']-max(p['floor_mV'],p['min_mV'])-p['margin_mV']
    if sag<0 or p['isolated'] or not p['impedance_mohm']:
        return zero,'sag_or_missing'
    pack={'pack':p['qualified_mA'],'characterized':p['characterized_mA'],'BMS':p['bms_mA'],
          'sag':p['sense_low_mA']+sag*1000//p['impedance_mohm']}
    def limit(name):
        mean,rms,pk,ac,above=[p[name+'_'+k+'_mA'] for k in FIELDS]
        choices={name+'_mean':mean,name+'_rms':math.isqrt(max(0,rms*rms-ac*ac)),
                 name+'_crest':max(pk-above,0)}
        return min(choices.values()),min(choices,key=choices.get)
    post,a=limit('post')
    boost,b=limit('boost')
    branch,c=limit('branch')
    high=p['efficiency_permille']*p['high_mV']
    branch_current=min(branch,p['branch_hot_mA'])
    out=branch_current*p['branch_floor_mV']*1000//high
    aux=p['aux_mA']
    physical={a:post,b:boost+aux,c if branch_current==branch else 'branch_hot':out+aux,
              'wire':p['wire_mA'],'thermal':p['thermal_mA'],'converter':p['converter_mA']+aux}
    governing=pack|physical
    if p['policy']=='USER_LIMIT': governing['user']=p['programmed_mA']
    cap=min(governing.values())
    reason=min(governing,key=governing.get)
    command=max(0,cap-aux-p['tracking_mA']) if cap>=p['sense_high_mA'] else 0
    if p['reach_mA']<command:
        command,reason=p['reach_mA'],'reach'
    return (min(pack.values()),min(physical.values()),cap,command,0),reason


def harness(p):
    # Only validated unsigned integers and enum constants enter the host fixture.
    rating=','.join('{'+','.join(str(p[name+'_'+k+'_mA']) for k in FIELDS[:3])+'}' for name in PATHS)
    waves=','.join('{%d,%d,true}'%(p[s+'_ripple_mA'],p[s+'_above_mA']) for s in PATHS)
    def ints(keys): return ','.join(str(int(p[k])) for k in keys.split())
    n=ints('serial calibration firmware min_mV max_mV qualified_mA')+',0,'+ints('pack_id profile_id')
    n+=",{" + str(p["board_id"]) + "," + rating + ",CURRENT_ONLY,0},"
    n+=f"{p['revision']},{p['policy']},{p['programmed_mA']}"
    e=ints('serial pack_id profile_id')+',1,1,'+ints('board_id revision age_us valid_us')+','
    e+=str(int(p['verified'] and p['evidence']=='synthetic'))+','
    e+=ints('fresh revoked isolated characterized_mA bms_mA low_mV high_mV sense_low_mA sense_high_mA floor_mV margin_mV impedance_mohm wire_mA thermal_mA converter_mA reach_mA aux_mA tracking_mA branch_hot_mA efficiency_permille branch_floor_mV')
    return 'probe((Node){'+n+'}, (Evidence){'+e+','+waves+',false,0,0});'


def study():
    validator=Draft202012Validator(schema())
    for f,v in [('schema',schema()),('Example',BASE)]:
        emit(D/(f+'.json'),json.dumps(v,indent=2)+'\n')
    samples=[('normal',BASE)]
    for k in ['qualified','characterized','bms','wire','thermal','converter','reach','branch_hot']:
        samples.append((k,BASE|{k+'_mA':3500}))
    for path, field in product(PATHS,FIELDS[:3]):
        samples.append((path+'_'+field,BASE|{path+'_'+field+'_mA':4000}))
    for k,v in [('sag',dict(floor_mV=23000)),('user',dict(policy='USER_LIMIT',programmed_mA=6000)),
                ('zero',dict(policy='USER_LIMIT')),('bad_policy',dict(programmed_mA=1)),
                ('isolate',dict(policy='USER_LIMIT',isolated=True,sense_low_mA=0,sense_high_mA=0)),
                ('expired',dict(age_us=BASE['valid_us'])),('revoked',dict(revoked=True)),
                ('missing',dict(evidence='unmeasured')),('no_impedance',dict(impedance_mohm=0)),
                ('no_cal',dict(calibration=0)),('excess_ac',dict(boost_ripple_mA=13000))]:
        samples.append((k,BASE|v))
    for mv in [10400,12000,18000,24000,28000,31500]:
        samples.append((str(mv)+'mV',BASE|dict(low_mV=mv,high_mV=mv,floor_mV=10400,
                   margin_mV=0,sense_low_mA=0,sense_high_mA=0)))
    source=['#include "monitor.h"','#include <stdio.h>',
        'static void probe(Node n,Evidence e){CurrentBudget b=budget(&n,&e);',
        'printf("%u %u %u %u %d\\n", b.battery_ma,b.system_ma,b.post_ma,b.command_ma,b.isolated);}',
        'int main(void){']
    for _,p in samples:
        validator.validate(p)
        source.append(harness(p))
    source.append('return 0;}')
    with TemporaryDirectory() as temp:
        exe=Path(temp)/'budget'
        subprocess.run(['cc','-std=c11','-Wall','-Werror','-I',str(SRC),str(SRC/'current.c'),
                        '-x','c','-','-o',str(exe)],input='\n'.join(source),text=True,check=True)
        results=subprocess.check_output([exe],text=True).splitlines()
    out=[]
    for (case,p),line in zip(samples,results,strict=True):
        answer,why=reference(p)
        assert tuple(map(int,line.split()))==answer,(case,line,answer)
        battery,sys,post,request,isolated=answer
        assert request==0 or request+1>p['reach_mA'] or request+1+p['aux_mA']+p['tracking_mA']>post
        out.append(dict(case=case,first=why,battery_mA=battery,installed_mA=sys,post_mA=post,
                        request_mA=request,isolated=isolated,eligible=False))
    for malformed in (BASE|{'serial':True},BASE|{'wire_mA':-1},BASE|{'wire_mA':.1},
                      {k:v for k,v in BASE.items() if k!='thermal_mA'}):
        assert not validator.is_valid(malformed)
    save(D/'Comparison.csv',out)
