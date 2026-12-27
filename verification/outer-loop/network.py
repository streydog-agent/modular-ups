"""Linearization at a constant-power mean, separate from the 120 Hz replay.

Compose the 100 kHz pulse-map Jacobians with an exact matrix exponential for
piecewise constant cycle averages. Lift 100 periods to the dispatch clock,
retaining delayed and current commands plus two distinct ADC apertures.
"""
from math import pi, sqrt, exp
import numpy as np
from scipy.linalg import expm
from inner import jacobian, crossings
from inputs import trial, handoff, corner, dock88, bank
from records import row


def dc_op(p, watts):
    """Mean-only bias point. The time-domain model additionally drives 2f."""
    def root(v, r, pin):
        return .5*(v+sqrt(v*v-4.*r*pin))
    vb = p['head_start']
    vp = root(vb,p['run_path'],p['dc_load'])
    pin = root(vb,p['ac_wire'],watts)
    inv = watts/pin
    extra = p['ext_w']
    demanded = inv+p['dc_load']/vp+extra/vb
    if p['mode']==2:
        demanded += p['line_bias']
    ids = [i for i in range(3) if p['mask'] & (1<<i)]
    def get(x):
        return np.array([p[x+str(k)] for k in ids])
    slots = np.array(ids)+1
    length = np.minimum.outer(slots,slots)
    load_r = get('fast')+get('slow')+get('force')
    network = np.eye(len(slots))*p['link_r']+p['head_path']+2.*length*p['segment']
    nominal = get('nominal')
    lo, hi = 0., 1.5
    for _ in range(42):
        frac = .5*(lo+hi)
        amp = frac*get('cap')
        vl = get('pack')-load_r*(amp+.075)-.0075*amp
        out = amp*nominal/vb
        for _ in range(7):
            vh = (vb+.95+network@out-
                  p['segment']*p['aux_per_tap']*(7-slots)*slots*.5)
            out = p['efficiency']*vl/vh*amp
        if sum(out) < demanded:
            lo = frac
        else:
            hi = frac
    return dict(ids=ids, get=get, frac=frac, amp=amp, vl=vl, vh=vh,
                lengths=length, resist=network, vb=vb, vp=vp, pin=pin, inv=inv,
                watts=watts, available=get('cap')@nominal)


