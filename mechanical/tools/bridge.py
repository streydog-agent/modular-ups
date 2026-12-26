"""DC thermal network of the installed FET collector and reversible design trial.

The two cold terminals are clamped at the same trial temperature. The occupied
models specify pad area and length, not conductivity or contact quality.
"""
import math
import numpy as np
from estimates import save,rows,D
def r(t,a,k):return 1000*t/(a*k)
def package(trial,loss,k,barrel_count,lateral,mask,contact,base):
    names=['502','503','602','603','d502','d602','cap','up']
    conductance=np.zeros((8,8))
    q=np.zeros(8)
    q[[0,2]]=float(loss['switch_each_W'])+float(loss['low_FET_cond_each_W'])
    q[[1,3]]=float(loss['high_FET_cond_each_W'])
    def branch(a,b,h):
        i=names.index(a);g=1/h
        conductance[i,i]+=g
        if b:
            j=names.index(b)
            conductance[j,j]+=g
            conductance[j,i]-=g
            conductance[i,j]-=g
    # Shared collector contacts to S05. Lower Cu collector present in both cases.
    branch('up',None,r(8.35,1.6*5.6,385)+r(.2,1.6*5.6,3))
    branch('cap',None,r(.20,174.07 if trial else 143.29,k if trial else 2))
    for n in names[:4]:
        # Isotherm assumed after heat spreads through local cap thickness.
        branch(n,'cap',20+contact+r(.30 if trial else .45,17.2,k if trial else 3)+r(4.65 if trial else 4.5,17.2,385 if trial else 167))
    vias=r(1.6,math.pi*.38*.025*barrel_count,385)
    # The lateral reach is from the drain edge toward the middle of the ceramic.
    # Neither full 70 um width nor uniform heat across the interface is proven.
    rail=r(lateral,4.5*.07,385)
    boot=r(mask,5.2*1.95,.3)+r(.10,5.2*1.95,k)+r(.50,4.6*1.35,140)+r(.10,4.6*1.35,k)+r(.875,4.6*1.35,385)+r(4.65,4.6*1.35,385)
    for n,x in [('502',30.5),('602',13.5)]:
        branch(n,'d'+n,.8)
        # Deliberately optimistic. This term supposes all five barrels link to a
        # common collection area on the underside. Routing does not ensure it.
        branch('d'+n,'up',vias+r(.45,4.9*5.4,3)+r(x-7.35,.70*5.6,385)+contact)
        if trial:branch('d'+n,'cap',rail+boot+contact)
    dt=np.linalg.solve(conductance,q)
    assert np.max(np.abs(conductance@dt-q))<1e-8
    return [k,barrel_count,lateral,mask,contact,base,q[0],q[1],vias,rail if trial else '',boot if trial else '',
            *(base+dt[:4]),dt[0]/q[0],dt[2]/q[2],125-max(base+dt[:4])]
def study():
    t,=[q for q in rows(D.parents[1]/'verification/analysis/Thermal.csv') if q['nom_uH']=='10' and q['post_V']=='24'
        and q['DC_target_W']=='240' and q['contact']=='clean' and q['stress']=='high']
    tests=[]
    for case,values in [('screen',(6,5,1.825,.025,0,60)),('contact',(6,5,1.825,.025,3,60)),
                        ('shorter spreading',(8,5,1.0,.020,0,60)),('longer spreading',(6,5,3.5,.025,0,60)),
                        ('hot',(6,5,1.825,.025,0,70)),('adverse',(3,3,3.5,.035,3,70))]:
        for trial in [False,True]:
            result=package(trial,t,*values)
            tests.append([case,'CoolingTrial' if trial else 'installed',*[round(v,6) if v!='' else '' for v in result]])
    save('Bridge','case cap trial_k_W_mK effective_barrels Cu_mm mask_mm extra_K_W roof_C low_W high_W barrel_K_W rail_K_W boot_K_W Q502_C Q503_C Q602_C Q603_C Q502_effective_K_W Q602_effective_K_W margin_K',tests)
if __name__=='__main__':study()
