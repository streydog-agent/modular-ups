"""Derive loaded drops, comparative heat terms and via groups from the sheets."""
from board import *
from evaluate import table, rho
from stimulus import cases, source
import argparse
import stack
import shutil
from math import isclose
from tempfile import TemporaryDirectory


def rows(folder,table_name):
    result=list(csv.DictReader((folder/(table_name+'.csv')).read_text().splitlines()))
    assert result and all(r['State']=='HOLD' for r in result),table_name
    return result


def cuts(folder):
    """Loaded mean potential slices in volts converted to millivolts by evaluate."""
    mv={(r['Case'],r['Net'],r['Other_port']):float(r['Mean_mV']) for r in rows(folder,'Potential')}
    watts={(r['Case'],r['Net']):float(r['RMS_W']) for r in rows(folder,'Loss')}
    totals={r['Case']:float(r['Selected_sheets_W']) for r in rows(folder,'Total')}
    for trial in cases():
        if not trial.scenario:
            continue
        name=trial.name
        q=trial.scenario
        def v(net,p):
            return mv[name,net,p]
        i=q['J7840_K402_A']
        j=q['K501_F501_F1101_A']
        export=q['J7844_J554_A']
        base=-v('PORT_P','R9670.1')-v('BAT_F','K402.3 K402.6')-v('LV_IN','JP401.1')
        bus=-v('OUT_AN','R502.1')-v('OUT_F','J7842.1')-v('P1','J7844.1')
        for n,leg in enumerate(trial.phases,1):
            low=402+100*n
            take=-v('L_IN',f'R59{n}.1')-v(f'L{n}_IN',f'L50{n}.1')
            deliver=v('HV_LOCAL',f'Q{low+1}.5')
            # Individual entries are potential differences at ideal port
            # origins. The common return appears once on each named path.
            yield [name,n,i,leg.mean,j,export,base,take,base+take,
                   -v(f'SW{n}',f'Q{low}.5'),-v(f'SW{n}',source(low+1)),
                   deliver,bus,deliver+bus,v('PGND',source(low)),v('PGND','J554.1')]
        assert isclose(sum(watts[name,k] for k in trial.loads),totals[name],rel_tol=3.e-6)


def parts(folder):
    """Separate non-board power probes for D5. Reuse explicit #45 sensitivities."""
    total={r['Case']:float(r['Selected_sheets_W']) for r in rows(folder,'Total')}
    force_nets='PORT_P BAT_F LV_IN L_IN L1_IN L2_IN SW1 SW2 HV_LOCAL OUT_AN OUT_F'.split()
    losses={(r['Case'],r['Net']):float(r['RMS_W']) for r in rows(folder,'Loss')}
    for c in cases():
        if not c.scenario:
            continue
        q=c.scenario
        pack=q['J7840_K402_A']
        branch=q['K501_F501_F1101_A']
        for level,rac,core,rmos,qoss,qrr,ns in [
                ('target',2.,1.,.007,91.,122.,35.),('hot',5.,2.,.0094,121.,244.,60.)]:
            shunts=.002*pack**2+.005*branch**2
            terms=[.002*pack**2,.005*branch**2]
            subtotal=total[c.name]+shunts
            for n,phase in enumerate(c.phases,1):
                if phase.mean==0.:
                    # The one-leg stimulus sets the other driver fully off.
                    terms.extend([0.]*8)
                    continue
                amps,lo,hi,_=c.rms(c.loads[f'SW{n}'])
                dc=.00260*(1.+.00393*(100.-25.))
                dcr=dc*phase.mean**2
                ac=rac*dc*(amps**2-phase.mean**2)
                # Two equal dead times at either end of a linear ramp.
                span=(phase.end-phase.on)*10.
                diode=1.1*(phase.valley+phase.crest)*min(.1728,span/2.)/10.
                switch=q['P1_V']*100.e-6*(phase.crest*ns/2.+2*qoss+qrr)
                phase_terms=[.001*amps**2,dcr,ac,core,rmos*lo**2,rmos*hi**2,diode,switch]
                terms.extend(phase_terms)
                subtotal+=sum(phase_terms)
            allocated=q['Gross_branch_W']*(1./q['Boost_eta']-1.)
            # Selected sheet loss includes auxiliary routing too. This
            # balance is strictly a consistency probe, never summed with
            # the assumed conversion loss as additional DC input demand.
            force=sum(losses[c.name,k] for k in force_nets)
            direct=subtotal-total[c.name]+force
            yield [c.name,level,total[c.name],*terms,subtotal,allocated,force,direct,allocated-direct]


