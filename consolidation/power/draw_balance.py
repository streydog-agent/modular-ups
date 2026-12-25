"""Show the actual saved copper and a nominal current-sharing sensitivity."""
import csv
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Circle,Rectangle
import numpy as np
from balance import D, pcb, copper, reservoir, ratios

board=pcb.LoadBoard(str(D/'Power.kicad_pcb'))
with (D/'Mesh.csv').open() as f:
    rows=list(csv.DictReader(f))
a,b=[{k:float(t[k]) for k in ('R_mohm','L_nH_proxy')} for t in rows[-3:-1]]
navy='#142c40'
red='#c45430'
blue='#08786e'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':navy,
                     'axes.labelcolor':navy,'axes.titlecolor':navy,'axes.titleweight':'bold',
                     'xtick.color':navy,'ytick.color':navy,'axes.spines.top':False,'axes.spines.right':False})
fig=plt.figure(figsize=(13.2,5.1))
fig.text(.035,.914,'C502 and C503  /  Center-fed reservoir',size=18,weight='bold')
fig.text(.035,.855,'KiCad filled copper, front projection in mm     •     470 µF, 33 mΩ and 10 nH per can     •     Engineering hold',size=11)
for i,(name,net,layer,poly,color) in enumerate([('In2.Cu','HV_LOCAL',pcb.In2_Cu,reservoir.supply,red),
                                               ('B.Cu','PGND',pcb.B_Cu,reservoir.return_path,blue)]):
    ax=fig.add_axes([.035+.232*i,.10,.201,.667])
    xy=copper(board,net,layer,poly())
    ax.fill(*zip(*xy),color=color,linewidth=0)
    for n,y in enumerate((30.5,45.5)):
        ax.add_patch(Rectangle((17.75,y-1.25),2.5,2.5,fc='#ffbd73',ec=navy,lw=.8))
        ax.add_patch(Circle((19,y+5),1.25,fc='#9edad1',ec=navy,lw=.8))
        for s,d in [('+',0),('−',5)]:
            ax.text(19,y+d,s,ha='center',va='center',weight='bold')
        ax.text(12.3,y+2.5,'C50'+str(2+n),ha='center',va='center',size=10,color='white',weight='bold')
    ax.add_patch(Circle((11.5,41.01),1.75,ec='#9aabb6',fc='#eef1f6'))
    ax.text(14.3,41.01,'D504 hole',va='center',size=9)
    if i:
        for x,y in reservoir.stitches():
            ax.add_patch(Circle((x,y),.34,ec='none',fc='white'))
    ax.set(xlim=(0,23.6),ylim=(53.6,17),xticks=[0,5,10,15,20],yticks=[20,25,30,35,40,45,50])
    ax.set_aspect('equal')
    ax.set_title(name+'   '+net,size=11,pad=10)
    ax.tick_params(labelsize=8,length=2)
    ax.axhline(28,color=navy,lw=.65,ls='--')
ax=fig.add_axes([.527,.195,.435,.567])
freq=np.geomspace(120.,1e6,1000)
for er,c in ((.1,red),(.02,blue),(0,navy)):
    peaks=np.maximum.reduce([v for sign in [1,-1] for v in ratios(a,b,freq,.033,sign*er)])
    ax.semilogx(freq,peaks*100,label=('Matched ESR' if er==0 else 'Opposite ±%d%% ESR'%round(er*100)),color=c,lw=2.25)
ax.axhline(52,ls='--',lw=1.2,color='#697786')
ax.text(140,52.12,'52% target',color='#697786',size=9)
ax.grid(which='major',color='#dbe3e7',lw=.6)
ax.set(xlim=(120,1e6),ylim=(49.7,55.4),ylabel='Higher branch magnitude  (%)',xlabel='Ripple frequency  (Hz)')
ax.set_title('Calculated share of pair current',size=11,pad=10)
ax.legend(loc='upper left',frameon=False,fontsize=9)
fig.savefig(D/'Balance.png',dpi=150)