def sampled(model, p, drivers, operating, length=.045, stiff=False, phases=None):
    """State matrices with units V, A, us. Each row is a state selector."""
    o = operating
    ids, get = o['ids'], o['get']
    count = len(ids)
    buffered = o['watts'] > 0. and p['ac_bulk'] > 0.
    n = count*13+7+2*int(buffered)
    eye = np.eye(n+1)
    dyn = np.zeros_like(eye)
    # State order per source: 2 compensators + valleys, two held cycle
    # currents, input lead, RC polarization, input cap, local cap, export.
    local = eye[:13*count].reshape(count,13,n+1)
    ix = 13*count
    command, reservoir, primary, fv, dfv, fi, dfi = eye[ix:ix+7]
    future = eye[-1]
    zero = future*0.
    export = local[:,12]
    hi = local[:,7]
    vl = local[:,10]+p['input_esr']*(local[:,8]-local[:,6])-.0075*local[:,6]
    vh = local[:,11]+p['local_esr']*(hi-export)
    jumps = np.eye(n+1)
    period = 10.
    tau = p['command_rc']
    decay = exp(-period/tau)
    avg = future+(command-future)*((1.-decay)*tau/period)
    jumps[ix] = command*decay+future*(1.-decay)
    rho = 0.
    for j, key in enumerate(ids):
        k = j*13
        period=drivers[key][6]
        q=(1.-exp(-period/tau))*tau/period
        effective=future*(1.-q)+command*q if phases is not None else avg
        ref=effective*get('cap')[j]/o['available']*(1.+p['total_tracking']/11.67970)
        jumps[k+6:k+8] = 0.
        for z in range(2):
            a,b,c,d = jacobian(model, drivers[key], o['vl'][j], o['vh'][j],
                               get(f'L{z+1}')[j], .5*o['amp'][j])
            rho = max(rho,max(abs(np.linalg.eigvals(a))))
            excite = np.array([vl[j],vh[j],ref*.5])
            states = local[j,3*z:3*z+3]
            jumps[k+3*z:k+3*z+3] = a@states+b@excite
            jumps[k+6:k+8] += c@states+d@excite
        jumps[k+7] *= p['efficiency']
        ib, vpol, cap = local[j,8:11]
        delta = ib-local[j,6]
        dyn[k+8] = (-vpol-(get('fast')[j]+get('force')[j])*ib-cap-
                    p['input_esr']*delta)/get('lead')[j]
        dyn[k+9] = (get('slow')[j]*ib-vpol)/get('tau')[j]
        dyn[k+10] = delta/p['input_bulk']
        dyn[k+11] = (hi[j]-export[j])/p['local_bulk']

    negative = 0. if stiff else -1.
    y_aux = negative*p['dc_load']/o['vp']**2
    y_inv = negative*o['watts']/o['pin']**2
    y_other = negative*p['ext_w']/o['vb']**2
    rpri = p['pri_esr']
    gain = 1./(1.+rpri*y_aux)
    path = p['run_path']+rpri*gain
    direct = 0. if buffered else y_inv/(1.+y_inv*p['ac_wire'])
    flowing = eye[ix+8] if buffered else zero
    # Eliminate all algebraic terminal voltages and constant-power currents.
    rh = p['head_esr']
    bus = (reservoir+rh*(np.sum(export,axis=0)+primary*gain/path-flowing)) / (
           1.+rh*(1./path+y_other+direct))
    feed = (bus-primary*gain)/path
    pvolts = (primary+rpri*feed)*gain
    dyn[ix+2] = (feed-y_aux*pvolts)/p['pri_bulk']
    if buffered:
        pin = (eye[ix+7]+p['ac_esr']*flowing)/(1.+p['ac_esr']*y_inv)
        dyn[ix+7] = (flowing-y_inv*pin)/p['ac_bulk']
        dyn[ix+8] = (bus-pin-p['ac_wire']*flowing)/p['ac_ind']
    else:
        flowing = direct*bus
    dyn[ix+1] = (np.sum(export,axis=0)-feed-y_other*bus-flowing)/p['head_bulk']
    magnetic = np.eye(count)*p['link_l']+2.*length*o['lengths']
    dyn[12:ix:13] = np.linalg.solve(magnetic,vh-bus-o['resist']@export)
    omega = p['adc_omega']
    dyn[ix+3], dyn[ix+5] = dfv, dfi
    dyn[ix+4] = omega**2*(bus-fv)-omega/p['adc_q']*dfv
    dyn[ix+6] = omega**2*(flowing-fi)-omega/p['adc_q']*dfi
    if phases is not None:
        # Reconstruct a full dispatch period from distinct channel clocks.
        # The RC now runs continuously; channel references use a one-cycle
        # ZOH lookahead on the currently held command. ADC events are exact.
        dyn[ix]=(future-command)/tau
        schedule=[(p['frame_us']-68.,-1),(p['frame_us']-43.,-2),
                  (p['transit_us'],-3),(p['frame_us'],-4)]
        for j,key in enumerate(ids):
            period=drivers[key][6]
            count=round(p['frame_us']/period)
            assert abs(count*period-p['frame_us'])<1e-8
            schedule.extend((phases[key]+v*period,j) for v in range(count))
        state=np.eye(n+2)
        before=0.
        source=n
        cache={}
        for t,item in sorted(schedule):
            z=round(t-before,9)
            if z not in cache:
                cache[z]=expm(z*dyn)
            propagation=cache[z]
            state[:n]=(propagation[:n,:n]@state[:n]+
                       propagation[:n,n:]@state[source:source+1])
            if item>=0:
                hj=jumps[13*item:13*item+8]
                state[13*item:13*item+8]=hj[:,:n]@state[:n]+hj[:,n:]@state[source:source+1]
            elif item==-1:
                adc_v=fv[:n]@state[:n]
            elif item==-2:
                adc_i=fi[:n]@state[:n]
            elif item==-3:
                source=n+1
            before=t
        full=np.vstack((state[:n],state[n+1],adc_v,adc_i))
        lifted=np.zeros((n+3,n+4))
        lifted[:,:n+1]=full[:,:n+1]
        lifted[:,-1]=full[:,-1]
        return lifted[:,:-1],lifted[:,-1],rho,state[:n,:n]
    step = expm(period*dyn)@jumps
    # Augment with one held command and two measurements. A command held
    # across the first slot section simulates a fixed end-to-end delay.
    frame = round(p['frame_us']/period)
    hold = round(p['transit_us']/period)
    assert 0 <= hold < frame

    def lift(cycles):
        before = np.linalg.matrix_power(step,min(hold,cycles))
        after = np.linalg.matrix_power(step,max(0,cycles-hold))
        return np.column_stack((after[:n,:n]@before[:n], after[:n,n]))
    frame_map = lift(frame)
    adc_v = fv[:n]@lift(frame-7)
    adc_i = fi[:n]@lift(frame-4)
    # Keep previous command in row n, and the readings in rows n+1 and n+2.
    lifted = np.zeros((n+3,n+4))
    lifted[:n,:n+1], lifted[:n,-1] = frame_map[:,:-1], frame_map[:,-1]
    lifted[n,-1] = 1.
    lifted[n+1,:n+1], lifted[n+1,-1] = adc_v[:-1], adc_v[-1]
    lifted[n+2,:n+1], lifted[n+2,-1] = adc_i[:-1], adc_i[-1]
    return lifted[:,:-1], lifted[:,-1], rho, step[:-1,:-1]


