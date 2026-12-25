"""Regenerate the illustrated review from the supplied numerical studies."""
import os,io,csv
from pathlib import Path
import numpy as np
from reportlab.pdfgen import canvas
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.lib.utils import simpleSplit
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from control.inner import networks,gain
os.chdir(Path(__file__).parent)
for label,ext in [('R',''),('B','-Bold')]:
    fm.registerFont(TTFont(label,str(Path(matplotlib.get_data_path())/'fonts'/'ttf'/('DejaVuSans'+ext+'.ttf'))))
ink='#122A43'; muted='#496077'; teal='#006E68'; cyan='#2370AB'; orange='#BC4621'; faint='#EDF4F6'; line='#CDDAE1'
W,H=612,792
c=canvas.Canvas('Loop_review.pdf',pagesize=(W,H),invariant=True)
c.setTitle('Loop stability and ripple at maximum load | Battery module L3.1')
c.setAuthor('L3.1 engineering study')
def box(x,t,w,h,color):
    c.setFillColor(HexColor(color));c.rect(x,H-t-h,w,h,fill=1,stroke=0)
def label(x,t,s,size=10,font='R',color=ink,right=False):
    c.setFillColor(HexColor(color));c.setFont(font,size)
    (c.drawRightString if right else c.drawString)(x,H-t,s)
def wrap(t,s,size=10.5,leading=15,x=40,w=532,col=ink,font='R'):
    for piece in simpleSplit(s,font,size,w):
        label(x,t,piece,size,font,col)
        t+=leading
    return t
def title(n,section,heading,sub):
    c.bookmarkPage(str(n));c.addOutlineEntry(heading,str(n))
    box(40,29,27,4,teal)
    label(76,34,'BATTERY MODULE     /     L3.1     +     REV D',8.8,'B',muted)
    label(572,34,section.upper(),8.8,'B',teal,True)
    label(40,78,heading,23,'B')
    end=wrap(103,sub,11,16,col=muted)
    assert end<=149
    box(40,748,532,.8,line)
    label(40,767,'ENGINEERING STUDY     /     NO POWERED RELEASE',8.3,'B',muted)
    label(572,767,f'{n:02d}    /    06',8.3,'B',teal,True)
def section(t,s):label(40,t,s,13,'B')
def note(t,s):
    lines=simpleSplit(s,'B',10.0,500)
    height=14*len(lines)+19
    box(40,t,532,height,'#E7F4F1');box(40,t,3,height,teal)
    end=wrap(t+18,s,10,14,55,500,teal,'B')
    assert t+height<744
    return end
def table(t,widths,rows,sz=9.1,ht=23):
    assert sum(widths)==532
    for j,row in enumerate(rows):
        box(40,t,532,ht,ink if j==0 else (faint if j%2 else '#FFFFFF'))
        left=40
        for k,(val,w) in enumerate(zip(row,widths)):
            font='B' if (j==0 or k==0) else 'R'
            width=fm.stringWidth(val,font,sz)
            assert width<=w-8,(val,width,w)
            label(left+7 if k==0 else left+w-7,t+ht*.5+sz*.33,val,sz,font,'#FFFFFF' if j==0 else ink,k!=0)
            left+=w
        t+=ht
    box(40,t,532,.7,line)
def foot(s):
    end=wrap(719,s,8.4,11,col=muted)
    assert end<=743
    c.showPage()
def fig(t,h,n=1):
    f,ax=plt.subplots(1,n,figsize=(532/72,h/72),dpi=200,layout='constrained')
    for a in np.atleast_1d(ax):
        a.tick_params(length=0,labelsize=8,colors=muted,pad=4)
        a.spines[:].set_visible(False);a.grid(True,c=line,lw=.5);a.set_axisbelow(True)
    return f,ax
def place(f,t,h):
    b=io.BytesIO();f.savefig(b,format='png',dpi=210);plt.close(f);b.seek(0)
    c.drawImage(ImageReader(b),40,H-t-h,532,h)
def read(path):
    with open(path) as fp:return list(csv.DictReader(fp))
def linekey(t,entries):
    for x,color,name in entries:
        box(x,t-4,16,2.3,color);label(x+22,t,name,8.7,'B',ink)

title(1,'Engineering decision','Loop stability and maximum load',
      'The simple inverter model leaves substantial impedance margin. The current-loop compensation and the real inverter input filter still determine whether the system is stable.')
