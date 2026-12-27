"""A slowly visible loss and the physically fast response after pickup."""
import numpy as np
from ring import evolve
from records import row
from survey import step


def observed(model):
    summary,logs=[],[]
    # Explicitly choose an AC-power crest, rising edge and a silent zero.
    # For each trial search the 1 us head samples after the mean demand step.
    for order,kind in (('AAA','slow'),('CCC','fast'),('ABC','nom')):
        for phase in (0.,90.,270.):
            p,d=step(order,kind,phase,970.,selected=True,h_us=1.,watts0=450.,watts1=0.,
                     duration_us=99000.)
            y,z=model.run(p,d,spacing=1.)
            assert z['max_res']<1.e-5
            t=y['usec']-p['event_us']
            j=np.searchsorted(t,0.)
            for threshold in (48.710,48.730,48.835,48.855,48.875):
                name=f'{order}_{int(phase)}_{round(threshold*1e3)}'
                crossing=np.flatnonzero(y['bus'][j:]>=threshold)
                fields=('cross_us','bank_V','head_V','source_A','total_DC_A','J104_3_V',
                        'tee_min_V','at_gate_tee_V','source_end_us','end_source_J104_V',
                        'dock_end_us','end_dock_tee_V','at_150_tee_V','end_tee_V',
                        'max_tee_V','max_J104_V','min_J104_V','last_10mV_us')
                result={key:'' for key in fields}
                stop=j+crossing[0] if crossing.size else len(t)-1
                measured=y['tap2']+.030*y['export2']
                if crossing.size:
                    cur=[y['export'+str(i)][stop] for i in range(3)]
                    # At a silent AC release, invoice 12 W idle until the
                    # independent DC switch opens. Freeze remaining loads.
                    draw=y['load'][stop]
                    report,trace=evolve(name,y['bank'][stop],cur,draw,10.,22.,20.,20.,
                              section=.120,post=.150,final=draw-y['load_pin'][stop],record=True)
                    def at(dt,field):
                        return next(q[field] for q in trace if q['from_trigger_us']==dt)
                    result.update(cross_us=t[stop],bank_V=y['bank'][stop],head_V=y['bus'][stop],
                                  source_A=sum(cur),total_DC_A=draw,J104_3_V=measured[stop],
                                  tee_min_V=report['low_tee_V'],at_gate_tee_V=at(8.,'tee_3_V'),
                                  source_end_us=t[stop]+32.,end_source_J104_V=report['at_cut_J104_V'],
                                  dock_end_us=t[stop]+40.,end_dock_tee_V=at(40.,'tee_3_V'),
                                  at_150_tee_V=report['at_150_tee_V'],end_tee_V=report['end_tee_V'],
                                  max_tee_V=report['high_tee_V'],max_J104_V=report['high_J104_connected_V'],
                                  min_J104_V=report['low_J104_connected_V'],
                                  last_10mV_us=report['ring_last_10mV_us'])
                    if order=='CCC' and threshold in (48.730,48.835,48.855):
                        rel=np.r_[j-1,j,j+10,j+35,j+100,np.arange(j+250,stop,250),
                                  stop-35,stop-10,stop-1]
                        for k in np.unique(np.clip(rel,j-1,stop-1)).astype(int):
                            logs.append(row(case=name,relative_us=t[k],trigger_us=t[k]-t[stop],
                                        head_V=y['bus'][k],tee3_V=y['tap2'][k],J104_3_V=measured[k],
                                        total_A=y['load'][k],source_A=y['source'][k]))
                        for q in trace:
                            logs.append(row(case=name,relative_us=t[stop]+q['from_trigger_us'],
                                            trigger_us=q['from_trigger_us'],head_V=q['head_V'],
                                            tee3_V=q['tee_3_V'],J104_3_V=q['branch_3_if_still_connected_V'],
                                            total_A=q['load_A'],source_A=q['source_A']))
                summary.append(row(case=name,angle_deg=phase,trip_V=threshold,
                               before_V=y['bus'][j-1],before_tee3_V=y['tap2'][j-1],
                               before_shunt_A=y['load_pin'][j-1],instant_head_V=y['bus'][j],
                               instant_tee3_V=y['tap2'][j],instant_shunt_A=y['load_pin'][j],
                               head_35us_V=y['bus'][j+35],head_1ms_V=y['bus'][j+1000],
                               uncut_max_V=max(y['bus'][j:]),pre_tee_max_V=max(y['tap2'][j:stop+1]),
                               pre_J104_max_V=max(measured[j:stop+1]),**result,
                               screen='crossing_only' if crossing.size else 'no_crossing'))
    return {'Visible.csv':summary,'Crossing.csv':logs}
