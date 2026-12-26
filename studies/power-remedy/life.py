"""Bounds for health monitoring and independent diversion without discharge credits."""
from spectrum import T, D, np, save, read
from faults import COUT
from math import sqrt
from itertools import product
R=591/30.9
L=81.6
Q=32**2
def thresholds(ratio,offset=.007):
    return ((1+R*(1-ratio))*(2.5*.999-offset)-.1,
            (1+R*(1+ratio))*(2.5*1.001+offset+.005)+.1)
def minimum(late,time,edge,I=27):
    # C²[(52.5-E)²-D²] - C[2DIt + LI² + CxV²] - (It)² >= 0, uF.
    a=(52.5-edge)**2-late**2
    b=2*late*I*time+L*I*I+Q
    if a<=0:return None
    c=(b+sqrt(b*b+4*a*(I*time)**2))/(2*a)
    assert abs(sqrt((late+I*time/c)**2+(L*I**2+Q)/c)+edge-52.5)<1e-8
    return c
def crest(c,late,time,edge):
    a=time**2/c+L;b=2*time*late;d=Q+c*(late**2-(52.5-edge)**2)
    if d>=0:return 0.
    return (sqrt(b*b-4*a*d)-b)/(2*a)
def calculate():
    rows=[];pickup=[]
    models={r['test']:float(r['peak_V']) for r in read(D/'Envelope.csv') if r['head_V']=='48.02'}
    # Installed ratio target, opposing 0.1% nameplates, additional 75 K and 100 K at 10 ppm/K.
    for ratio in [.0005,1.001/.999-1,1.00175/.99825-1,1.002/.998-1,.005]:
        early,late=thresholds(ratio)
        for time,edge in product((2,5),(.5,.65,.9,1.5)):
            c=minimum(late,time,edge)
            critical=None if c is None else c+120*1.56
            rows.append(dict(ratio_pct=ratio*100,early_V=early,late_V=late,delay_us=time,edge_V=edge,
                min_after_break_uF=c if c else 'none',each_of_seven_uF=c/7 if c else 'none',
                prebreak_aggregate_uF=critical if c else 'none',min_sorted_if_30pct_life_uF=c/(.7*7) if c else 'none',
                at470p4uF_peak_A=crest(470.4,late,time,edge),at672uF_peak_A=crest(672,late,time,edge)))
        for test,normal in models.items():
            if test not in ['open','open_100','aged','minus25','minus55','aged_cold','long']:continue
            c=470.4 if test.startswith('aged') else 672.
            # Earliest pickup must strictly exceed the modeled normal envelope plus unallocated errors.
            bottom=2.5*(1+((normal+.1)/(2.5*.999-.007)-1)/(1-ratio))
            rest=sqrt((52.5-.65)**2-(L*27**2+Q)/c)-27*2/c
            top=2.5*(1+((rest-.1)/(2.5*1.001+.007+.005)-1)/(1+ratio))
            pickup.append(dict(test=test,ratio_pct=ratio*100,c_uF=c,normal_V=normal,early_margin_V=early-normal,
                min_T_V=bottom,max_T_V=top,interval_V=top-bottom,trial_inside=int(bottom<T<=top)))
    save(D/'Health.csv',rows);save(D/'Pickup.csv',pickup)
    # one-barrier pickup pulse. Worst stored energy, 100 us full feed, all dumped.
    out=[]
    for feed,ohm in product((2,100,1000),(1.605,3.18)):
        for c in (470.4,672.,COUT):
            _,late=thresholds(.0005)
            end=late+2*27/c
            need=(L*27**2+Q-c*((52.5-.65)**2-end**2))*.0005
            total=.5*COUT*1e-6*52.5**2+.5*(L*27**2+Q)*1e-6+32*27*feed*1e-6
            out.append(dict(feed_us=feed,ohm_hot=ohm,c_uF=c,excess_mJ_if_cut2=max(0,need),
                min_sink_A=48/ohm,sink_margin_A=48/ohm-27,deadline_if_27A_us=c*(52.5-.65-late)/27,
                all_dump_J=total,split_hot_J=total*.525,one_remaining_J=total,
                max_per_3R_initial_W=52.5**2/(3*.95),min_average_W_if_every_10s=total/10))
    save(D/'Diversion.csv',out)
    rows=[]
    for top,bottom,bias,step in product([99.,100.,101.],[1890,1912.621359,1930],[2,20],[5,50]):
        # Final RC equalization is zero if both arm time constants match.
        gain=(1+R)*top/(top+bottom)
        transient=step*abs(1-gain)
        bias_err=591e3*bias*1e-9
        rows.append(dict(top_pF=top,bottom_pF=bottom,bias_nA=bias,step_V=step,
            pole_us=(591*30.9/(591+30.9))*(top+bottom)*.001,
            transient_mV=1000*transient,bias_mV=1000*bias_err,remaining_mV=100-1000*(transient+bias_err)))
    save(D/'Divider.csv',rows)
if __name__=='__main__':calculate()
