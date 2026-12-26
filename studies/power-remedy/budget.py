"""Sensitivity budgets only. Compare R2 and original stores on the same heat and supply basis."""
from spectrum import D,read,save,sys
from itertools import product
from math import ceil
sys.path.insert(0,str(D.parent/'thermal-design'))
from heat import station,thermal_R
def thermal():
    coils=read(D.parents[1]/'manufacturing/custom-parts/Loss.csv')
    winding=float(next(x for x in coils if x['q']=='0.5' and x['kHz']=='100' and x['copper_C']=='100')['total_W'])
    wires={r['part']:float(r['R100_mOhm'])*1e-3 for r in read(D.parent/'source-wiring/Lengths.csv')}
    incaps=read(D/'Input.csv');outcaps=read(D/'Envelope.csv')
    rows=[]
    for worn,inlet,cfm,arm in product([0,1],[30,40],[5,7,9],['single','retained']):
        p,o,w=station(24,11.364,worn)
        heat=sum(w.values())-w['coil']-w['C502']-w['damper']-w['aux']
        # Thermal model's .006 is a lumped copper allocation. Retain it as board-only here.
        heat+=winding
        h=next(r for r in outcaps if r['test']==('aged_cold' if worn else 'open_100') and r['head_V']=='48.02')
        q=next(r for r in incaps if r['span']==('tired' if worn else 'far') and r['Hz']=='100000.0' and r['probe_rms_A']=='8.0' and r['open_ref']=='none')
        outheat=sum(float(h[k]) for k in ('hybrids_W','shared_W'))
        inheat=sum(float(q[k]) for k in ('boost_cu_W','return_cu_W','hybrid_W'))
        # Stress reserve for extra carrier RMS and W01 internal straps. Not a simultaneous operating point.
        straps=sum(wires[k] for k in ['M05','M06','M08'])*(11.364**2+8**2)
        straps+=sum(wires[k] for k in ['M560','M561'])*11.364**2
        straps+=sum(wires[k] for k in ['M03','M04','M07'])*float(h['branch_rms_A'])**2
        seam=2*64**2*(.001 if worn else .0002)
        aux=8.732 if arm=='single' else 13.638+6.45
        heat+=outheat+inheat+straps+seam+aux
        tr=thermal_R(cfm,{5:55,7:70,9:90}[cfm])
        body=inlet+5+tr*heat
        can=body+max(float(q['hotspot_W']),float(h['single_loss_W']))*50
        rows.append(dict(worn=worn,inlet_C=inlet,cfm=cfm,aux_basis=arm,aux_W=aux,coil_W=winding,
                 W01_W=straps,in_path_W=inheat,out_path_W=outheat,seam_W=seam,all_W=heat,body_C=body,
                 winding_C=body+4*winding,hot_can_C=can,margin_to_60_C=60-body))
    save(D/'Heat.csv',rows)
def rail():
    rows=[]
    # Optimistic reallocation: replace only islands with zero-min-load parts and better efficiency.
    # Keep all active secondary load currents incl safety power, gate converter and both OVP channels.
    data=read(D.parent/'safety-rails/Loads.csv')
    for key in ('I1','no_preload','zero_min_90'):
        def demand(name):
            total=0
            for x in data:
                if x['Domain']!=name:continue
                if key=='I1':total+=float(x['Input_W'])
                else:
                    eta=.90 if key=='zero_min_90' else float(x['Efficiency'])
                    total+=float(x['V'])*float(x['Load_A'])/eta
            return total
        for n,drop,mult in product([3,14],[.12,.55],[1,1.25]):
            head=demand('Head')*mult;node=demand('Station')*mult
            total=head+n*node;amps=total/10.8;ia=node/10.8
            joint=.005
            rc=1.724e-8*(1+.00393*80)*.0415363/(.003*70e-6)
            bus=(total+joint*ia**2*n*(n+1)*(2*n+1)/6+drop*amps+rc*amps**2)/.8
            tail=11.58-drop-.4-joint*ia*n*(n+1)/2-rc*amps
            rows.append(dict(probe=key,n=n,OR_drop_V=drop,start_factor=mult,head_W=head,station_W=node,
                         tail_V=tail,bus_W=bus,room_W=60-bus,over2W_each=node-2,over12W_head=head-12))
    save(D/'Rails.csv',rows)
def cost():
    rows=[]
    for price1,price2 in [(1,1),(2,3),(4,6)]:
        installed=3*(8*price2+10*price1)
        for y in (1.,.75,.5,.25):
            q1=ceil(30/y);q2=ceil(24/y)
            gross=q1*price1+q2*price2
            rows.append(dict(input_USD=price1,output_USD=price2,screen_yield=y,kit_input=q1,kit_output=q2,
               installed_USD=installed,screened_USD=gross,delta_vs_48p27_USD=round(gross-48.27,2),authorized=0))
    save(D/'Cost.csv',rows)
if __name__=='__main__':thermal();rail();cost()
