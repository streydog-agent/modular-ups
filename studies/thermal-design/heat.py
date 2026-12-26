"""Component-by-component delivered power and uncertain hot spots."""
from pathlib import Path
from math import sqrt, exp
from itertools import product
from scipy.optimize import brentq
from run import ROOT,STUDIES,save,read

D=Path(__file__).parent


def station(v,i,worn,off=False,head_V=48.):
    # Worn and clean are simultaneous illustrative assemblies, not a statistical model.
    arm=8.732
    before=.00676+.006+.00206+(.04 if worn else .008)
    raw=(v-i*before+sqrt((v-i*before)**2-4*before*arm))/2
    post=i+arm/raw
    def sinks(out):
        q=out/i
        pp=q*(1-q)*52.5/5.44
        i2=i*i+pp**2/12
        pk=i+pp/2
        b2=out*out+1.2**2
        return dict(aux=arm,clip_pair=(.01 if worn else .002)*post**2,
            wire=.00676*post**2,F101=.006*post**2,J101_pair=(.010 if worn else .002)*post**2,
            K8101_pair=(.020 if worn else .004)*post**2,R8400=.00206*post**2,
            Q401_Q402=.0128*i*i,R401=.00105*i*i,K402=(.010 if worn else .002)*i*i,
            input_FETs=.01012*i2,R501=.005065*i2,copper=.006*i2,
            coil=.02431*(i*i+3*pp*pp/12)+3.8,
            Q502_Q503=.0064*i2+1e5*(.5*52.5*pk*60e-9+52.5*(2*335e-9+548e-9)+1.1*pk*345.6e-9),
            D503=.475*out+.006*q*i2+1.4,D504=.475*out+.006*b2+1.4,
            C502=.214,MLCCs=.06,damper=.364,R502=.00206*b2,
            K501=(.100 if worn else .010)*b2,F501_F1101=.046*b2,
            J104_links=.020*b2)
    def net(out):
        return head_V*out+sum(sinks(out).values())-v*post
    out=brentq(net,0,i)
    watts=sinks(out)
    assert abs(sum(watts.values())+head_V*out-v*post)<1e-7
    if off:
        return 0,0,{k:(2.5 if k=='aux' else 0) for k in watts}
    return post,out,watts


def thermal_R(cfm,h):
    capacity=cfm*.00047194745*1.165*1006
    area=14*(.0036+.018)*.092
    if not cfm:
        return 1/(.25+.02947*9)
    return 1/(capacity*(1-exp(-.9*h*area/capacity))+1/2.2)


def study():
    mounting=next(r for r in read(STUDIES/'reservoir-ripple/Mounting.csv')
                  if r['L_nH']=='20' and r['series_mohm']=='12')
    assert float(mounting['polymer_W'])<=.214 and float(mounting['strip_W'])<=.364
    assert abs(thermal_R(5,55)-.6496542)<1e-6
    parts=[]
    for v,i,worn in product((10.4,12,18,24,28,31.5),(5,8,10,11.364,12),(False,True)):
        post,out,w=station(v,i,worn)
        parts.append(dict(post_V=v,boost_A=i,worn=worn,post_A=post,delivery_W=48*out,
                      net_eta=48*out/(v*post),margin_240_W=48*out-240,heat_W=sum(w.values()),**w))
    save(D/'Heat_W.csv',parts)
    sensors=[]
    for cfm,h in [(0,0),(3,40),(5,55),(6,60),(7,70),(9,90)]:
        for inlet,worn,off,broken in product((30,40),(False,True),(False,True),(False,True)):
            _,_,w=station(24,11.364,worn,off)
            seam=.001 if worn else .0002
            # Off station can still carry full through current. Two force poles.
            through=2*64**2*seam
            power=sum(w.values())+through
            res=thermal_R(cfm,h)
            # +5 K intake recirculation screen from adjacent active neighbours.
            body=inlet+5+power*res
            local=dict(seam=body+through/2*8,can=body+50*w['C502'],brake=body+15*.85,
                       FET=body+2.0*w['Q502_Q503'],coil=body+4*w['coil'],
                       relay=body+3*(w['K501']+1.33),diode=body+3*max(w['D503'],w['D504']),
                       clips=body+15*w['clip_pair']/2,boost_shunt=body+25*w['R501'],
                       damper=body+25*w['damper'],ceramics=body+80*w['MLCCs'],
                       post_shunt=body+25*w['R8400'],branch_shunt=body+25*w['R502'])
            targets=dict(seam=80,can=105,brake=100,FET=125,coil=100,relay=70,diode=125,
                    clips=70,boost_shunt=100,damper=100,ceramics=100,post_shunt=100,branch_shunt=100)
            rejects=[k for k in local if local[k]+3>targets[k]]
            if cfm<5 or res>.65: rejects.append('flow')
            if body>60 or power*res>30: rejects.append('case')
            if broken: rejects.append('sensor')
            sensors.append(dict(cfm=cfm,h=h,inlet_C=inlet,worn=worn,pwm_off=off,
                        broken_sensor=broken,seam_pair_W=through,heat_W=power,R_K_W=res,
                        case_C=body,**local,exclude=' '.join(rejects) or 'qualification'))
    assert all('flow' in r['exclude'] for r in sensors if r['cfm']<5)
    save(D/'Hotspots_C.csv',sensors)
    bridges=[]
    for v,worn in product((10.4,12,18,24,28,31.5),(False,True)):
        # Stop at the first crossing, before unphysical high-current folds.
        high=next((i for i in range(6,41) if 48*station(v,i,worn)[1]>=240),None)
        if high is not None:
            target=brentq(lambda i:48*station(v,i,worn)[1]-240,high-1,high)
            post,out,w=station(v,target,worn)
        else:
            target=post=0
        bridges.append(dict(post_V=v,worn=worn,at_88pct_A=240/(.88*v),
               solved_boost_A=target or "no crossing",aux_A=post-target if target else "",total_A=post or "",
               room_to_nominal_command_A=11.665-target if target else "",
               room_to_240_at_11p665_W=48*station(v,11.665,worn)[1]-240))
    save(D/'Goal.csv',bridges)