def weights(p):
    dt = p['frame_us']*1e-6
    length = 1./(120.*dt)
    fir = np.ones(int(np.ceil(length)))/length
    fir[-1] = max(0.,1.-sum(fir[:-1]))
    a = 2.*np.cos(2.*pi*120.*dt)
    if p['mode']==3:
        load = np.array([1.,-a,1.])/(2.-a)
    elif p['mode']==0:
        load = fir
    else:
        load = np.zeros(1)
    kp = 2.*pi*p['fb_hz']*p['test_mass']*1.e-6*48.1
    ki = 2.*pi*p['zero_hz']*kp*dt
    return dt, fir, load*p['ff_scale'], kp, ki


def closed(a,b,o,p):
    """Append the two causal histories and integrator without wrapping indices."""
    _, v, power, kp, ki = weights(p)
    n = len(a)
    nv, npow = len(v)-1, len(power)-1
    eye = np.eye(n+nv+npow+1)
    ac = np.zeros_like(eye)
    volts = eye[n-2]
    watts = o['vb']*eye[n-1]+o['inv']*volts
    vh = np.vstack((volts,eye[n:n+nv]))
    ph = np.vstack((watts,eye[n+nv:-1]))
    new = power@ph-kp*(v@vh)+eye[-1]
    ac[:n,:n] = a
    ac[:n] += b[:,None]*new
    ac[n:n+nv] = vh[:-1]
    ac[n+nv:-1] = ph[:-1]
    ac[-1] = eye[-1]-ki*(v@vh)
    return ac


def returns(a,b,o,p,f):
    dt, v, power, kp, ki = weights(p)
    z = np.exp(2j*pi*f*dt)
    result = np.linalg.solve(z[:,None,None]*np.eye(len(a))-a,
                             np.broadcast_to(b[:,None],(len(f),len(a),1)))[...,0]
    voltage = result[:,-2]
    watts = o['vb']*result[:,-1]+o['inv']*voltage
    fir = np.polynomial.polynomial.polyval(1./z,v)
    ff = np.polynomial.polynomial.polyval(1./z,power)
    return (kp+ki/(z-1.))*fir*voltage-ff*watts


