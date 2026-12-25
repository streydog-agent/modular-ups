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
os.chdir(Path(__file__).parent)
for label,ext in [('R',''),('B','-Bold')]:
    fm.registerFont(TTFont(label,str(Path(matplotlib.get_data_path())/'fonts'/'ttf'/('DejaVuSans'+ext+'.ttf'))))
ink='#122A43'; muted='#496077'; teal='#006E68'; cyan='#2370AB'; orange='#BC4621'; faint='#EDF4F6'; line='#CDDAE1'
W,H=612,792
c=canvas.Canvas('Multisource_review.pdf',pagesize=(W,H),invariant=True)
c.setTitle('Mixed sources, phase control and battery loss | Battery module L3.1')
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
def fmt(a,x,y=None):
    a.set_xlabel(x,fontsize=8,color=muted)
    if y:a.set_ylabel(y,fontsize=8,color=muted)
def sel(rows,**kw):
    return [r for r in rows if all(r[k]==str(v) for k,v in kw.items())]
def cols(rows,*fields):
    return [np.array([float(r[k]) for r in rows]) for k in fields]
title(1,'Decision brief','Mixed batteries on one 48 V bus',
      'Keep one voltage regulator and independent current loops. Retain the option to interleave the boost stages for ripple control, especially in the 1,500 W expansion.')
section(153,'Operating points and loss of one battery')
table(169,[174,80,86,94,98],[
 ['Head to tail','AC test','DC load','A per pack','After loss¹'],
 ['A    24, 18, 12 V','200 W','350 W','7.37 A','0–100 W'],
 ['B    3 × 24, 18, 12 V','450 W²','662.5 W','7.38 A','300 W'],
 ['C    12 × 24, 2 × 12 V','1,500 W','1,975 W','7.19 A','1,500 W']])
wrap(280,'¹ Projected AC settings after isolation, a fresh budget and reset. Assume 0.35 mΩ paired links and zero added uncertainty. ² The three-pack kit cannot supply 450 W. We used five sources for that stress test. The compact limiter tops out at 300 W. The 18 V profile is assumed.',9.1,12.6,col=muted)
for t,num,head,body in [
 (350,'01','The averaged loop is well damped in the nominal cases',
  'All 19 nominal equilibria had decaying sampled poles. Six other removal cases require more than 9 A per surviving battery. A synthetic resonant inverter filter also produced a growing 203 Hz mode with wide feedforward.'),
 (439,'02','Clock phase matters for current stress',
  'At 1,500 W, sequential interleaving cut the modeled bus ripple envelope but increased head RMS current. Changing the phase order reduced both. In an adverse recovery snapshot a free-running branch reached 5.41 A versus 4.55 A with fixed sequential phases.'),
 (538,'03','Power reserve determines what can stay connected',
  'At 200 W the three-source kit cannot sustain the load after any single loss. The fourteen-source example has enough steady capacity, but the trip sequence, bank voltage and physical order still limit the design.')]:
    label(40,t,num,11,'B',teal);label(69,t,head,11,'B')
    end=wrap(t+19,body,10.2,14.4,69,500)
    if end>t+82:print('cover spacing',t,end)
note(626,'Keep the L3.1 loss latch. Freeze increases, remove permissions and require isolation proof and a cold restart. All transfer examples are hypothetical. No measured inverter impedance, switching waveform or trip timing is available.')
foot('Study basis    Rev D §§12–17, 23, 38, 40–42 and 49   /   L3.1 baseline 648276c. The supplier controllers, clock wiring and battery profiles are unqualified. Nothing in this package authorizes live removal or powered use.')

title(2,'Coupled stability','What the head measurement misses',
      'The model resolves each pack, lead, inductor, current regulator, local capacitors, branch and common path. The supervisor samples the bus and commands all active sources at 1 kHz.')
section(151,'Closed-loop results at 48 V')
table(167,[134,93,104,100,101],[
    ['Nominal case','Crossover','Phase margin','Gain margin¹','Pole radius'],
    ['A    200 W','13.61 Hz','70.77°','19.87 dB','0.98036'],
    ['B    450 W stress','12.99 Hz','69.56°','20.44 dB','0.98027'],
    ['C    1,500 W','12.05 Hz','69.58°','21.20 dB','0.97982'],
    ['C    Position 1 lost','12.09 Hz','69.55°','21.17 dB','0.97986']])
