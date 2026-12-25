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
os.chdir(Path(__file__).resolve().parents[1])
for label,ext in [('R',''),('B','-Bold')]:
    fm.registerFont(TTFont(label,str(Path(matplotlib.get_data_path())/'fonts'/'ttf'/('DejaVuSans'+ext+'.ttf'))))
ink='#122A43'; muted='#496077'; teal='#006E68'; cyan='#2370AB'; orange='#BC4621'; faint='#EDF4F6'; line='#CDDAE1'
W,H=612,792
c=canvas.Canvas('L32_Review.pdf',pagesize=(W,H),invariant=True)
c.setTitle('Synchronized branch design and verification | Battery module L3.2')
c.setAuthor('L3.2 engineering study')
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
    label(76,34,'BATTERY MODULE     /     L3.2     +     REV D',8.8,'B',muted)
    label(572,34,section.upper(),8.8,'B',teal,True)
    label(40,78,heading,23,'B')
    end=wrap(103,sub,11,16,col=muted)
    assert end<=149
    box(40,748,532,.8,line)
    label(40,767,'ENGINEERING STUDY     /     NO POWERED RELEASE',8.3,'B',muted)
    label(572,767,f'{n:02d}    /    07',8.3,'B',teal,True)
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

def para(t,s,tmax,size=10.2,lead=14.4):
    end=wrap(t,s,size,lead)
    if end>tmax+2:print('check spacing',t,end,tmax,s[:40])
def render(name,x,t,w):
    im=ImageReader('mechanical/review/'+name+'.png')
    a,b=im.getSize()
    h=w*b/a
    c.drawImage(im,x,H-t-h,w,h)
    return h
def block(t,name,s,end):
    section(t,name)
    para(t+22,s,end)
def metric(x,t,n,d):
    label(x,t,n,18,'B',teal);label(x,t+16,d,8.5,'B',muted)
def small(x,y,s,w):
    return wrap(y,s,9.7,14,x,w,ink)
