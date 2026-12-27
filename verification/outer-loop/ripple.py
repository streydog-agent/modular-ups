"""Analytic switching harmonics. No switching-edge, reverse recovery or EMI credit."""
from itertools import permutations, product
from math import pi
import numpy as np
from inputs import PROPOSED, PACKS
from inner import fixed
from records import row

# Spectrum to 5 MHz. Geometry supports alternatives, not a parallel mix.
OPTIONS = {
    'C551_only': (0., 1., 0.),
    'GYC1K560MCW1GS': (56.*.56,.048,2.80),
    'EEHAZC1K470B': (47.*.56,.072,1.36),
    'EEHAZS1J151B': (150.*.56, .030, 3.50),
    'EEHAZSJ181UB': (180.*.56, .030, 3.50),
    'EEHAZS1H221B': (220.*.56, .026, 3.70),
    'EEHAZSH271UB': (270.*.56, .026, 3.70),
    'EEUFS1H331': (330.*.60, .046, 1.89),
}
SW = 100000.


def segment(s, origin, span, value, slope, period):
    e = np.exp(-s*span)
    return np.exp(-s*origin)*(value*(1.-e)/s+slope*(1.-e*(1.+s*span))/(s*s))/period


def coefficients(s, period, vl, vh, ind, w):
    up, down = vl/ind, (vl-vh)/ind
    rise = segment(s, 0., w[6], w[2], up, period)
    fall = segment(s, w[6], w[7], w[5], down, period)
    return rise+fall, fall


def spectrum(model, vl, vh, inductances, command, share, skew, freq=SW, bins=50):
    period = 1e6/freq
    d = (*PROPOSED[:6], period, *PROPOSED[7:])
    s = 2j*pi*np.arange(1, bins+1)/period
    waves = []
    high = low = 0.
    for ratio, angle, ind in zip((share,1.-share), (0.,skew), inductances):
        w = fixed(model,d,vl,vh,ind,command*ratio)
        waves.append(w)
        a, b = coefficients(s,period,vl,vh,ind,w)
        phase = np.exp(-s*period*angle/360.)
        low += phase*a
        high += phase*b
    return s, low, high, waves


def rms(y):
    return np.sqrt(2.*np.sum(abs(y)**2, axis=-1))