wrap(301,'¹ Positive gain increase at the aggregate command cut. Use 3 kHz current-loop compensation, 1 ms transport plus hold, 20 Hz load feedforward and 120 Hz notches. The nominal model uses one 470 µF output capacitor per station. The two-capacitor sensitivity in C gives 69.27° intact.',9.1,12.8,col=muted)
section(359,'A decaying 2.95 kHz mode in the two 12 V branches')
linekey(381,[(44,cyan,'Position 13'),(196,orange,'Position 14'),(335,teal,'All branches summed')])
from modes.modes import Plant
from scipy.linalg import eig
m=Plant('C')
poles,ev=eig(m.A)
idx=np.argmin(abs(poles-(-10831.37+2j*np.pi*2949.532)))
j=m.branch@ev[:,idx];j=j/j[12]
t=np.linspace(0,.5,401)
shape=(j[:,None]*np.exp(poles[idx]*t/1000)).real
assert .017<abs(j.sum())/sum(abs(j))<.019
f,a=fig(393,148)
for x,col in [(shape[12],cyan),(shape[13],orange),(shape.sum(0),teal)]:
    a.plot(t,x,color=col,lw=1.9)
a.set_xlim(0,.50);a.set_ylim(-1.05,1.05)
fmt(a,'Time after unit modal excitation  /  ms','Normalized current')
place(f,390,148)
para(556,'These currents are 178.94° apart. The head sees only 1.81% of the sum of all fourteen branch current magnitudes. This mode decays with damping ratio 0.505. It could be difficult to see in BUS48 telemetry alone.',610)
note(617,'Carrier phase drops out of the averaged equations. With component spread, changing only the clock-dependent lag from free-running to locked changed minimum damping by less than 0.00049. Probe branch currents as well as BUS48.')
foot('Evidence    modes/Coupled, Modes, Spread, Matrices and Impedance.csv. Peak differential impedance singular values were 26.94 mΩ sampled and 30.89 mΩ with fixed commands. The drawing shows one eigenvector, normalized to branch 13.')
title(3,'Switching comparison','Phase order changes the result',
      'Adjacent converters share more of the path to the head. Assigning adjacent sources to widely separated clock phases can reduce the current carried by that path.')
section(151,'Before removal at 48 V, 90 kHz and 54.4 µH')
table(169,[141,124,122,145],[
    ['Case and timing','Head ripple RMS','Bus ripple p-p','Branch peak'],
    ['A    Free-running','0.692 A','23.35 mV','4.76 A'],
    ['A    Sequential','0.373 A','13.25 mV','4.70 A'],
    ['B    Free-running','0.668 A','24.25 mV','5.11 A'],
    ['B    Sequential','0.467 A','9.32 mV','4.65 A'],
    ['C    Free-running','0.322 A','15.38 mV','4.51 A'],
    ['C    Sequential','0.427 A','5.24 mV','3.78 A'],
    ['C    Five-slot spacing','0.170 A','4.84 mV','3.95 A']],ht=21.3)
wrap(358,'Free-running RMS assumes independent phases. Free peak and peak-to-peak figures bound arbitrary phases and can combine extrema from different alignments. Each locked row uses one repeating waveform. All numbers cover converter switching only.',9.2,13,col=muted)
section(419,'C   /   Two ways to assign fourteen clock slots')
for y,step,name,color in [(453,1,'Sequential',cyan),(493,5,'Five-slot',teal)]:
    label(40,y,name,9.7,'B',color)
    for i in range(14):
        slot=(i*step)%14
        xx=136+i*31.2
        box(xx,y-17,28.9,24,faint)
        box(xx,y-17,28.9,2.6,color if i<12 else orange)
        label(xx+(8.4 if slot<10 else 5.2),y,str(slot),10.4,'B',ink)
wrap(520,'Read left to right from physical position 1 at the head to position 14 at the tail. Each number is the low-side turn-on slot, measured in 360°/14 increments. The last two sources are 12 V. Physical battery order stays fixed.',9.0,13,col=muted)
para(575,'Stepping five slots at a time lowers head RMS by 47% relative to the independent-phase estimate. Sequential spacing instead increases RMS by 33% but gives the lower branch peak. Unlocking position 2 in the five-slot case raises its bus ripple envelope to 9.15 mV p-p.',625)
note(634,'All rows assume a 4.7 µF effective bypass per source. A and B use one 470 µF bulk each. C uses two per source because free phases can cause diode cutoff with one. The extra 6.58 mF requires new precharge and packaging checks.')
foot('Evidence    phases/Switching, Unlock and Refined.csv. The 90 kHz comparison holds switching frequency and parasitics equal. Independent frequency offsets, 100 ns skew, missed slots and clock collisions are separate sensitivities.')

title(4,'Battery loss','When a battery stops delivering',
      'These curves ask what would happen if the surviving converters were allowed to take over. The through-conductors and capacitor bank remain connected. The lost branch delivers zero.')