title(1,'Design decision','Synchronized 48 V battery modules','Three removable sources share one isolated reference. Each retains its own boost controller, current protection, cooling and shutdown path.')
render('Row',40,144,532)
label(40,398,'DEPLOYED     /     450 W AC MODULE      +      CONTROLLER      +      3 SOURCES      +      TAIL',8.6,'B',muted)
metric(40,444,'6 A RMS','CONTINUOUS PATH')
metric(180,444,'8 A','REPETITIVE PEAK')
metric(308,444,'240 W','MEAN PER BRANCH')
metric(446,444,'19.835 L','PACKED KIT')
block(503,'What changes in service','The current ratings give switching ripple and transients more room. At 46 V the 240 W ceiling still limits mean export to 5.22 A before protection margins. At 48 V it limits export to 5 A. Trial schedules cap input at 216 W through 24.4 V and 208 W above it. Unverified source profiles stay disabled.',588)
para(592,'The compact kit retains the 450 W inverter. Its available AC power depends on the batteries. The mixed 24 / 18 / 12 V example projects a 200 W setting. The separate 1,500 W inverter takes the same controller and an expanded chain.',644)
note(649,'Engineering hold. Keep the hardware inhibited. The models support the architecture. Physical interruption, cooling, sensing and gate timing still need qualification.')
foot('KiCad 9 hierarchies, FreeCAD assemblies, STEP, RTL and offline studies included. The illustrations show design envelopes. Batteries and leads are omitted in this view.')
title(2,'Power path','Where the current goes','Apply all three ratings to the protected high-side path after the local reservoir. The inductor and the battery cable see different currents and need their own limits.')
render('Branch',40,143,250)
label(312,159,'LOCAL STORAGE AND BRANCH',9.4,'B',teal)
small(312,182,'The high-side node feeds two bulk capacitors and six ceramic positions. D504 blocks reverse energy toward the converter. R502 measures output through the branch.',255)
small(312,268,'K501, F501, J104 and the tee fuse F1101 follow the measurement point. The relay needs independent verification that its contacts really opened.',255)
label(40,357,'SOURCE CORE     /     ALLOCATION ONLY',8.2,'B',muted)
table(378,[117,200,215],[
('Block','Candidate','Reason for qualification'),
('L501','68 µH, custom E55 N87, 22 turns','≥54.4 µH hot under bias, gap and fringing'),
('Q502 / Q503','TI CSD19536KCS, 100 V','Drive loss, recovery and overshoot'),
('D503 / D504','ST STPS30100ST, 100 V','Leakage, tab insulation and heat'),
('C502 / C503','2 × Nichicon UHW2A471MHD','470 µF each, match impedance and paths'),
('R502 / U505','WSK2512 2 mΩ + INA241A4','Compensate shunt and trace inductance'),
('J104','Phoenix 1757019 + 1757242','12 A nominal, verify heat and retention'),
('K501','Omron G9EJ series, DC12','No mirror pole. Isolation proof open'),
('F501 / F1101','Eaton PV-10A10F, 10 A','Verify DC interruption from both ends')],8.85,23)
block(618,'An 8 A crest has a duty limit','A rectangular pulse from zero to 8 A at 56.25% duty gives 4.50 A mean and 6.00 A RMS. At 46 V that is 207 W. Raising the duty to reach 240 W gives 6.46 A RMS and violates the continuous target. An independent peak trip can stop either waveform.',705)
foot('Sources and part numbers in thermal/Parts.csv, thermal/Sources.csv and protection/Sources.csv. See M05, M11 and M12 in electrical/Battery_L32.pdf. No parts are released for order.')
title(3,'Clock architecture','One reference, fixed phase slots','The head broadcasts a differential 100 kHz clock through a dedicated contact set. All sources listen. The existing CAN pair and safety contacts retain their functions.')
render('Dock',40,141,260)
label(315,158,'ISOLATED FOUR-CONTACT LINK',9.2,'B',teal)
small(315,182,'Floating 5 V, A, B and return pass straight through each source. The head and tail terminate A/B at 120 Ω. The tail leaves both supply pins vacant.',253)
small(315,264,'Each ISO1450 receiver feeds a local MachXO2 with a 100 MHz time base. A 250 ns pulse drives LM5170-Q1 SYNCIN. SYNCOUT and a separate watchdog must agree before enable.',253)
section(377,'Three sources at 120° spacing')
# True tick widths for two cycles, with the second slot missing on cycle two.
for i,(who,delay) in enumerate([('1     0°',0),('2   120°',333),('3   240°',667)]):
    t=413+26*i
    label(40,t,who,9,'B')
    for j in range(2):
        x=113+224*j
        box(x,t-2,220,1,line)
        xp=x+delay*.22
        if i==1 and j==1:
            label(xp,t-5,'vacant',8.4,'B',orange)
        else:
            box(xp,t-13,5.5,12,teal if j==0 else cyan)
label(112,492,'0 µs',8.5,'B',muted);label(336,492,'10 µs',8.5,'B',muted);label(558,492,'20 µs',8.5,'B',muted,True)
para(516,'The diagram illustrates slot retention after loss. A battery dropout leaves a gap while the system trips. No survivor inherits that phase or increases output. Changes to station order or count require isolated configuration, cold proof and manual reset.',573)
block(584,'Timing evidence','The logic requires 64 settling cycles and 16 valid feedback pulses. The 14-source order advances five slots per station. At 16 positions a provisional 257 ns spread leaves 368 ns between rising edges. Seven simulated fault sequences latched correctly.',652)
note(657,'Default configuration is disabled. Measure actual gate phase, pre-enable feedback, receiver loading and watchdog timeout before accepting the clock design.')
foot('S18, M18 and M13 in the KiCad hierarchy. See clock/README.md, Profiles.csv, Timing.csv, phase.v and Verification.txt. The illustration omits the common delay and shows reference pulses only.')
title(4,'Ripple and stability','Peak current with fixed phase slots','The coupled network includes mixed battery voltages, local capacitors, branch impedance and the resistance and inductance of each chain segment. Test each battery omission in place.')
section(155,'Maximum output-branch current in the harmonic model')
linekey(180,[(40,teal,'Locked slots'),(171,cyan,'Arbitrary phase bound'),(372,orange,'Earliest peak trip')])
waves=read('protection/Waves.csv')
skew=read('checks/Skew.csv')
groups=[('rated','100 kHz   /   load'),('stress','90 kHz   /   stress'),('pll_low_R','75 kHz   /   low R'),('cold','90 kHz   /   cold*')]
def point(k,ph,field):
    return max(float(r[field]) for r in waves if r['condition']==k and r['phases']==ph and r['OR_positive']=='True' and r['correction']=='trim')
