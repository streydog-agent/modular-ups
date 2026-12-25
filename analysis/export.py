"""Regenerate Rev D analytical outputs next to this file. Pure Python 3.10+."""
import csv
import itertools
import math
from pathlib import Path
from model import (contact, divider, thresholds, precharge, peak, flow, energy,
                   evaluate, aux)

HERE = Path(__file__).resolve().parent


def save(filename, rows):
    def display(x):
        return f'{x:.9g}' if isinstance(x,float) else str(x)
    with (HERE / (filename+'.csv')).open('w',newline='',encoding='utf-8') as out:
        table = csv.DictWriter(out,fieldnames=rows[0],lineterminator='\n')
        table.writeheader()
        table.writerows({key:display(v) for key,v in row.items()} for row in rows)


def orders():
    # Enumerate both weak sources in every possible position of the 14-piece case.
    yield 'H'
    yield from ('HHL','HLH','LHH','HLH-')
    for a,b in itertools.combinations(range(14),2):
        yield ''.join('L' if i in (a,b) else 'H' for i in range(14))
    yield 'H'*16
    yield 'H'*14+'LL'
    yield 'LL'+'H'*14


def run():
    records = []
    for base in orders():
        for k in range(len(base)+1):
            if k and base[k-1]=='-':
                continue
            order = base if k==0 else base[:k-1]+'-'+base[k:]
            for r in (.35,.50):
                raw = evaluate(order,r)
                screened = raw if raw['within_200mV'] else evaluate(order,r,enforce_path=True)
                row = dict(installed_order=base,omitted_position=k,active_order=order,
                           loop_mohm=r,head_mohm=.40,
                           initial_rise_mV=raw['rise_mV'],initial_loss_W=raw['loss_W'],
                           initial_exceeds_200mV=not raw['within_200mV'],
                           initial_power_budget_W=raw['useful_W'],**screened)
                records.append(row)
    save('dispatch',records)
    grouped = {}
    for row in records:
        key = row['installed_order'], row['loop_mohm']
        grouped.setdefault(key,[]).append(row)
    summary = []
    for (base,r), rows in grouped.items():
        worst = min(rows[1:],key=lambda x:x['useful_W'])
        initial = rows[0]
        summary.append(dict(order=base,loop_mohm=r,head_mohm=.40,
                            original_rise_mV=initial['initial_rise_mV'],
                            rescaled_command_A=initial['command_A'],
                            rescaled_rise_mV=initial['rise_mV'],
                            useful_W=initial['useful_W'],
                            lowest_single_loss_W=worst['useful_W'],
                            limiting_omission=worst['omitted_position']))
    save('order_summary',summary)
    save('auxiliary',[dict(stations=n,feed_position=i,loop_mohm=5,**aux(n,i))
                      for n in (1,3,14,16) for i in range(n+1)])
    far = []
    for total in (41.15,64,70):
        s = [min(total,5*(16-i)) for i in range(16)]
        injections = [x-y for x,y in zip(s,s[1:]+[0])]
        _,d,p = flow(injections,[.0006]*16,0.)
        far.append(dict(first_A=total,sum_A=sum(s),rise_mV=d[-1]*1000,loss_W=p,
                        max_equal_loop_uohm=.2/sum(s)*1e6))
    save('tail_sensitivity',far)
    save('thermistor',[dict(test=tag,bead_ohm=r,q=divider(r),Vdiv_V=3.3*divider(r))
                       for tag,r in [('short',0),('0 C',27348),('25 C',10000),
                                     ('50 C',4158.3),('60 C',3019.7),('open',math.inf)]])
    save('backup_windows',[dict(function=name,edge='rise' if rising else 'fall',
                               top_ohm=top,bottom_ohm=10000,min_V=band[0],max_V=band[1])
                           for name,top in [('UVLO',140000),('OV',604000)]
                           for rising in (True,False) for band in [thresholds(top,rising)]])
    save('precharge',[dict(leak_mA=ma,**precharge(leak=ma/1000))
                      for ma in (0,1,2,3,4,5)])
    faults = []
    for label,u,c,l,knee,sat in [('upper unguarded linear',39,235,68,math.inf,None),
                                ('upper unguarded knee',39,235,68,27,13.6e-6),
                                ('lower no isolation',31.5,470,54.4,math.inf,None)]:
        for i0 in (-10,0,10):
            p,t = peak(u,c*1e-6,l*1e-6,knee=knee,saturated=sat,i0=i0)
            faults.append(dict(model=label,initial_V=u,initial_A=i0,cap_uF=c,
                               inductance_uH=l,series_mohm=25,peak_A=p,peak_us=t*1e6,
                               shunt_peak_abs_V=p*.005))
    save('faults',faults)
    save('boost',[dict(input_V=v,duty=d,ripple_pp_A=v*d/(68e-6*100000),
                       bus_A=min(5,.90*v*10/48))
                  for v in (10,12,24,32) for d in [1-v/49.75]])
    values = []
    def add(section,label,val,unit,basis):
        values.append(dict(section=section,quantity=label,value=val,unit=unit,basis=basis))
    for k,v in contact().items():
        label,_,unit=k.rpartition('_')
        add('06/08',label or k,v,unit if label else 'ratio','2 x 9.98 kOhm, 2 x 1 MOhm, 10 nF, 10 uA. SPI allowance 160 bits')
    for v in (-32,-12,0,12,24,32):
        add('09','VPOST_A',1.65+v/24,'V',f'{v} V differential')
    for i in (0,1,5,10):
        add('09','IBAT_A',.25+.1*i,'V',f'{i} A, A4 on 1 mOhm')
    add('09','input referred code',3.3/4096*24*1000,'mV','ideal 12 bit post ADC')
    add('09','input current code',3.3/4096/.1*1000,'mA','ideal 12 bit A4 ADC')
    add('10','fast nominal',.020/.001,'A','20 mV, 1 mOhm')
    add('10','timer no latch',68e-9*1.2/85e-6*1e3,'ms','68 nF, 1.2 V, 85 uA')
    add('10','timer ideal parallel R',-100000*68e-9*math.log(1-1.2/(100000*85e-6))*1e3,
        'ms','100 kOhm shunt, constant timer current, reset to 0 V')
    add('11','residual with five tau',32*math.exp(-5)*1000,'mV','ideal no load')
    add('11','time with adverse offset',4.4*math.log(32/.07801)+.1,'s','10 mV high reading at 88.01 mV indicated limit and 100 ms hold')
    add('14','local absorption',1e3*energy(.00047,52.5,49),'mJ','470 uF, 49 to 52.5 V')
    add('14','plant pole',.025/(2*math.pi*68e-6),'Hz','25 mOhm and 68 uH')
    add('19','diode pair',2*.75*5,'W','0.75 V per diode and 5 A average')
    add('20','residual energy',energy(100e-9,53)*1e6,'uJ','100 nF, 53 V')
    add('20','residual LC',53*math.sqrt(100e-9/54.4e-6),'A','zero initial, 54.4 uH, 100 nF')
    add('35','ideal hold-up',2*2*.020/(12**2-10.8**2)*1000,'mF','2 W for 20 ms, 12 to 10.8 V')
    add('38','data payload only',100*8*(48*1000+16*(32*50+24*10))/5e6,'percent',
        'v4, 16 nodes, 5 Mbps data only. Excludes arbitration, CRC, stuffing, events, retries and idle')
    add('39','residual LC',31.5*math.sqrt(1e-6/54.4e-6),'A','zero initial, 54.4 uH, 1 uF')
    add('39','additional current',32*5e-6/54.4e-6,'A','32 V, 5 us, 54.4 uH')
    add('41','common path mean',1975/46,'A','46 V, fixed 100 W')
    add('41','common path rms',math.sqrt(1975**2+.5*1875**2)/46,'A','46 V, sinusoidal 120 Hz term')
    add('41','common path peak',(1975+1875)/46,'A','46 V, aligned peak')
    add('41','bank current rms',1875/48/math.sqrt(2),'A','48 V, sinusoidal 120 Hz term')
    add('41','ideal ripple pp',2*1875/(2*math.pi*120*48*.12),'V','48 V and 120 mF, no ESR')
    add('41','droop',energy(.12,48,46)/1975*1000,'ms','1975 W, 120 mF, 48 to 46 V')
    add('41','rejection',energy(.12,50,48)/2944*1000,'ms','2944 W, 120 mF, 48 to 50 V')
    add('41','recovery',energy(.18,48,46)/220*1000,'ms','220 W, 180 mF, 46 to 48 V')
    add('45','local bleed',22000*470e-6*math.log(53/.5),'s','22 kOhm, 470 uF, 53 to 0.5 V')
    add('48','HEALTH',.002*2200,'V','2 mA through 2.20 kOhm')
    add('48','DOCK',.001*3320,'V','1 mA through 3.32 kOhm')
    add('49','copper only',2*.15*17.2e-9/25e-6*1000,'mOhm','cold, 150 mm per pole, 25 mm2')
    add('49','156 mm equivalent',2*.156*17.2e-9/25e-6*1000,'mOhm','at 17.2 nOhm m, each pole replaced by 156 mm of 25 mm2. Illustrative substitute only')
    add('49','equal segment target at 64 A',(0.2-.0004*64)/646*1000,'mOhm','16 positions, worst far loading, 0.40 mOhm head, no uncertainty allowance')
    add('53','degraded contact',70*70*.001,'W','1 mOhm at 70 A')
    add('53','thermal resistance ceiling',30/(200/.88-200),'K/W','200 W out, 88 percent, 30 K allowance, excludes neighboring heat')
    save('anchors',values)
    print(f'Exported {len(records)} order, omission and resistance cases and {len(values)} numerical anchors.')


if __name__=='__main__':
    run()