section(158,'Maximum loads used for analysis')
table(172,[134,76,77,83,85,77],[
    ['Configuration','AC load','DC draw','Cap. min.','Max |M|¹','Ripple²'],
    ['3 × 24 V','300 W','475 W','32 mF','0.0400','0.836 V'],
    ['4 × 24 V stress','450 W','662.5 W','32 mF','0.0556','1.202 V'],
    ['12 × 24 V + 2 × 12 V','1,500 W','1,975 W','120 mF','0.0464','1.113 V']])
wrap(284,'¹ Maximum magnitude of the Middlebrook ratio at 48 V with a 200 Hz constant-power load model.  ² Peak-to-peak BUS48 ripple at a 48 V target in a separate sampled simulation with power limits, 20 Hz feedforward and no notch. Neither figure includes inverter switching noise.',9.0,12.8,col=muted)
section(347,'Three decisions before locking the design')
for t,num,head,body in [
 (373,'01','Retune the LM5170-Q1 current loop',
  'The 30.6 nF option gives 47.9° nominal phase margin with an assumed half-cycle delay. Test the 3.3 nF alternatives. The slower 3 kHz design kept the most margin when the sense path added delay.'),
 (459,'02','Measure inverter impedance before widening feedforward',
  'A hypothetical input filter produced a growing 204 Hz oscillation when the load-current filter cutoff rose from 20 to 120 Hz. The source and load were each stable alone. Both analysis methods reproduced the change.'),
 (545,'03','Control the 120 Hz power ripple and brake margin',
  'Rejecting the line-power ripple in the sampled feedback reduced the modeled 1,500 W ripple to 0.884 V peak-to-peak at 48 V. At the allowed high mean, the crest still exceeded the 48.9 V brake threshold.')]:
    label(40,t,num,11,'B',teal);label(69,t,head,11,'B')
    assert wrap(t+18,body,10.3,14.5,69,498)<=t+80
note(630,'Keep power inhibited. With three matched sources, 300 W is the highest modeled steady setting. The 450 W inverter has no 450 W limiter step. The four-source stress case and the larger installation are analytical comparisons.')
foot('Basis    Rev D §§12–17, 23 and 40–41  /  L3.1 commit 648276c  /  80% inverter efficiency plus 100 W fixed allowance. No measured inverter impedance, current-loop response or supervisor firmware was available.')
title(2,'Current regulator','Compensation changes the margin',
      'Each source runs one LM5170-Q1 channel. The three COMP1 values are open in the M11 KiCad study. These candidates use the TI continuous-conduction model and the Rev D plant.')
section(151,'Open-loop response at 68 µH, 25 mΩ and 100 kHz')
linekey(173,[(43,orange,'30.6 nF  /  890 Ω'),(217,cyan,'3.3 nF  /  890 Ω'),(396,teal,'3.3 nF  /  534 Ω')])
f,axs=fig(183,165,2)
freq=np.geomspace(250,25000,1000)
for nm,color in zip(networks,[orange,cyan,teal]):
    g=gain(freq,nm)
    mag=20*np.log10(abs(g))
    phase=np.unwrap(np.angle(g))*180/np.pi
    i=np.argmin(abs(mag))
    for a,y in zip(axs,[mag,phase]):
        a.semilogx(freq/1000,y,color=color,lw=1.9)
        a.plot(freq[i]/1000,y[i],'o',color=color,ms=5.5)
for a,caption,ref in zip(axs,['Gain  /  dB','Phase  /  degrees'],[0,-130]):
    a.axhline(ref,color=muted,ls='--',lw=1)
    a.set_title(caption,fontsize=9,loc='left',color=ink)
    a.set_xlabel('Frequency  /  kHz',fontsize=8,color=muted)
    a.set_xticks([.25,.5,1,2,5,10,25],['0.25','0.5','1','2','5','10','25'])
    a.minorticks_off()
place(f,181,165)
wrap(360,'Dots mark unity gain. The dashed phase line is the −130° boundary for the 50° phase-margin target.',9,13,col=muted)
table(377,[156,65,60,60,96,95],[
    ['R528 / C516 / C517','Cross.','PM','GM','Min. PM','Min. GM'],
    ['890 Ω / 3.06 µF / 30.6 nF','4.07 kHz','47.9°','16.2 dB','11.4°','2.3 dB'],
    ['890 Ω / 3.06 µF / 3.3 nF','4.97 kHz','75.6°','17.5 dB','34.9°','5.4 dB'],
    ['534 Ω / 5.10 µF / 3.3 nF','3.00 kHz','82.6°','22.5 dB','56.9°','10.3 dB']])