for i,(k,desc) in enumerate(groups):
    y=207+i*38
    label(40,y+7,desc,9.3,'B')
    for j,ph in enumerate(['slots','free']):
        peak=point(k,ph,'peak_A')
        box(165,y-7+j*13,peak*47,9,[teal,cyan][j])
        label(161+peak*47,y+.6+j*13,f'{peak:.2f} A',7.8,'B','#FFFFFF',True)
for i in range(25):box(165+6.867*47,193+i*6,1.25,3.5,orange)
label(165,360,'0 A',8.2,'B',muted);label(541,360,'8 A',8.2,'B',muted,True)
para(383,'* At 95 mΩ per bulk capacitor, only 12 of 25 arbitrary-phase envelopes retain forward conduction. The other 13 require a nonlinear diode model. Cold operation stays on hold. The free-phase bound combines worst contributions that may occur at different times.',436,9.7,13.8)
section(454,'Current margin with clock spread')
maxima=[max(float(r[k]) for r in skew if r['condition']=='stress') for k in ['peak_A','RMS_bound_A']]
table(470,[152,119,126,135],[('46 V stress','Largest result','Path target','Headroom')]+[(k,f'{v:.3f} A',f'{m:.3f} A',f'{m-v:.3f} A') for k,m,v in zip(['Peak','Continuous RMS'],[8,6],maxima)],9.6,23)
para(562,'These 90 kHz stress tests use 33 mΩ cans and 70 mΩ branches. The three timing patterns apply zero and ±257 ns between odd and even positions. The 94% upper efficiency assumption needs verification. Protection takes no credit for cancellation.',618)
block(630,'Control-loop check','All 95 sampled linear models decayed. The largest pole magnitude was 0.9914 rounded up. The minimum flat-load phase and gain margins were 68.8° and 20.2 dB. Verify with measured impedances, actual control delays and the intended inverter.',704)
foot('See protection/Waves.csv and checks/Skew.csv, Stability.csv and modes.py. The study excludes saturation, nonlinear commutation, pulse skipping and unmeasured converter and inverter dynamics.')
title(5,'Removal and protection','Trip all branches on loss','The proposed sequence removes PWM and inverter permission through hardware. It leaves a missing phase vacant and latches the system off until verified isolation and a new cold start.')
section(153,'Static thresholds with adverse component error')
table(169,[116,122,111,183],[('Channel','Earliest','Latest','Dynamic requirement'),
('Positive peak','6.867 A','7.309 A','Keep crest below 8 A'),
('Reverse','−0.681 A','−0.823 A','Test leakage and bias loss'),
('RMS','4.649 A','5.966 A','Verify bandwidth and delay'),
('Mean power','220.33 W','238.47 W','Bound covariance to 1.25 W')],9.35,23)
para(309,'The power guard uses a 0.98 ms filter and a linear approximation over 46–50.5 V. At a 31.5 V source and 46 V bus, the 216 W test reached 4.692 A RMS. Reducing the schedule to 208 W gives 4.522 A. Shunt compensation and calibration remain mandatory.',365)
section(381,'Opposite shutdown extremes at 47.90 ± 0.12 V mean')
bus=read('checks/Bus.csv');rej=read('checks/Rejection.csv')
data=[('Chain and AC stress','Time to 46 V','To brake¹','To 49.8 V¹')]
for tag,cap in [('A','3 mixed  /  200 W'),('D','3 high  /  300 W'),('B','5 mixed  /  450 W'),('C','14 mixed  /  1,500 W')]:
    hold=next(float(r['hold_to46_ms']) for r in bus if r['case']==tag and r['max_mean_V']=='48.02')
    margins=[float(r['margin_J']) for r in rej if r['case']==tag and r['top_mean_V']=='48.02' and r['lost']=='0']
    data.append((cap,f'{hold:.3f} ms',*[f'{x:+.3f} J' for x in margins]))
