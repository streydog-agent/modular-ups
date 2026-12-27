"""Precharge tail, SS bootstrap and handoff preparation. The PWM-off
forward path is a separate admission gate. No battery permission service.
"""
from itertools import product
from math import log
import numpy as np
from records import row
from energy import C_MAX, cases
from inputs import corner, bank, handoff

# The four 80 V GYC cans displace four 63 V ZS-A alternatives.
C_G = C_MAX-4.*(150.-56.)*1.56e-6


def leakage():
    # storage/sequence.py already charges 1/320.1k on HV_LOCAL.
    prior={float(q['post_V']):q for q in cases('storage/Leakage.csv') if q['case']=='budget'}
    for post in (24.,29.2,31.5):
        q=prior[post]
        network=float(q['head_network_mA'])+float(q['leg_network_mA'])
        network+=2.*post/(1950760.*.9998)*1.e3
        # 3 head x 2 Kelvin inputs plus U505 & U8210 x 2. U307/U8401
        # draw on the upstream side and enter the independent post budget.
        sensors=10.*.045+.010
        for label,pilot,heads,leak,can,spec,meas,error,boost in [
                ('prior_plus_sensing','P',.100,.0945,.656,3.45,89.,5.,14.),
                ('named_DCL','G',.100,.224,.656,3.75,92.,2.,24.),
                ('all_rated','G',2.213,.224,.656,3.75,92.,2.,24.),
                ('matched','G',.075,.100,.350,3.75,92.,2.,24.),
                ('slow_qualified','G',.075,.100,.350,3.45,89.,5.,14.),
                ('timing_ceiling','G',.075,.100,.350,3.75,92.,2.,24.),
                ('soft_limit','G',.075,.100,.350,3.75,92.,2.,14.),
                ('old_readback','G',.075,.100,.350,3.75,84.,10.,24.),
                ('feed_fault','G',.075,.100,.350,3.75,92.,2.,24.)]:
            count=network+sensors+6.*heads+4.*(leak+.010)+can
            if label=='feed_fault':
                count+=post*1e3/8446.
            burden=max(spec,count) if label in ('timing_ceiling','old_readback','soft_limit') else count
            c=C_G if pilot=='G' else C_MAX
            goal=meas-error
            vtail=23.3*burden
            rc=total=None
            if vtail<goal:
                rc=.1+23.3*c*log((post*1.e3-vtail)/(goal-vtail))
                total=rc+2.+.5*c*(48.4**2-(post-4.5)**2)/(boost-.040*48.4)
            assert meas+error<=20.9*4.5
            inside=total and total<20. and count<=spec and post<=29.2
            yield row(case=label,post_V=post,option=pilot,max_pilot_C_mF=c*1e3,
                      Rnet_mA=network,INA_and_U501_mA=sensors,LLS_each_mA=heads,
                      four_each_mA=leak,C502_mA=can,subtotal_mA=count,
                      target_total_mA=spec,unassigned_uA=1.e3*(spec-count),
                      analyzed_mA=burden,read_mV=meas,error_mV=error,true_goal_mV=goal,
                      residual_mV=vtail,dwell_end_s=rc or '',pilot_W=boost,total_s=total or '',
                      screen='timing_only' if inside else 'refuse')


def cold(model):
    rows,trace=[],[]
    for index,(key,v,c,amp,base,loss,kind,step) in enumerate([
            ('A',24.775,58752.,2.25,.80,.040,'nom',5.),
            ('A',24.775,58752.,2.25,.80,.040,'slow',5.),
            ('C',29.010,39000.,2.25,.80,.040,'fast',5.),
            ('C',29.010,39000.,2.25,.80,.005,'nom',5.),
            ('A',24.775,58752.,1.50,.80,.040,'slow',5.),
            ('A',24.775,58752.,2.25,.10,.040,'slow',5.),
            ('A',24.775,58752.,2.25,1.20,.040,'nom',5.),
            ('A',24.,58752.,2.25,.80,.040,'nom',5.),
            ('A',24.775,58752.,2.25,.80,.040,'nom',2.)]):
        p=bank(handoff(key*3,head_start=v-base,pack0=v,event_us=4.e6,
                       duration_us=2.3e6,h_us=step,soft_time=880.,
                       cap0=amp,line_bias=loss),c=c)
        p,d=corner(p,kind)
        if kind=='slow':
            p['soft_time']*=1.2
        name=f'cold{index:02}'
        times=['first_pulse_us','dwell_from_ms','after_dwell_V','end_V','peak_V',
               'min_post_V','peak_post_A','peak_phase_A','stage24_ms','ramp_W']
        data={k:'' for k in times}
        try:
            y,z=model.run(p,d,spacing=50.)
            assert z['max_res']<1e-5
            t=y['usec']
            w=y['bus']
            out=np.flatnonzero((w<48.20)|(w>48.40))
            start=min(len(w)-1,int(out[-1])+1)
            dwell=t[start]+120000.
            valid=(dwell<t[-1] and min(y['post0'])>=24. and max(w)<48.50
                   and max(y['peak0'])<15.)
            edge=np.flatnonzero(y['on0']>0.)
            active=(t>12000.)&(w<47.6)
            production=(y['bulk0']*y['local0'])[active]
            data=dict(first_pulse_us=t[edge[0]],dwell_from_ms=t[start]*.001,
                      after_dwell_V=w[min(len(w)-1,np.searchsorted(t,dwell))],
                      end_V=w[-1],peak_V=max(w),min_post_V=min(y['post0']),
                      peak_post_A=max(y['battery0']),peak_phase_A=max(y['peak0']),
                      stage24_ms=np.sum(production<24.)*.05,ramp_W=min(production))
            result='model_only' if valid else 'refuse'
            if index in (0,2):
                pick=np.unique(np.r_[np.arange(0,250,5),np.arange(300,len(w),1000),
                                     start,np.argmax(w)])
                for j in pick:
                    trace.append(row(case=name,t_ms=t[j]*.001,head_V=w[j],post_V=y['post0'][j],
                                     winding_peak_A=y['peak0'][j],boost_A=y['current0'][j],
                                     request_A=y['c0'][j],on_us=y['on0'][j],
                                     D503_W=y['bulk0'][j]*y['local0'][j],
                                     bus_W=y['source'][j]*w[j]))
        except ValueError as exc:
            if 'unbounded passive' not in str(exc) or base<1.:
                raise
            result='passive_unbounded'
        rows.append(row(case=name,pack=key,V0=v,C_mF=c*.001,prebias_deficit_V=base,
                        load_A=loss,pilot_limit_A=amp,corner=kind,h_us=step,
                        **data,screen=result))
    return rows,trace


def reports(model):
    a,b=cold(model)
    return {'Leakage.csv':list(leakage()),'Bootstrap.csv':a,'PilotTrace.csv':b}
