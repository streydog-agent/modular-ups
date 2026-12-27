"""Conditional ADC and clock screens for the ATtiny1627. No physical input or randomness."""
from cmath import exp as phasor
from math import cos, exp, erfc, log1p, pi, sqrt


def clocks():
    """DS40002234B §30.3.3.6, LOWLAT initialized. CPU clocks, fADC = fCPU / 2."""
    for phase in range(4):
        single = 2*(255+15)
        aux = single if phase < 3 else 2*(40+15)
        duration = 12+phase
        fixed = single + 3*(2*40+71) + 2*(40+15) + aux
        short = 2*((duration+22)*4+14)
        long = 2*((duration+22)*8+14)
        for label,pa1,pa2,conversions in (
                ('through ISSUE',2*short,2*long,10),('COLD',110,110,8),
                ('other',110,2*long,9)):
            used = fixed + pa1 + pa2
            # Add the whole accepted tolerance per conversion to expose the
            # residual budget for software, rather than claiming its WCET.
            room = 9850-used-64*conversions
            assert room >= 5700
            yield label,phase,(7,8,9,3)[phase],duration,conversions,used,room


def settling():
    # Add RIN (10k typical) to the source, including both PGA input paths.
    # Conservative 5.25 V step before each channel. Interconnect and filter
    # loading can easily dominate the published ADC capacitances.
    for name,r,span,c0,window in (('R97034–37',472.5,255,8,75),
                                  ('R97038–39',10.05,12,7,.25),
                                  ('MID',5.025,12,7,.25)):
        for c in (c0,c0+4,c0+12):
            tau = (10+r)*c*.001
            t = span/5.175
            v = 5250*exp(-t/tau)
            for na in (0,50,200):
                dc = r*na/1000
                yield name,r,c,t,tau,na,v,dc,window,('room only' if v+dc<window else 'reject')


def noise():
    # Explicit conditional Gaussian model, no DC drift or quantization.
    # Shared baseline error would correlate all 320 verdicts.
    for n in (1,16):
        for rho in (0,.25,1):
            if n==1 and rho: continue
            rms = 2*sqrt(rho+(1-rho)/n)
            for actual,bias in ((0,0),(2,0),(4,0),(10,0),(11,-8)):
                mean = actual+bias
                high = erfc((4-mean)/(sqrt(2)*rms))*.5
                low = erfc((4+mean)/(sqrt(2)*rms))*.5
                failure = min(1,high+low)
                passes = exp(320*log1p(-failure)) if failure<1 else 0.
                yield n,rho,rms,actual,bias,1-failure,passes,('false quiet' if actual>10 else 'quiet case')


def alias():
    # Each column is a worst envelope over unknown phase between the two
    # burst starts. The same sinusoid is physical on both swapped inputs.
    # Opposed offset tends to cancel. A real current tone does not.
    for clock in (.965,1.,1.035):
        for f in (120,500,1000,8000,99497,100000,100508,125000,140000):
            for n in (4,8):
                h = []
                for span in range(12,16):
                    dt = (span+22)/(clock*5e6)
                    h.append(abs(sum(phasor(2j*pi*f*k*dt) for k in range(n)))/n)
                folded = abs(f-round(f/(1000*clock))*1000*clock)
                yield clock,f,n,folded,min(h),max(h),12*max(h)


def quiet():
    # Adverse conditional budget at 250 mV/A. Includes change in the
    # calibration between REST and load, not double-counted absolute Vos.
    # Test all noise envelopes on the actual parked assembly.
    for item,uv in [('round samples twice plus stored mean',410),
                    ('residual ADC offset and gain change',155),
                    ('R9672 and INA drift including thermals',205),
                    ('MID error change and reference loading',125),
                    ('settling and injection after switching',125),
                    ('alias and transient pickup',100),
                    ('remaining noise peaks',380)]:
        yield item,uv,uv/250
    # At low frequencies even a tight burst leaves most of the error.
    # A sustained 11 mA with 10 mA coherent cancellation can appear valid.
    assert 11-10*cos(2*pi*1000*120e-6)<4


def reports():
    assert sum(row[1] for row in quiet()) == 1500
    assert max(row[-1] for row in alias() if row[1]==1000 and row[2]==8) > 11.9
    assert any(row[-1]=='reject' and row[5]==50 for row in settling())
    yield 'Scan','state phase aux_mux span commands conversion_CPU_clocks software_clocks_after_tolerance',clocks()
    yield 'Acquisition','path R_kohm C_pF sample_us tau_us leakage_nA memory_mV DC_mV screen_mV disposition',settling()
    yield 'Noise','samples correlation rms_mA real_mA DC_bias_mA one_pass all_320_if_independent interpretation',noise()
    yield 'Alias','osc_ratio signal_Hz samples_per_burst nominal_fold_Hz min_burst_gain max_burst_gain residual_for_12mA',alias()
    yield 'Quiet','conditional_allocation uV mA',quiet()
