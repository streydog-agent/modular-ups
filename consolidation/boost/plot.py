"""Draw directly from the offline controller sweeps."""
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.ticker import FuncFormatter
import csv
from pathlib import Path
D=Path(__file__).resolve().parent
def rows(name):return list(csv.DictReader((D/(name+'.csv')).open()))
navy='#122939';sea='#087d79';rust='#ba5434';purple='#70539d';grey='#415d71';paper='#edf3f5'
curves=rows('Bode')
boots=rows('Bootstrap')
matplotlib.rcParams.update({'text.color':navy,'axes.labelcolor':grey,'xtick.color':grey,'ytick.color':grey,'font.family':'DejaVu Sans','font.size':11})
fig,axes=plt.subplots(2,2,figsize=(15,9.4))
fig.set_facecolor(paper)
fig.subplots_adjust(left=.08,right=.956,top=.786,bottom=.145,hspace=.53,wspace=.185)
fig.text(.064,.942,'MODULAR UPS     /     U501     •     LM5170-Q1     /     CURRENT CONTROL',weight='bold',size=12,color=sea)
fig.text(.793,.942,'ENGINEERING HOLD',size=12,weight='bold',color=rust)
fig.text(.064,.885,'Local current loop and gate supply',size=24,weight='bold')
fig.text(.064,.845,'4,374 continuous-conduction cases     /     Stiff high-voltage port     /     68 µH nominal     /     5 mΩ shunt',size=13,color=grey)
for ax in axes.ravel():
    ax.spines[['right','top','bottom','left']].set_visible(False)
    ax.grid(axis='both',color='#e2ecee',linewidth=.85)
    ax.tick_params(length=0,pad=6)
    ax.set_axisbelow(True)
for ax,field,title,base,limits in zip(axes.ravel()[:3],
    ['gain_dB','phase_deg','peak_Z_ratio'],
    ['01    Loop gain (dB)','02    Loop phase (degrees)','03    Source / regulator impedance magnitude'],
    [0,-180,1],[(-45,47),(-285,-55),(0,1.12)]):
    ax.set_title(title,loc='left',fontsize=13,fontweight='bold',pad=10)
    ax.axhline(base,color=grey,ls='--',lw=1)
    for tag,col in [('Nominal',sea),('Least phase margin',rust),('Highest impedance ratio',purple)]:
        data=[r for r in curves if r['case']==tag]
        ax.semilogx([float(r['frequency_Hz']) for r in data],[float(r[field]) for r in data],color=col,lw=2.3,label=tag)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x,_:f'{x/1000:g}k' if x>=1000 else f'{x:g}'))
    ax.set_xlim(40,60000)
    ax.set_ylim(*limits)
    ax.set_xlabel('Frequency (Hz)')
axes[0,0].legend(loc='upper right',fontsize=9,frameon=False)
axes[1,0].annotate('Max 0.786',xy=(3667,.786),xytext=(410,.78),color=purple,ha='center',fontsize=11,arrowprops={'arrowstyle':'->','color':purple})
ax=axes[1,1]
ax.set_title('04    Minimum bootstrap differential (V)',loc='left',fontsize=13,fontweight='bold',pad=10)
caps=[120,220,330,470]
for key,legend,col in [('V_first_charge_V','First charge from zero',purple),('vmin_V','Repetitive, 2 mA leakage',sea)]:
    data=[min(float(r[key]) for r in boots if float(r['Ceff_nF'])==c and float(r['d_leak_mA'])==2.) for c in caps]
    ax.plot(caps,data,'o-',color=col,lw=2.3,label=legend)
ax.axhline(7.3,color=rust,ls='--',lw=1.4,label='7.3 V rising threshold')
ax.set_xlabel('Effective bootstrap capacitance (nF)')
ax.set_xticks(caps)
ax.set_ylim(5.6,9.1)
ax.legend(loc='lower left',fontsize=9,frameon=False)
fig.text(.064,.065,'Nominal crossover 2.985 kHz    •    Lowest modeled phase margin 56.25°    •    Lowest observed gain margin 10.66 dB',size=12,weight='bold')
fig.text(.064,.029,'Limits depend on assumed delay, load, leakage and parasitics. Switching waveforms and the full inverter chain still require verification.',color=grey,size=11)
fig.savefig(D/'Sensitivity.png',dpi=140)