wrap(488,'Nominal phase margin (PM) and gain margin (GM) assume half a cycle of extra PWM delay. Without that delay, the first option gives 55.2°. The two rightmost columns include a full cycle of delay, a trial 20 kHz sense pole and plant and gain variation. Actual component limits remain open.',10.2,14.3)
section(555,'Battery-side impedance')
wrap(576,'A fixed current command presents high incremental impedance at low frequency. At C501 the largest modeled feed-to-regulator impedance ratios were 0.929, 0.481 and 0.681, in table order. Their peaks near 3.7 kHz depend on assumed battery leads, capacitor ESR and current-loop response.',10.2,14.3)
note(630,'Start the bench comparison with the 3 kHz candidate. Require measured phase margin ≥50° and gain margin ≥8 dB across pack voltages, temperature and current. Check the U506 sense path, shunt inductance and peak limiting.')
foot('Model    TI LM5170-Q1 SNVSAQ6D, §§7.5 and 9.1.2, equations 24–26 and 29  /  Rev D §14. See control/Inner.csv and Input.csv. The averaged model omits PWM sampling effects beyond the assumed lag.')
title(3,'Source and load','The inverter can change the answer',
      'At BUS48, retain load-current sensing during injection. The minor loop M = Zs / Zin compares source output impedance with inverter input impedance.')
section(150,'Middlebrook ratio with a simple constant-power load')
linekey(172,[(43,cyan,'300 W'),(161,orange,'450 W stress'),(318,teal,'1,500 W')])
f,a=fig(180,153)
tr=read('port/Traces.csv')
for kit,color in [('3H',cyan),('4H stress',orange),('12H + 2L',teal)]:
    sub=[r for r in tr if r['kit']==kit and r['FF_Hz']=='20' and float(r['Hz'])>=.1]
    a.semilogx([float(r['Hz']) for r in sub],[20*np.log10(abs(complex(float(r['M_real']),float(r['M_imag'])))) for r in sub],color=color,lw=2)
a.axhline(0,color=ink,ls='--',lw=1)
a.text(.13,-6,'Unity ratio',color=ink,size=8)
a.set_xlim(.1,500);a.set_ylim(-95,4)
a.set_ylabel('20 log₁₀ |M|  /  dB',fontsize=8,color=muted)
a.set_xlabel('Frequency  /  Hz',fontsize=8,color=muted)
a.set_xticks([.1,1,10,100,500],['0.1','1','10','100','500'])
a.minorticks_off()
place(f,179,153)
wrap(350,'The 48 V reference uses 1 ms transport, a 1 ms sample hold, a 5 kHz actuator and 20 Hz feedforward. The minimum capacitances are 32 and 120 mF. Including fixed overhead, incremental load resistance is −4.85 Ω at 300 W and −1.17 Ω at 1,500 W.',10.2,14.1)
wrap(402,'All 864 simple-load cases had stable partitions and |M| below unity. The largest ratio was 0.109 (−19.3 dB). This sufficient test does not cover unknown resonances. When |M| exceeds one, use the phase, Nyquist winding and standalone pole counts to determine stability.',10.2,14.1)
section(461,'A filter that exposes the sensitivity')
wrap(481,'Add a hypothetical 150 µH, 4 mΩ series path and 4.7 mF capacitor with 5 mΩ ESR at the compact inverter. Use 32 mF at 2 mΩ on BUS48, separate auxiliary draw and 2 ms transport. Only the feedforward cutoff changes below.',10.2,14.1)
table(529,[111,79,112,108,122],[
    ['300 W example','Max |M|','Averaged pole','Sampled pole','Response'],
    ['20 Hz cutoff','4.50','−15.75 /s','−16.85 /s','Decays at 202 Hz'],
    ['120 Hz cutoff','6.06','+9.30 /s','+6.84 /s','Grows at 204 Hz']])
