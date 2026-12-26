"""Review C502 pad polarity, rear installation and filled copper path."""
import csv
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Circle, Rectangle
from feeder import D, pcb, copper, reservoir

board=pcb.LoadBoard(str(D/'Power.kicad_pcb'))
with (D/'Mesh.csv').open() as f:
    fine=list(csv.DictReader(f))[-1]
navy='#142c40'
red='#b44925'
blue='#08786e'
muted='#486274'
gray='#e7edeF'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':navy,
                     'axes.labelcolor':navy,'axes.titlecolor':navy,'axes.titleweight':'bold',
                     'xtick.color':muted,'ytick.color':muted,'axes.spines.top':False,'axes.spines.right':False})
fig=plt.figure(figsize=(13.2,5.55))
fig.text(.035,.92,'C502   /   820 µF, 80 V polymer reservoir',size=18,weight='bold')
fig.text(.035,.86,'Power PCB    •    Front projection in mm    •    Hold for mechanical, thermal and electrical qualification',color=muted,size=11)
for i,(name,net,layer,poly,color) in enumerate([('In2.Cu','HV_LOCAL',pcb.In2_Cu,reservoir.supply,red),
                                               ('B.Cu','PGND',pcb.B_Cu,reservoir.return_path,blue)]):
    ax=fig.add_axes([.040+.168*i,.102,.145,.665])
    xy=copper(board,net,layer,poly())
    ax.fill(*zip(*xy),color=color,linewidth=0)
    for s,y in (('1  +',45.5),('2  −',35.5)):
        if y==45.5:ax.add_patch(Rectangle((2.6,y-1.4),2.8,2.8,fc='#ffce98',ec=navy,lw=.8))
        else:ax.add_patch(Circle((4,y),1.4,fc='#9edad1',ec=navy,lw=.8))
        ax.add_patch(Circle((4,y),.7,fc='white',ec=navy,lw=.65))
        ax.text(10.25,y,s,ha='left',va='center',weight='bold',size=9)
    ax.add_patch(Circle((11.5,41.01),1.75,ec='#9aabb6',fc=gray))
    if i:
        for x,y in reservoir.stitches():
            ax.add_patch(Circle((x,y),.34,ec='none',fc='white'))
    ax.set(xlim=(0,16),ylim=(50,15.7),xticks=[0,4,8,12,16],yticks=[20,25,30,35,40,45,50])
    ax.set_aspect('equal')
    ax.set_title(name+'   '+net,size=10,pad=10)
    ax.tick_params(labelsize=8,length=2)
    ax.axhline(28,color=navy,lw=.90,ls='--')
    ax.text(10,30,'Cut',color=muted,fontsize=8)
ax=fig.add_axes([.405,.27,.55,.495])
ax.set_aspect('equal')
ax.set_title('Rear assembly through the PCB    /    APL90A821LH080',pad=10,fontsize=11)
ax.add_patch(Rectangle((11.5,28.25),54.3,24.5,fc='#e4f3f6',ec=navy))
ax.add_patch(Rectangle((65.8,35.5),2.6,10,fc=gray,ec=navy,lw=.75))
for j,y in enumerate((45.5,35.5),1):
    ax.plot([4,11.5],[y,y],color=red if j==1 else blue,lw=3,zorder=1)
    ax.add_patch(Rectangle((2.6,y-1.4),2.8,2.8,fc='#ffce98',ec=navy,zorder=2) if j==1 else
                 Circle((4,y),1.4,fc='#9edad1',ec=navy,zorder=2))
    ax.text(4,y,'+' if j==1 else '−',ha='center',va='center',weight='bold')
for x in (20,53):
    ax.add_patch(Rectangle((x-2,27.25),4,26.5,fc='#dda55e',ec='none',alpha=.8))
    ax.add_patch(Rectangle((x-2,34),4,13,fc='none',ec=navy,ls='--',lw=.8))
ax.text(36.5,38.2,'54.3 × 24.5 × 8.5 mm',size=11,weight='bold',ha='center')
ax.text(36.5,41.5,'Maximum body',ha='center',color=muted)
ax.text(36.5,46.2,'Two insulated seats',ha='center',color=muted,size=9)
ax.text(60.35,40.5,'Vent →',ha='center',va='center',size=9)
ax.plot([68,68],[26,55],lw=.85,color=muted,ls=':')
ax.set(xlim=(0,70),ylim=(55,26),xticks=[4,11.5,20,30,40,53,65.8],yticks=[28.25,35.5,45.5,52.75])
ax.tick_params(labelsize=9,length=3)
fig.text(.410,.16,'1   HV_LOCAL     /     2   PGND     •     10 mm formed pitch     •     1.4 mm holes',size=11,weight='bold')
fig.text(.410,.10,'From the 28 mm cut to the pads    /    '+format(float(fine['R_mohm']),'.3f')+' mΩ at 100 °C, 70 µm copper',color=muted)
fig.text(.410,.053,'Resistance excludes the lead bends, barrels, vias and upstream copper.',color=muted)
fig.savefig(D/'Feeder.png',dpi=150)
