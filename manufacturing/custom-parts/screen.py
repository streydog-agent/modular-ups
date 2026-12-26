"""C01 design sensitivities. These are not measured values, operating limits or release decisions."""
import csv,math,itertools
from pathlib import Path
from math import pi,sqrt,log,sin,cos,sinh,cosh,exp
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
def read(fn):
    with (ROOT/fn).open() as f:return list(csv.DictReader(f))
def write(stem,cols,data):
    with (D/(stem+'.csv')).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(cols.split()+['release'])
        for row in data:
            assert len(row)==len(cols.split())
            w.writerow([round(i,7) if isinstance(i,float) else i for i in row]+['HOLD'])
def magnetics():
    rows=[]
    for shim,al0 in itertools.product((.675,.69,.705),(5120,6400,8320)):
        for fringe in (1,1+shim/sqrt(354)*log(2*7.4/shim),1.25):
            gap=5*shim
            al=1/(1/al0+gap*1e-3/(fringe*4*pi*1e-7*354e-6)*1e-9)
            L=al*.484
            rows.append([shim,gap,fringe,al0,al,L,abs(L-68)<=3.4])
    write('Gap','one_mm total_mm fringe AL0_nH AL_nH L0_uH within_5pct',rows)
    out=[]
    for L,i in itertools.product((54.4,64.6,68,71.4,81.6),(12,18.119,21.767,27,32)):
        b=L*i/(22*351)*1000
        out.append([L,i,b,320-b,.5*L*i*i*.001,27-i])
    write('Flux','Lsec_uH crest_A B_mT room_to_320mT stored_mJ margin_to_27A',out)
    assert abs(out[-2][2]-285.3147)<.1

def factor(kHz,T):
    # Dowell foil estimate for two full radial layers. No allowance for local gap field.
    skin=sqrt(1.724e-8*(1+.00393*(T-20))/(pi*kHz*1e3*4*pi*1e-7))*1000
    x=1.2/skin
    if x>50:return skin,3*x
    A=(sinh(2*x)+sin(2*x))/(cosh(2*x)-cos(2*x))
    B=(sinh(x)-sin(x))/(cosh(x)+cos(x))
    return skin,x*(A+2*(2**2-1)*B/3)
def wave(freq,q,T):
    pp=52.5*q*(1-q)*1000/(54.4*freq)
    mean_square=0;ac=0
    for n in range(1,202):
        i2=(pp*sin(pi*q*n)/(sqrt(2)*pi**2*q*(1-q)*n**2))**2
        ac+=i2*factor(freq*n,T)[1]
        mean_square+=i2
    assert abs(mean_square-pp**2/12)<1e-6
    return pp,ac
def heat():
    allrows=[]
    for kHz,q,T in itertools.product((67.5,90,100,110),(.2,.44,.5,.65),(20,100,110)):
        pp,loss=wave(kHz,q,T)
        # RMS exactly 12 A. Compare the previous 3x AC estimate on identical population.
        dc=sqrt(144-pp**2/12)
        r=.0178*(1+.00393*(T-20))
        base=r*dc*dc
        core=3.8
        high=base+r*loss+core
        swing=pp*54.4*1000/(22*351)
        allrows.append([kHz,q,T,*factor(kHz,T),pp,swing,dc,r*1e3,base,3*r*pp**2/12,
                        r*loss,core,high,8-high,60+4*high])
    write('Loss','kHz q copper_C skin_mm Rac1_over_dc ripple_pp_A swing_pp_mT mean_A R_mohm dc_W prior_ac_W foil_ac_W allocation_W total_W spare_to8_W illustrative_hot_C',allrows)
    cm=next(r for r in read(D/'Geometry.csv') if r['mark']=='W1')
    length=float(cm['volume_mm3'])/2.4
    assert abs(length-2130.19)<.01
    out=[]
    for w,t,r,l in [(2.,1.2,.15,length),(1.98,1.18,.2,length+5)]:
        for T in [20,100,110]:
            area=w*t-(4-pi)*r*r
            metal=1+.00393*(T-20)
            den=.01724*metal
            wire=den*l/area
            ends=den*75/2.8
            target=17.8*metal
            out.append([T,l,w,t,r,area,wire,ends,target,target-ends-wire])
    write('Resistance','T_C length_mm width_mm depth_mm edge_R_mm area_mm2 winding_mohm tabs_probe_mohm target_mohm gap_for_joints_mohm',out)
    # Actual K01 deck, not the legacy cooler envelope.
    parts=[r for r in read('compact-kit/Deployed.csv') if r['unit']=='Source1']
    fins=sorted([r for r in parts if r['item']=='S10'],key=lambda r:float(r['x0']))
    assert len(fins)==15
    widths=[float(b['x0'])-float(a['x1']) for a,b in zip(fins,fins[1:])]
    height=float(fins[0]['z1'])-float(fins[0]['z0'])
    span=float(fins[0]['y1'])-float(fins[0]['y0'])
    assert max(abs(w-3.6) for w in widths)<1e-5 and height==9 and span==92
    hot=read('studies/thermal-design/Heat_W.csv')
    out=[]
    for worn in ('False','True'):
        r=next(r for r in hot if r['post_V']=='24' and r['boost_A']=='11.364' and r['worn']==worn)
        _,ac=wave(100, float(r['delivery_W'])/48/11.364,100)
        coil=(11.364**2+ac)*.0178*1.3144+3.8
        power=float(r['heat_W'])-float(r['coil'])+coil+2*64**2*(.001 if worn=='True' else .0002)
        for cfm,h in [(0,0),(5,55),(7,70),(9,90)]:
            for n,ambient in itertools.product((14,12),(30,40)):
                capacity=cfm*.00047194745*1.165*1006
                area=n*(min(widths)+2*height)*span*1e-6
                throat=n*height*min(widths)
                speed=cfm*.00047194745/(throat*1e-6)
                fan=318*(1-cfm/14.8)
                rth=1/(capacity*(1-exp(-.9*h*area/capacity))+1/2.2) if cfm else 1/(.25+.02947*9)
                t=ambient+5+power*rth
                out.append([worn,n,throat,cfm,h,speed,fan,fan/(.5*1.165*speed**2) if cfm else '',
                            ambient,coil,power,rth,t,t+4*coil+3,60-t])
    write('Cooling','worn open_channels throat_mm2 cfm h_W_m2K velocity_m_s fan_linear_Pa K_max_linear inlet_C coil_W source_W K_W case_C coil_plus3_C to60_K',out)