note(619,'Both sides were stable in isolation. The growing mode is a constructed sensitivity case. Measure each loaded inverter’s complex impedance, including its actual input network and operating modes, before choosing the feedforward bandwidth.')
foot('Evidence    port/Ports.csv, Corners.csv and Filters.csv  /  control/Resonance.csv. The table reports real parts of the oscillatory poles. A positive value means growth. The trial filter values do not describe either vendor inverter.')
title(4,'Supervisor','Schedule the PI for each bank',
      'A single controller regulates BUS48. It sends battery-current commands every millisecond. The proposed PI gains refer to total bus current across all enabled sources.')
section(154,'Two starting points for the same 12 Hz target')
table(169,[145,95,85,95,112],[
    ['Bank','Nominal C','Kp, A/V','Ki, A/(V·s)','Effective C'],
    ['Compact','40.8 mF','3.076','46.389','32–50 mF'],
    ['With upgrade pod','136 mF','10.254','154.629','120–160 mF']])
wrap(260,'Set Kp = 2π × 12 × nominal C and the PI zero at 2.4 Hz. Multiplying the requested current by measured bus voltage partly cancels the voltage dependence of source output current. This affects the modeled loop gain.',10.2,14.2)
section(324,'Sampled voltage loop with a constant-power load')
table(340,[153,89,88,94,108],[
    ['48 V example','Crossover','Phase','Gain','Pole radius'],
    ['3 H, 300 W, 32 mF','15.12 Hz','71.8°','20.6 dB','0.982'],
    ['3 H, nominal C','12.03 Hz','71.5°','22.5 dB','0.980'],
    ['14, 1,500 W, 120 mF','13.49 Hz','71.2°','21.7 dB','0.981'],
    ['14, nominal C','12.00 Hz','71.0°','22.6 dB','0.980']])
wrap(474,'Phase and gain columns give margins. Each row uses a 3 kHz actuator, 20 Hz load-current feedforward, 1 ms transport, a 1 ms hold and no notch. Pole radii below one indicate decay. The idealized load has no resonant input filter or clipping.',9.2,13,col=muted)
section(534,'Tolerance and delay checks')
wrap(555,'Across 2,268 matched-bank cases, the minimum margins were 64.5° and 14.8 dB. The crossover varied from 7.47 to 18.33 Hz, extending beyond the 10–15 Hz goal. With a 120 Hz notch and 20 Hz feedforward, 1,134 additional cases retained at least 63.0° and 13.7 dB after rounding.',10.2,14.1)
note(622,'Selecting the wrong gains reduced modeled phase margin to 36.3° or gain margin to 4.29 dB. Verify bank identity and measured capacitance. On loss of the pod, inhibit the system and requalify the configuration before restart.')
foot('Sweep    control/Sampled.csv and Notched.csv  /  0–2 ms transport, gain scale 0.8–1.2, 3 or 5 kHz actuator and three voltages. At 3 ms the command expires. Repeated power points share a lumped plant and cannot resolve individual chain modes.')
title(5,'Sampled regulation','Ripple can trigger the brake',
      'A single-phase 60 Hz load draws power at twice line frequency. The 1 kHz supervisor can react late enough to increase the ripple and exhaust the available source power.')
section(152,'Maximum steady loads at a 48.00 V target')
table(166,[99,91,79,81,97,85],[
    ['AC load','20 Hz FF','Clipped','Notched','Bank RMS¹','Peak²'],
    ['300 W','0.836 V','24%','0.660 V','5.52 A','48.806 V'],
    ['450 W stress','1.202 V','40%','0.990 V','8.29 A','48.969 V'],
    ['1,500 W','1.113 V','16%','0.884 V','27.62 A','48.917 V']])
wrap(277,'Voltages in the two filter columns are peak-to-peak. Clipped is the fraction of 1 ms updates that hit the assumed power ceiling before adding the notch. ¹ Notched bank current at 48 V. ² Notched crest with a 48.48 V target. Minimum C in all cases.',9.1,12.8,col=muted)
section(338,'1,500 W at the upper voltage target, 120 mF')
linekey(358,[(44,cyan,'20 Hz feedforward'),(224,teal,'With 120 Hz notch'),(405,orange,'48.9 V pickup')])
f,a=fig(370,144)
rows=read('control/Trace.csv')
for mode,color in [('lp20',cyan),('notch',teal)]:
    a.plot([float(r['ms']) for r in rows],[float(r['12H2L_'+mode+'_V']) for r in rows],lw=1.9,color=color)