def network_case(model,label,packed,watts,phases=None):
    p,drivers = packed
    o = dc_op(p,watts)
    a,b,rho,step = sampled(model,p,drivers,o,phases=phases)
    ac = closed(a,b,o,p)
    ev = np.linalg.eigvals(ac)
    pole = ev[np.argmax(abs(ev))]
    rate = p['frame_us']*1.e-6
    f = np.geomspace(.02,.499/rate,460)
    loop = returns(a,b,o,p,f)
    fc,pm,fg,gm = crossings(f,loop)
    c = np.argmin(abs(1.+loop))
    near = abs(1.+loop[c])
    # A voltage-neutral load slope provides a comparison for the negative
    # incremental admittance. Direct eigenvalues decide stability here.
    s0 = sampled(model,p,drivers,o,stiff=True,phases=phases)
    closed0 = closed(*s0[:2],o,p)
    clean = max(abs(np.linalg.eigvals(closed0)))
    uf = p['head_bulk']
    status = 'inside'
    if o['frac'] >= 1.:
        status = 'clipped'
    elif abs(pole) >= 1.:
        status = 'unstable'
    elif near<.5 or pm is None or pm < 50. or (gm is not None and gm<8.):
        status = 'margin'
    out = row(case=label, watts_pin=watts, active=p['mask'], load_mode=p['mode'],
              capacity_fraction=o['frac'], C_uF=uf, wire_uF=p['ac_bulk'],
              lag_us=p['transit_us'], ctrl_Hz=p['fb_hz'], state_count=len(ac),
              pulse_radius=rho, open_map_radius=max(abs(np.linalg.eigvals(step))),
              open_interval_us=p['frame_us'] if phases is not None else 10.,
              fixed_current_radius=clean, radius=abs(pole), pole_real=pole.real,
              pole_imag=pole.imag, pole_Hz=abs(np.angle(pole))/(2.*pi*rate),
              tau_ms=-1.e3*rate/np.log(abs(pole)), crossover_Hz=fc, PM_deg=pm,
              phase180_Hz=fg if fg else '', GM_dB=gm if gm else '',
              min_return=near, at_Hz=f[c], screen=status)
    curves = [row(case=label, hz=f[k], real=loop[k].real, imag=loop[k].imag,
                  distance=abs(1.+loop[k])) for k in range(0,len(f),5)]
    return out,curves


def impedance(model, label, packed, watts):
    """Differential input and output ratios for the averaged plant.

    At frequencies above 100 Hz hold commands fixed to examine converter,
    capacitor and CPL interaction. Use lifted feedback near and below that.
    """
    from inner import harmonic
    p, drivers = packed
    op = dc_op(p, watts)
    f = np.geomspace(100., 45000., 500)
    s = 2j*pi*f*1.e-6
    ratios, src = [], []
    for j, k in enumerate(op['ids']):
        h = sum(harmonic(model, f, drivers[k], op['vl'][j], op['vh'][j],
                         p[f'L{i}{k}'], .5*op['amp'][j]) for i in (1,2))
        cable = p[f'force{k}']+p[f'fast{k}']+p[f'lead{k}']*s
        cable += p[f'slow{k}']/(1.+p[f'tau{k}']*s)
        # Split the two hybrid loops and the high-frequency bypass.
        zin = 1./(1./cable+2./(2.*p['input_esr']+.050*s+2./(p['input_bulk']*s))+
                  1./(.005+.002*s+1./s))+.0075
        ratio = h[:,0,0]*zin
        ratios.append(ratio)
        ih = h[:,1,1]-h[:,1,0]*zin*h[:,0,1]/(1.+ratio)
        src.append(p['efficiency']*ih)
    y = np.array(src).T
    # Positive source-side shunts. Negative incremental loads enter last,
    # first at their own input terminals then through the actual series path.
    r_h,c_h = (.053,31.36) if p['local_bulk']<700. else (.035,84.)
    c = 1./(.0315+.045*s+1./(557.6*s))+2./(r_h+.020*s+1./(c_h*s))
    c += 1./(.002+.0005*s+1./(s*6.))
    path = op['resist']+s[:,None,None]*(np.eye(len(src))*p['link_l']+.090*op['lengths'])
    port = c[:,None]-y
    z = np.eye(len(src))+path*port[:,:,None]
    source = np.linalg.solve(z,port[...,None])[...,0].sum(axis=1)
    bank = 1./(p['head_esr']+.020*s+1./(p['head_bulk']*s))
    pri = 1./(p['pri_esr']+1./(p['pri_bulk']*s))
    cinv = 1./(p['ac_esr']+1./(p['ac_bulk']*s)) if p['ac_bulk'] else 0.
    wire = p['ac_wire']+(p['ac_ind']*s if p['ac_bulk'] else 0.)
    def at_node(yp, yi):
        return yp/(1.+p['run_path']*yp)+yi/(1.+wire*yi)
    passive = at_node(pri,cinv)
    active = at_node(pri-p['dc_load']/op['vp']**2, cinv-watts/op['pin']**2)
    neg = active-passive-p['ext_w']/op['vb']**2
    line = neg/(bank+source+passive)
    rows = []
    ports = [(f'pack{k+1}',r) for k,r in zip(op['ids'],ratios)]
    ports.append(('head',line))
    for name, ratio in ports:
        peak = int(np.argmax(abs(ratio)))
        ix = int(np.argmin(abs(1.+ratio)))
        rows.append(row(case=label, port=name, samples=len(f),
                        max_abs=abs(ratio[peak]), peak_Hz=f[peak],
                        min_distance=abs(1.+ratio[ix]), near_Hz=f[ix],
                        real=ratio[ix].real, imag=ratio[ix].imag,
                        screen='under_one' if abs(ratio[peak]) < 1. else 'check_Nyquist'))
    return rows