section(151,'Loss of the first 24 V battery at peak load power')
linekey(175,[(44,orange,'A   /   200 W'),(210,cyan,'B   /   450 W'),(380,teal,'C   /   1,500 W')])
f,a=fig(184,178)
trace=read('loss/Trace.csv')
for name,ac,color in [('A',200,orange),('B',450,cyan),('C',1500,teal)]:
    xx,yy=cols(sel(trace,case=name,after_AC_W=ac),'t_ms','V')
    a.plot(xx,yy,color=color,lw=1.8)
a.axhline(46,color=orange,ls='--',lw=1)
a.set_xlim(0,60);a.set_ylim(45.88,48.75)
fmt(a,'Time after loss  /  ms','BUS48  /  V')
place(f,185,176)
wrap(378,'Example traces start at a 48 V target with the battery lost immediately after sampling. Rescale at the next sample and apply 1 ms transport. Curves stop at 46 V. Both clock choices share the averaged response. The table below changes the reference and sweeps loss timing.',9,12.6,col=muted)
section(436,'Low-reference stress at 47.52 V')
table(451,[95,142,143,152],[
    ['Same load','24 V removed','18 V removed','12 V removed'],
    ['A   /   200 W','16.17 ms to 46 V','27.90 ms to 46 V','103.44 ms to 46 V'],
    ['B   /   450 W','28.15 ms to 46 V','46.84 V minimum','46.90 V minimum'],
    ['C   /   1,500 W','47.01 V minimum','Absent','47.04 V minimum']],ht=22)
para(561,'The minimum values cover 200 ms. B without 18 V needs 8.962 A per survivor, leaving less than 0.10 A for tracking error. B without 12 V lacks the required reserve. Neither supports the 450 W test load under the full budget.',614)
note(622,'A loses regulation after every omission. With the 24 V battery gone, the 18 V and 12 V sources can guarantee only 235 W against 350 W DC demand. Changing the clocks cannot replace the missing 115 W.')
foot('Evidence    loss/Fine, Trace, Capacity and Transfer.csv. The fine replay uses 48 ripple angles × 5 command offsets. The 47.52 V reference is an edge sensitivity. Quantization puts the pre-loss mean about 1 mV below the band.')
title(5,'Recovery and phase','Peak current during redistribution',
      'Case C loses position 1. After a delay, let the PI restore power. Compare switching pulses at the same voltage and current on each recovery path.')
section(152,'Worst branch at selected recovery instants')
linekey(177,[(43,orange,'Free phase envelope'),(228,cyan,'Sequential'),(367,teal,'Five-slot spacing')])
rec=read('checks/Recovery.csv')
f,a=fig(184,156)
for name,color in [('free',orange),('slots',cyan),('stride',teal)]:
    xx,yy=cols(sel(rec,case='C',mode=name),'lag_ms','max_A')
    a.plot(xx,yy,color=color,lw=1.8,marker='o',ms=4)
a.axhline(5,color=ink,lw=1,ls='--')
a.text(17.4,4.91,'5 A branch limit',size=8,color=ink)
a.set_xticks([0,3,10,25]);a.set_ylim(4.06,5.55)
fmt(a,'Extra delay before increasing current  /  ms','Peak branch current  /  A')
place(f,185,156)
wrap(359,'Snapshots near peak battery current at a 47.52 V target. Both fixed schedules leave a vacant slot. Delays represent a freeze with fresh commands. A stale 3 ms command must already be denied. Lines connect distinct trials.',9,12.7,col=muted)
para(417,'With no extra delay, a free-running branch reached 5.013 A. With 25 ms added, the model reached 8.471 A per battery at 46.833 V. One phase pattern put branch 8 above 5 A for 1.64 µs per 11.11 µs cycle and reached 254 W. Comparator response is unknown.',469)
section(484,'After settling at 1,500 W and 48 V')
table(500,[165,107,115,145],[
 ['Across all 14 losses','Head ripple RMS','Bus ripple p-p','Branch peak'],
 ['Free-running','0.356 A','16.59 mV','4.88 A'],
 ['Sequential, fixed','0.476 A','5.88 mV','4.19 A'],
 ['Five-slot, fixed','0.321 A','6.63 mV','4.33 A'],
 ['Re-spaced, sequential','0.470 A','6.01 mV','4.12 A']],ht=21)
note(626,'Keep surviving phase assignments fixed through a loss. Re-spacing yields little reduction in peak current here and can disturb the clock. These are static comparisons. No live transfer is approved.')
foot('Evidence    checks/Recovery.csv and phases/Switching.csv. Each table column takes its own worst omission. Switching snapshots use 90 kHz, 54.4 µH, the two-bulk trial and no tracking bias. They omit re-lock and interruption transients.')

title(6,'Robustness','Two routes to an oscillating bus',
      'An inverter input filter can destabilize the loop. An asynchronous ADC can also turn switching ripple into an apparent low-frequency voltage error.')