a.axhline(48.9,color=orange,lw=1.2,ls='--')
a.set_ylabel('BUS48  /  V',fontsize=8,color=muted)
a.set_xlabel('Elapsed time  /  ms',fontsize=8,color=muted)
a.set_xlim(0,25);a.set_ylim(47.8,49.08)
place(f,366,144)
wrap(527,'The notch filters both measured voltage and load current in software. It eliminates clipping in the ideal 60 Hz test. Independent protection remains unfiltered. The graph projects the voltage that would occur with the brake inactive. Crossing pickup requires a new protection analysis.',10.1,14)
wrap(580,'These runs use a 3 kHz actuator, 1 ms transport, 25 ms antiwindup and the roster’s lower delivery bound as a trial ceiling. At minimum C the 1,500 W run requests 2,527 W against 2,444 W available at that bound. Actual clipping depends on the source profiles and dispatch.',10.1,14)
note(635,'At 48.48 V the bank has only 0.42 V to pickup. With 2.438 mΩ ESR, ideal 120 Hz rejection requires about 125.3 mF just to reach the boundary. Reserving 50 mV raises that estimate to 143.4 mF. Recheck precharge and steps before increasing storage.')
foot('Evidence    control/Periodic.csv and Trace.csv  /  Rev D §41. Assume 1,875 W oscillatory power at 1,500 W AC. The sizing estimate uses Vpeak − Vmean ≈ (1,875 / Vmean) × |ESR + 1/(j 2π 120 C)|. The 50 mV reserve is illustrative.')
title(6,'Switching and verification','Local ripple still matters',
      'Free-running sources can align temporarily. C502 absorbs much of each pulsed output before the OR diode. The head sees a different waveform from the one at a switching leg.')
section(154,'Switching stress at 90 kHz, 54.4 µH and 48 V')
table(169,[123,82,87,70,88,82],[
    ['Source group','Mean IL','IL p-p','IL peak','C502 RMS','Total pk¹'],
    ['300 W  /  3 H','7.50 A','2.50 A','8.75 A','3.75 A','26.25 A'],
    ['450 W  /  4 H','7.84 A','2.50 A','9.09 A','3.92 A','36.38 A'],
    ['1,500 W  /  12 H','7.19 A','2.51 A','8.45 A','3.60 A','117.50 A'],
    ['+ 2 L in same kit','7.19 A','1.75 A','8.07 A','2.99 A','included']])
wrap(302,'H = 24 V, L = 12 V. Equal mean current with 88% net efficiency. C502 assumes smooth export. ¹ Sum of simultaneous D503 pulse peaks before local storage, distinct from the trunk current. At the 9.1 A tracking extreme, modeled C502 stress reaches 4.57 A RMS.',9.1,12.8,col=muted)
section(361,'How much reaches BUS48')
wrap(382,'At 300 W a trial 470 µF local capacitor with 20 mΩ ESR and 10 nH ESL gives 141 mV peak-to-peak at the head. A 4.7 µF effective ceramic bypass reduces that to 23 mV. The modeled branch peak remains 5.01 A in both cases, at the 5 A design limit. Validate the sensing bandwidth.',10.2,14)
wrap(435,'At 1,500 W some phases force the linear model to predict negative OR-diode current. The diode would turn off. A nonlinear model or measurement is required to bound the resulting ripple. A trial second bulk path plus bypass gives 15 mV peak-to-peak under continuous conduction.',10.2,14)
section(501,'Tests that would change the decision')
for t,num,body in [
 (524,'1','Identify the bank and measure its complex impedance. Check the voltage loop on each roster using actual delay, sensor filters, source limits and dropout. The 1 ms update interval alone does not establish latency.'),
 (582,'2','Measure both port impedances and phase with a current-limited emulator. Retain the intended load-current measurement at the cut. Check the 120–205 Hz region, droop, recovery, load rejection and loss of the upgrade bank.'),
 (640,'3','Capture local, branch, bank and inverter currents together over slow phase beats. Verify 46–50 V at all taps, ≤1.2 V peak-to-peak, recovery within 100 ms and no repeated braking. Interleaving can reduce switching ripple but cannot establish loop stability.')]:
    label(40,t,num,11,'B',teal)
    assert wrap(t,body,10.0,13.8,61,510)<=t+56
foot('Evidence    switching/Legs.csv, Pulses.csv, Network.csv and Combined.csv. Layout parasitics and edge speeds are assumed. No approval for procurement, fabrication or powered testing follows from these calculations.')
c.save()