table(397,[191,115,105,121],data,9.4,22)
para(530,'¹ With all drive lost, demand at its crest must stop within 1 ms. With load lost first, assume all drive stops within 100 µs and every local store can discharge. Negative margin at 48.9 V means brake action may be necessary. Confirm energy, actual latency and remote tap voltage.',600,9.9,14)
note(609,'A local reservoir alone can drive about 708 A into a 70 mΩ, 0.1 µH fault. PWM shutdown cannot interrupt that path. Prove both DC fuses, relay isolation, bus protection and energy absorption before power.')
foot('See protection/Limits.csv, Speed.csv, Faults.csv and checks/Bus.csv and Rejection.csv. These are conservative separate tests. Neither a maximum transient voltage nor uninterrupted AC has been demonstrated.')
title(6,'Cooling and storage','The passive enclosure misses the target','A roof inlet, monitored 40 mm fan and rear duct with fourteen channels fit inside each source. Heat removal depends on installed airflow through the channel bank.')
render('Source',40,141,251)
label(310,158,'WORST COMPOSITE HEAT',9.2,'B',teal)
label(310,198,'41.86 W',25,'B')
small(310,222,'The source budget includes the power stage, a 64 A pass-through stress, controls, relay, fan and supply losses. The composite combines independent maxima.',253)
small(310,302,'Use the fan tachometer, through-flow sensor and temperature windows together. Any missing proof blocks the drive.',253)
section(373,'Predicted temperatures at 30 °C inlet')
air=[r for r in read('checks/Airgate.csv') if r['case']=='Q' and float(r['cfm'])<=6]
data=[('Flow','Film h¹','Body rise','Relay','FET','Magnetic','Result')]
for r in air:
    data.append((('Stall' if r['cfm']=='0' else r['cfm']+' CFM'),r['assumed_h_W_m2K'],f"{float(r['body_rise_K']):.1f} K",*[f'{float(r[k]):.1f} °C' for k in ['relay_C','fet_C','magnetic_C']],('Trial pass' if r['pass_case']=='True' else 'Fail')))
table(390,[77,60,85,76,72,85,77],data,9,23)
para(527,'¹ Assumed heat transfer in W/m²K. At 5 CFM and h = 55, the body retains 2.81 K to its 30 K rise limit. Require measured flow of at least 5 CFM and thermal resistance at most 0.65 K/W, plus all hot-spot tests. Free-air and blocked fan ratings cannot prove these values.',586,9.9)
block(605,'Capacitor current sharing is critical','With low impedance and arbitrary phase at 75 kHz, the hotter can has 0.113 A of ripple margin at a 52/48 split. A 55/45 split exceeds the limit by 0.036 A. Verify both paths over tolerance, aging and temperature. Change the bank or reduce demand if sharing fails.',706)
foot('M14 uses a Sanyo Denki 9GA0412P6G001 candidate. See checks/Airgate.csv and Cooling.csv, thermal/Ripple.csv and thermal/Stress.csv. Extreme stall temperatures are warning extrapolations.')
title(7,'Configuration and release','What fits and what it can supply','The 314 × 282 × 224 mm travel kit holds the controller, three sources, compact inverter, three harnesses with six clamps, insulation covers and the end cap. Batteries travel separately.')
render('Layers',40,141,217)
label(276,158,'FREECAD AND STEP',9.2,'B',teal)
small(276,183,'All four assemblies passed nominal solid checks and reloaded in both formats. With 0.6 mm added to each overall dimension, the case reaches 19.968 L. An increase of 0.8 mm each exceeds 20 L.',288)
small(276,275,'Keep the loaded case inside the smaller gauge. Verify tray motion, seal force, cable bends and the reduced electronics bays. The upgrade module and its additional bank travel separately.',288)
label(40,418,'EXPLODED PACKING ORDER',8.2,'B',muted)
section(451,'Projected AC settings after cold qualification')
table(467,[193,109,115,115],[('Loaded battery mix','Intact, 88%','One lost¹','Intact, 80%'),
('3   /   24, 18, 12 V','200 W','0–100 W','100 W'),
('3   /   24 V each','300 W','100 W','200 W'),
('5   /   3 × 24, 18, 12 V','300 W','300 W','300 W'),
('14   /   12 × 24, 2 × 12 V','1,500 W','1,500 W','1,380 W')],9.2,21)
para(594,'¹ After shutdown, isolation and a fresh reset at assumed 88% net source efficiency. Losing a 24 V pack in the expanded row leaves just 0.20 W of modeled DC margin after reserve. Do not credit this as a reliable 1,500 W contingency rating.',649,9.8,14)
note(657,'Next release gate. Verify the sensing, clock and air path on isolated fixtures. Close the bank fault, isolation and brake tests before any energized system trial.')
foot('See dispatch/Dispatch.csv and Veto.csv. All settings are projections. The current service table has no 450 W step. Actual authorization is zero. KiCad symbols remain excluded from board transfer.')
c.save()