def reports(model):
    cases = [
        ('base', trial(mode=3), 'nom', 500.),
        ('selected', bank(trial(mode=3)), 'nom', 500.),
        ('G_slow', bank(trial('AAA',mode=3)), 'slow', 500.),
        ('G_fast', bank(trial('CCC',mode=3)), 'fast', 500.),
        ('G_pilot', bank(handoff()), 'nom', 0.),
        ('slow', trial('AAA',mode=3), 'slow', 500.),
        ('fast', trial('CCC',mode=3), 'fast', 500.),
        ('lower_load', trial(mode=3), 'nom', 120.),
        ('idle', trial(mode=3), 'nom', 12.),
        ('wire_3mF', trial(mode=3,ac_bulk=3000.), 'nom', 500.),
        ('wire_10mF', trial(mode=3,ac_bulk=10000.), 'nom', 500.),
        ('delayed', trial(mode=3,transit_us=960.), 'slow', 500.),
        ('small_bank', trial(mode=3,head_bulk=15000.), 'nom', 500.),
        ('max_bank_scaled', trial(mode=3,head_bulk=58752.,test_mass=58752.), 'nom', 500.),
        ('fixed_ff', trial(mode=1), 'nom', 500.),
        ('trailing', trial(mode=0), 'nom', 500.),
        ('pilot1', handoff(), 'nom', 0.),
        ('pilot3', handoff(mask=4), 'slow', 0.),
        ('vacancy', trial(mask=5,mode=3), 'nom', 240.),
        ('full_two_only', trial(mask=5,mode=3), 'nom', 500.),
        ('socket_88', dock88('Socket',mode=3), 'nom', 500.),
        ('budget_88', dock88('Budget',mode=3), 'nom', 500.),
        ('fitted', trial(mode=3), 'fitted', 500.),
        ('fitted_pilot', handoff(), 'fitted', 0.),
        ('extra_gain', trial(mode=3,fb_hz=90.), 'nom', 500.),
    ]
    results, selected, ratios = [], [], []
    for title,p,case,watts in cases:
        packed = corner(p,case)
        x,y = network_case(model,title,packed,watts)
        results.append(x)
        if title in ('base','selected','G_pilot','wire_3mF','pilot1','fitted_pilot','extra_gain','socket_88'):
            selected += y
        if title in ('base','selected','G_pilot','G_slow','G_fast','slow','fast','wire_3mF','pilot1','vacancy','socket_88','fitted_pilot'):
            ratios += impedance(model,title,packed,watts)
    for tag,frequency,phase in [
            ('aligned',(100,100,100),(0.,0.,0.)),
            ('interleaved',(100,100,100),(0.,3.33,6.67)),
            ('skewed',(100,100,100),(.25,3.33,6.67)),
            ('free_low',(90,100,110),(0.,0.,0.)),
            ('free_high',(110,90,100),(1.,6.,3.)),
            ('free_unstable_test',(90,110,100),(.40,.50,.90))]:
        p,d=corner(bank(trial(mode=3,fb_hz=90. if tag=='free_unstable_test' else 12.)))
        drivers=[(*a[:6],1000./rate,*a[7:]) for a,rate in zip(d,frequency)]
        x,y=network_case(model,tag,(p,drivers),500.,phase)
        results.append(x)
        selected+=y
        ratios+=impedance(model,tag,(p,drivers),500.)
    return {'Loop.csv':results, 'Nyquist.csv':selected, 'Minor.csv':ratios}