def thermal(folder):
    """Ideal parallel walls from F.Cu to an indicated copper layer."""
    groups=[
        ('U501','PGND',14,1,lambda x,y: 63<=x<=70 and 41<=y<=48),
        ('Q502 source','PGND',5,1,lambda x,y: 84.8<=x<=89 and 35.3<=y<=38.),
        ('Q602 source','PGND',5,1,lambda x,y: 84.8<=x<=89 and 60.3<=y<=63.),
        ('Q502 drain','SW1',4,5,lambda x,y: y==39.45 and 78<=x<=82.),
        ('Q602 drain','SW2',4,5,lambda x,y: y==64.55 and 78<=x<=82.),
        ('Q503 drain','HV_LOCAL',9,2,lambda x,y: 79.5<=x<=86 and y in (24.55,30.5)),
        ('Q603 drain','HV_LOCAL',9,2,lambda x,y: 79.5<=x<=86 and y in (49.55,55.5)),
        ('J7840 supply','PORT_P',14,5,lambda x,y: y>=90.),
        ('J7843 bus','P1',16,2,lambda x,y: x<=100.),
        ('J7844 bus','P1',14,2,lambda x,y: x>=115.)]
    data=rows(folder,'Bore')
    for device,net,count,receiver,inside in groups:
        items=[r for r in data if r['Pin']=='via' and r['Net']==net
               and inside(float(r['X_mm']),float(r['Y_mm']))]
        assert len(items)==count,(device,len(items),count)
        area=sum(float(r['Section_mm2']) for r in items)
        span=sum(stack.sheet_spacing()[:receiver])
        long=sum(stack.sheet_spacing())
        peak=max(float(r['Highest_RMS_A']) for r in items)
        yield [device,net,count,area,stack.LAYERS[receiver],span,span*rho(85.)/area*1000,
               span*1000/(385*area),long*1000/(385*area),peak]


def compare(root):
    folders=[root/name for name in ['fine','coarse','nominal','rear']]
    results=[]
    for i,f in enumerate(folders):
        areas=rows(f,'Area')
        expected=[(16,85,.030,.015,.015),(8,85,.030,.015,.015),
                  (8,20,.035,.0175,.018),(8,100,.030,.015,.012)][i]
        for x in areas:
            assert tuple(float(x[key]) for key in ['Cells_per_mm','Temp_C','Outer_mm','Inner_mm','Wall_mm'])==expected
            assert float(x['Residual_A'])<1.e-8 and float(x['Floating_mm2'])<.001,(f,x)
        results.append({r['Case']:float(r['Selected_sheets_W']) for r in rows(f,'Total')})
    for name,v in results[0].items():
        coarse,nom,rear=(r[name] for r in results[1:])
        yield [name,v,coarse,(coarse/v-1.)*100.,nom,rear]


def generate(root,out):
    f=root/'fine'
    for src in f.glob('*.csv'):
        assert rows(f,src.stem)
        shutil.copyfile(src,out/src.name)
    table(out/'Cuts.csv','Case Leg Input_A Leg_A Gross_A Export_A Feed_to_JP_mV JP_to_L_mV '
          'Total_feed_mV SW_low_mV SW_high_mV High_to_K501_mV K501_to_P1_mV Total_export_mV '
          'Qlow_to_battery_return_mV J554_to_battery_return_mV',cuts(f))
    table(out/'Heat.csv','Case Probe Sheets_W R9670_W R502_W '+
          ' '.join(f'R59{j}_W L50{j}_dc_W L50{j}_ac_W L50{j}_core_W Q{4+j}02_W Q{4+j}03_W '
                   f'Dead{j}_W Switching{j}_W' for j in (1,2))+
          ' Subtotal_W Assumed_boost_loss_W Force_only_sheets_W Direct_subtotal_W Remaining_before_other_losses_W',parts(f))
    table(out/'Shells.csv','Part Net Count Section_mm2 To_layer Span_mm Parallel_mohm '
          'Axial_K_W Full_F_B_K_W Highest_trial_via_RMS_A',thermal(f))
    table(out/'Sensitivity.csv','Case Stress_W Coarse_W Coarse_delta_pct Room_W Rear_W',compare(root))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('work',type=Path)
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    with TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        generate(args.work,tmp)
        dest=HERE/'Evidence'
        if args.write:
            dest.mkdir(exist_ok=True)
        for a in sorted(tmp.glob('*.csv')):
            target=dest/a.name
            if args.write:
                shutil.copyfile(a,target)
            assert target.read_bytes()==a.read_bytes(),a.name
            print(a.name,len(a.read_text().splitlines())-1)