def form():
    lands=read('compact-kit/Lands.csv');forms=read('consolidation/mechanical/Formed.csv')
    out=[]
    for i in forms:
        ref,pin=i['reference'],i['pin']
        r=next(v for v in lands if v['ref']==ref and v['pin']==pin and v['face']=='F.Cu')
        x=77-float(r['u']);y=107+float(r['v'])
        dia=float(r['drill'])
        assert dia==1.4 and y==131.35
        a,b=float(i['max_width_mm']),float(i['max_thickness_mm'])
        bore=1.35
        room=(bore-math.hypot(a,b))/2
        out.append([ref,pin,r['net'],x,y,float(i['lead_center_z_mm']),float(i['inner_bend_r_mm']),b/3.2*100,
                    float(i['centerline_mm']),bore,room,room-.030-.050,room-.03-.15])
    write('TO220','part pin net X Y Z_center R_inside_mm bend_strain_pct neutral_mm min_hole_mm raw_radial_mm after_gauge_mm loose_pitch_mm',out)
    assert len(out)==12
    out=[]
    for a,t in itertools.product((375,120,80),(.95,1,1.05)):
        theta=t*1000/(3*a)
        out.append([a,t,100*(1-t/1.22),100*(1-t/1.32),theta,6*theta,10*theta])
    write('ThermalPad','active_mm2 seated_mm compression_low_pct compression_high_pct bulk_K_per_W at6W_K at10W_K',out)
    out=[]
    for T,low,typ,high in [(0,26783,27348,27913),(25,9900,10000,10100),(60,2952.5,3019.7,3086.8),(70,2171.7,2228,2284.3),(85,1408.5,1451.3,1494.2),(100,941.74,974.26,1006.8)]:
        out.append([T,low,typ,high,3.3*low/(low+10010),3.3*high/(high+9990),(3.3/(10000+typ))**2*typ*1000/3])
    write('Sensors','C min_ohm nominal_ohm max_ohm min_3V3_V max_3V3_V self_heat_K',out)
def windows():
    # Tangent zones only. Trial symmetric limits in mm. Check corners and insulation separately.
    data=[]
    def test(site,nominal,charge,require):
        residual=nominal-charge-require
        data.append([site,nominal,charge,require,residual])
        assert residual>=-1e-8,site
    test('B1 to post per side X',(17.9-17.1)/2,.04+.03+.05,.20)
    test('B1 to post per side Y',(21.7-20.8)/2,.04+.04+.05,.20)
    test('B1 to enamel X',10.90-1.30/2-20.30/2,.03+.04,.02)
    test('B1 to enamel Y',12.80-1.30/2-24.10/2,.03+.04,.02)
    test('I1 radial excess both sides',1.5-1.30-.10,.03*2+.01,.02)
    test('I2 to edge of XZ reservation',15.50-14.30-.65-.15,.03+.02+.05,.25)
    for pitch in (2.5,2.3):
        # Shortest approach on the rear straight, conservative drop of .03 pitch.
        dz=(pitch-.03)/math.hypot(1,(pitch+.03)/11.2)
        test('jog %.2f enamel to enamel'%pitch,dz-2.10,.01,.10)
    test('L2 to top of reserve',74-73.80,.06+.03*3+.02*2,0)
    test('T2 return to core',11.5-10.9,.04+.05,.50)
    write('Sections','feature nominal_mm tolerance_charge_mm minimum_mm residual_mm',data)
def retention():
    # Trial densities in g/cm³. Bare model volume, no credit for cut ferrite or wire radii.
    rho=dict(Core=4.9,Wire=8.96,Gap=1.90,Former=1.30,Film=1.42,Pad=8.96,Guard=1.70,Resin=1.70,Seat=1.90)
    samples=[]
    for r in read(D/'Geometry.csv'):
        v=float(r['volume_mm3'])
        m=v*rho[r['family']]/1000
        samples.append([r['mark'],r['family'],v,rho[r['family']],m])
    write('Mass','part material mm3 density_g_cm3 mass_g',samples)
    mass=sum(t[4] for t in samples)
    assert 250<mass<350
    edges=[]
    for m,acc,f in itertools.product((mass,350),(30,50),(1,.95,.5)):
        load=m*.001*acc*9.80665
        # Trial centred bonded width in X at full depth Y. Axial and transverse are separate cases.
        area=f*55*20.8
        section=area*20.8/6
        direct=load/area
        bend=load*30/section
        edges.append([m,acc,f,load,area,load*30,direct,bend,3*(direct+bend)])
    write('Retention','mass_g g width_fraction load_N area_mm2 moment_Nmm direct_MPa peel_MPa trial_3x_MPa',edges)

if __name__=='__main__':
    magnetics();heat();form();windows();retention()