section(152,'An inverter filter near the stability boundary')
para(173,'The 450 W stress model adds 150 µH and 4 mΩ ahead of 4.7 mF with 5 mΩ ESR. We deliberately chose 3.8 mΩ at the head bank between the intact and post-loss damping thresholds. Transport is 2 ms. These are constructed sensitivities, without vendor impedance data.',227)
table(234,[182,118,112,120],[
 ['Mode near 200 Hz','20 Hz cutoff¹','120 Hz cutoff¹','Wide response'],
 ['All five sources','−20.07 /s','−0.234 /s','Decay'],
 ['12 V source isolated','−20.07 /s','+0.155 /s','Growth']])
wrap(321,'¹ Cutoff of the filtered load-current feedforward path. Positive real parts of the mode indicate growth. With 2 mΩ head ESR the intact wide case grows at 5.13 /s. The post-loss equilibrium has no reserve qualification.',9.2,13,col=muted)
section(378,'Current beats with free-running clocks')
f,a=fig(389,122)
x,y=cols(sel(read('phases/BeatWindows.csv'),case='C',lost=0,scale=1),'start_us','head_AC_Arms')
a.plot(x/1000,y,color=cyan,lw=1.6)
a.fill_between(x/1000,0,y,color=cyan,alpha=.09)
a.set_ylim(0,.50);a.set_xlim(0,10)
fmt(a,'Time  /  ms','Head RMS  /  A')
place(f,387,122)
wrap(528,'Case C with 99.2–100.9 kHz carriers at 68 µH. RMS over 100 µs windows varies from 0.082 to 0.461 A. The full-window RMS is 0.293 A. An envelope alone does not show a new low-frequency line in a linear circuit.',9.2,13,col=muted)
para(582,'In a separate A test, switching close to 100 kHz with +11, −13 and +7 Hz offsets induced 10.32 mV p-p of modeled low-frequency bus motion with ideal point samples. Two trial 5 kHz analog poles reduced that estimate to 0.022 mV p-p.',631)
note(640,'Keep 20 Hz feedforward and 120 Hz rejection as test candidates. Characterize analog filtering, ADC timing and the inverter input impedance before increasing bandwidth.')
foot('Evidence    modes/Boundary and Timing.csv, phases/Beats and BeatWindows.csv, checks/Sampling.csv. Synchronous sampling can create a fixed measurement bias. The simulated acquisition filter is an example only.')
title(7,'Review actions','What would justify a design change',
      'Test with a current-limited emulator under a separately approved procedure. Clock loss and battery isolation must remain safe even if the supervisor stops updating.')
section(151,'The trip sequence has less time than redistribution')
table(169,[132,136,132,132],[
    ['Illustrative test','To 46 V¹','To 48.9 V²','To 49.8 V²'],
    ['A    200 W','5.27 ms','3.65 ms','8.88 ms'],
    ['B    450 W stress','2.02 ms','0.85 ms','3.28 ms'],
    ['C    1,500 W','2.73 ms','1.15 ms','3.96 ms']])
wrap(280,'¹ Start at 47.52 V. All source power disappears and full demand continues. ² Start at 48 V. The 12 V source is lost, all demand disappears and survivors continue supplying power. These are opposite failure orders without intervention. They give no guaranteed response time.',9.1,12.6,col=muted)
for t,n,head,body in [
 (347,'1','Verify the input and output impedances',
  'Measure each source, harness, local capacitors, inverter and dock across load and temperature. Check the common and opposing branch responses. Repeat at 120–205 Hz and near 3 kHz with the actual filters and command latency.'),
 (439,'2','Close the branch and brake budgets',
  'Check R502 sensing, delays, true peak and RMS ratings. At 48.48 V the modeled 120 Hz crests reach 48.968 V in B and 48.916 V in C before switching ripple. Both exceed the 48.9 V brake target. Verify all taps stay within 46–50 V and the mean recovers within 100 ms.'),
 (545,'3','Test synchronization as an optional feature',
  'R523 currently grounds SYNCIN. Test an isolated phase reference, retain assignments during a fault and verify arbitrary phases before relying on cancellation. TI warns that a frequency change may temporarily lower switching frequency by 25% during roughly 500 µs of settling.')]:
    label(40,t,n,11,'B',teal);label(64,t,head,11,'B')
    wrap(t+19,body,10.25,14.4,64,508)
note(640,'No full-load rephasing. TI recommends reducing current below half or disabling both channels when changing the external frequency. Phase-only handoffs and missing clocks also need waveform measurements.')
foot('Basis    loss/FineShutdown.csv, loss/Initial.csv and TI LM5170-Q1 SNVSAQ6D §§7.3, 7.5, 8.3.14 and 8.4.1. The L3.1 design has no implemented phase distribution. This report changes no schematic or operating permission.')
c.save()