def extremes(y, points=1024):
    x = np.zeros((*np.shape(y)[:-1], points//2+1), dtype=complex)
    x[...,1:y.shape[-1]+1] = y
    trace = np.fft.irfft(x, n=points)*points
    return trace.min(axis=-1), trace.max(axis=-1)


def magnitude(y):
    lo, hi = extremes(y)
    return np.maximum(-lo,hi)


def filters(s, wave, name, lead, esl, c551, mismatch=False):
    c, esr, rating = OPTIONS[name]
    stock = .050+lead*s
    zcer = .005+.002*s+1./(s*c551)
    adm = []
    if c:
        for idx in range(2):
            if idx == 0 and mismatch:
                # Pairing stress. The first has lower R and L, higher C.
                z = .5*esr+.002+.020*s+1./(s*c*1.5)
            else:
                z = esr+.005+.001*esl*s+1./(s*c)
            adm.append(1./z)
    v = wave/(1./stock+1./zcer+sum(adm))
    post = v/stock
    bulk = np.array([y*v for y in adm] or [0.*v])
    correction = np.ones_like(s.real)
    correction[0] = .75 if name.startswith('GYC') else (.85 if name.startswith('EEHAZC') else .90)
    low = int(np.count_nonzero(s.imag < 2.*pi))
    return dict(source=rms(wave), post=rms(post), crest=magnitude(post),
                ceiling=2.*sum(abs(post)), can=max(rms(bulk)),
                corr=max(rms(bulk/correction)), cap_hot=max(rms(bulk)**2*esr),
                outside=max(rms(bulk[:,low:])), ceramic=rms(v/zcer),
                volts=magnitude(v), ratio=max(rms(bulk/correction))/rating if rating else 0.)


def input_rows(model):
    # Paired angular, current share and inductance extremes.
    cases = []
    for lower, vh, li, share, skew, freq in product(
            (21.6, 24., 29.1), (48.,52.5), ((8.1,8.1),(8.1,11.),(11.,11.)),
            (.475,.525), (175.,185.), (99497.,100508.)):
        upper = 24.8 if lower<=24. else 29.1
        command = min(11.679,np.floor(6.3*46000./upper)*.001-.1)
        s, low, _, _ = spectrum(model,lower,vh,li,command,share,skew,freq)
        cases.append((s,low,(lower,vh,*li,share,skew,freq)))
    # Idle and pilot matter when both legs operate discontinuously.
    for command in (.1, 1.5, 4.5, 7.5):
        s, low, _, _ = spectrum(model,24.,49.,(8.1,11.),command,.525,185.)
        cases.append((s,low,(24.,49.,8.1,11.,.525,185.,SW)))
    rows = []
    for name in OPTIONS:
        probes = [(lead,20.,1.,False) for lead in (.15,.5,.83,1.,1.17,2.)]
        if name != 'C551_only':
            probes += [(.50,50.,1.,False), (.50,50.,1.,True), (.50,50.,2.2,True), (.83,35.,1.,False),
                       (.83,50.,1.,False),(.83,50.,1.,True),(.83,50.,2.2,True)]
        for lead,esl,cer,mismatch in probes:
            vectors = [(filters(s,a,name,lead,esl,cer,mismatch),params) for s,a,params in cases]
            worst = {k:max(x[0][k] for x in vectors) for k in vectors[0][0]}
            crit = max(vectors,key=lambda x:x[0]['crest'])[1]
            ok = worst['post'] <= .23 and worst['crest'] <= .40 and worst['ratio'] <= 1.
            rows.append(row(option=name, lead_uH=lead, ESL_nH=esl, C551_uF=cer,
                            mismatch=int(mismatch), trials=len(cases), low_AC_A=worst['source'],
                            post_AC_A=worst['post'], post_abs_peak_A=worst['crest'],
                            post_triangle_A=worst['ceiling'], largest_can_A=worst['can'],
                            can_corr_A=worst['corr'], pct_rating=100.*worst['ratio'],
                            can_W=worst['cap_hot'], can_above_1MHz_A=worst['outside'],
                            C551_AC_A=worst['ceramic'], node_abs_peak_V=worst['volts'],
                            peak_LV=crit[0], peak_HV=crit[1], peak_L1=crit[2], peak_L2=crit[3],
                            peak_share=crit[4], peak_angle=crit[5], peak_Hz=crit[6],
                            screen='inside' if ok else 'refuse'))
    return rows


def unfiltered(model, key, skew, freq=SW):
    pack, rf, rp, _, force, _, high, _, i1, i2 = PACKS[key]
    amp = min(11.679,np.floor(6.3*46000./high)*.001-.1)
    vl = pack-(rf+rp+force+.0075)*amp
    return spectrum(model,vl,49.5,(i1,i2),amp,.525,skew,freq)


def network(s, p, mask, length=.045, link=.31, inside=6., bank=.020, bulk=.060,
            wire=0., post=.112, option='G', copies=2, extra=.015, mismatch=False,
            head_mohm=16., head_cap=39000., fresh=False, graded=0.):
    """Transfer the D503 spectrum through local stores and the conducting
    D504, separate J104.1 and tee, common bank and optional dock store.
    Input shape [cases, stations, harmonics], output same last two axes.
    """
    ci,ri,rating=OPTIONS[{'G':'GYC1K560MCW1GS','P':'EEHAZS1J151B',
                          'Z':'EEHAZC1K470B'}[option]]
    yc=1./(.0315+bulk*s+1./(s*557.6))
    yx=1./(.002+.0005*s+1./(s*inside))
    add=[]
    for j in range(copies):
        c,r,l=ci,ri+.005,extra
        if fresh:
            c,r=ci/.56,ri*.5+.005
        if graded and j==0:
            c,r,l=c*(1.+graded),r*(1.-graded),l*(1.-graded)
        if mismatch and j==0:
            c,r,l=ci*1.5,.5*ri+.002,.010
        add.append(1./(r+l*s+1./(s*c)))
    zhead=head_mohm*.001+bank*s+1./(s*head_cap)
    if wire:
        zhead=1./(1./zhead+1./(.039+s*1.+.020+1./(s*wire)))
    select=[i for i in range(3) if mask&(1<<i)]
    ix=np.array(select)+1
    n=len(ix)
    zt=np.minimum.outer(ix,ix)[None]*2.*(.001+s[:,None,None]*length)+.0004
    zb=(.068+link*s)[:,None,None]*np.eye(n)+zt+zhead[:,None,None]
    adm=(yc+yx+sum(add))[:,None,None]
    xfer=np.linalg.inv(np.eye(n)+adm*zb)
    branches=np.einsum('kij,bjk->bik',xfer,p[:,select])
    trunk=branches.sum(axis=1,keepdims=True)
    head=trunk*zhead
    tee=head+np.einsum('kij,bjk->bik',zt,branches)
    observed=tee+(.030+post*s)*branches
    local=tee+(.068+link*s)*branches
    bulk_caps=np.concatenate([local*y for y in add] or [0.*local],axis=1)
    return dict(common=trunk,branch=branches,head=head,tee=tee,tap=observed,
                local=local,C502=local*yc,hybrid=bulk_caps,ceramic=local*yx)


def maxima(data,s,option):
    def worst(k):
        return rms(data[k]).max(axis=1)
    def top(k):
        return magnitude(data[k]).max(axis=1)
    a,b=extremes(data['tap'])
    correction=np.ones(len(s))
    if s[0].imag<2.*pi*.1:
        correction[0]={'G':.75,'P':.90,'Z':.85}[option]
    bins=s.imag>=2.*pi
    return dict(common=worst('common'),branch=worst('branch'),crest=top('branch'),
                head=top('head'),tee=top('tee'),tap=top('tap'),pp=(b-a).max(axis=1),
                local=top('local'),C502=worst('C502'),hybrid=worst('hybrid'),
                corr=rms(data['hybrid']/correction).max(axis=1),
                over=rms(data['hybrid'][:,:,bins]).max(axis=1),ceramic=worst('ceramic'))


def bins(model,key,skew,freq,style):
    if style=='pack':
        return unfiltered(model,key,skew,freq)
    pack,_,_,_,_,_,upper,_,_,_=PACKS[key]
    amps=min(11.679,np.floor(6.3*46000./upper)*.001-.1)
    vl=dict(A=21.6,B=23.4,C=25.56)[key]
    if style=='recovered':
        vl=upper
    ind=(8.1,11.) if style!='low_L' else (8.1,8.1)
    return spectrum(model,vl,52.5,ind,amps,.525,skew,freq)


def variants():
    yield 'native',dict(copies=0,head_cap=36000.,head_mohm=18.)
    yield 'native_short',dict(copies=0,bulk=.030)
    yield 'P',dict(option='P')
    yield 'Z',dict(option='Z')
    yield 'G',{}
    yield 'G_10n',dict(extra=.010)
    yield 'G_20n',dict(extra=.020)
    yield 'G_20n_3u',dict(extra=.020,inside=3.)
    yield 'G_25n',dict(extra=.025)
    yield 'G_1can',dict(copies=1)
    yield 'G_1u',dict(inside=1.)
    yield 'G_3u',dict(inside=3.)
    yield 'G_10u',dict(inside=10.)
    yield 'G_fresh',dict(fresh=True)
    yield 'G_matched10',dict(graded=.10)
    yield 'G_matched20',dict(graded=.20)
    yield 'G_fresh20',dict(fresh=True,graded=.20)
    yield 'G_mismatch',dict(mismatch=True,extra=.020)
    yield 'G_long',dict(link=.52,length=.060,post=.150)
    yield 'G_route',dict(link=.45,post=.150)
    yield 'G_faster_path',dict(length=.030,post=.087,bulk=.035)
    yield 'G_larger_head',dict(head_cap=58752.)
    yield 'G_large_steel',dict(bank=.050)
    yield 'G_dock',dict(wire=3000.)
    yield 'G_39',dict(link=.39)
    yield 'G_52',dict(link=.52)
    yield 'G_short',dict(link=.20)


def rail_rows(model):
    # Fixed absolute receiver slots. Free-running frequency differences
    # produce sliding angles; the separate frequency study treats beating.
    rows=[]
    orders=('AAA','BBB','CCC',*(''.join(q) for q in permutations('ABC')))
    cache={}
    def wave(k,skew,freq,style):
        event=k,skew,freq,style
        if event not in cache:
            cache[event]=bins(model,*event)
        return cache[event]
    steady=tuple(product((175.,185.),repeat=3))
    varied=((0.,3.48,6.52),(0.,3.18,6.82),(0.,3.58,6.92),(0.,3.08,6.42),
            (0.,3.33,6.42),(0.,3.33,6.92))
    for clock,freq,skews,shifts in [
            ('locked',SW,((180.,)*3,),((0.,3.33,6.67),)),
            ('skew_low',99497.,steady,varied),
            ('skew_high',100508.,steady,varied),
            ('coincident',SW,((180.,)*3,),((0.,0.,0.),)),
            ('sliding',SW,((175.,185.,175.),),
             tuple((0.,a*1.25,b*1.25) for a,b in product(range(8),repeat=2)))]:
        # Constrain maximum batch memory independently of the angular grid.
        scenarios=[]
        inputs=[]
        styles=('pack','sag','recovered','low_L')
        for style,order,sk,delay in product(styles,orders,skews,shifts):
            s=wave(order[0],sk[0],freq,style)[0]
            ph=np.exp(-np.array(delay)[:,None]*s)
            raw=np.stack([wave(k,angle,freq,style)[2] for k,angle in zip(order,sk)])
            inputs.append(raw*ph)
            scenarios.append((style,order,*delay[1:],*sk))
        inputs=np.array(inputs)
        for case,opts in variants():
            if clock=='sliding' and case not in ('native','G','P','G_long','G_route'):
                continue
            masks=(1,2,4,3,5,6,7) if case=='G' and clock!='sliding' else (7,)
            option=opts.get('option','G')
            for mask in masks:
                values={}
                for i in range(0,len(inputs),64):
                    data=network(s,inputs[i:i+64],mask,**opts)
                    for name,item in maxima(data,s,option).items():
                        k=int(np.argmax(item))
                        if name not in values or values[name][0]<item[k]:
                            values[name]=(item[k],i+k)
                w={k:v[0] for k,v in values.items()}
                crit=scenarios[values['pp'][1]]
                rating={'G':2.80,'P':3.50,'Z':1.36}[option]
                thermal={'G':.048,'P':.030,'Z':.072}[option]
                bad=[]
                for name,lim in [('branch',.40),('crest',.80),('head',.020),
                                 ('pp',.440),('corr',rating),('local',.60)]:
                    if w[name]>lim:
                        bad.append(name)
                rows.append(row(clock=clock,f_Hz=freq,case=case,mask=mask,
                                count=len(inputs),worst_style=crit[0],worst_order=crit[1],
                                d2_us=crit[2],d3_us=crit[3],sk1=crit[4],sk2=crit[5],sk3=crit[6],
                                common_rms_A=w['common'],branch_rms_A=w['branch'],
                                branch_peak_A=w['crest'],head_peak_V=w['head'],
                                tee_peak_V=w['tee'],J104_peak_V=w['tap'],J104_pp_V=w['pp'],
                                local_peak_V=w['local'],C502_A=w['C502'],hybrid_A=w['hybrid'],
                                corrected_A=w['corr'],over_1MHz_A=w['over'],
                                hot_can_W=w['hybrid']**2*thermal,ceramic_A=w['ceramic'],
                                R580_W=w['C502']**2*.010,
                                screen=' '.join(bad) or 'spectrum_only'))
    return rows


def beats(model):
    """Each tone family sees the correct frequency-dependent network.
    Orthogonal long-time RMS only for distinct lines. The sum bound does
    not assume orthogonality, random phases or integration over beats.
    """
    rows=[]
    for case in ('native','G','P','G_route'):
        opts=dict(variants())[case]
        option=opts.get('option','G')
        for order in ('AAA','ABC','CBA','CCC'):
            freqs=(90011.,100003.,109987.)
            components=[]
            for k,hz in enumerate(freqs):
                s,_,high,_=bins(model,order[k],175.,hz,'sag')
                raw=np.zeros((1,3,len(s)),complex)
                raw[0,k]=high
                x=network(s,raw,7,**opts)
                components.append(x)
            lines=np.concatenate([hz*np.arange(1,len(s)+1) for hz in freqs])
            assert len(np.unique(lines))==len(lines)
            for name in ('common','branch','tap','local','C502','hybrid','ceramic'):
                parts=np.array([x[name][0] for x in components])
                coherent=sum(rms(parts))
                uncorrelated=np.sqrt(np.sum(rms(parts)**2,axis=0))
                peak=2.*np.sum(abs(parts),axis=(0,2))
                rows.append(row(case=case,order=order,observable=name,
                                unit='V' if name in ('tap','local') else 'A',
                                distinct_rms=max(uncorrelated),aligned_rms_max=max(coherent),
                                sum_abs_peak=max(peak),closest_lines_Hz=min(np.diff(np.sort(lines))),
                                screen='free_running_comparison'))
    return rows


def reports(model):
    return {'Input.csv':input_rows(model),'Rails.csv':rail_rows(model),'Beat.csv':beats(model)}
