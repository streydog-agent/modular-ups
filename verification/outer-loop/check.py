"""Offline, deterministic generation of #50 calculations. No network or hardware."""
import os
import sys
import argparse
from csv import DictReader
from re import fullmatch
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
sys.dont_write_bytecode=True
import bridge
import inner, energy, network, survey, studies, pilot, sensors, ripple, admission
from guardband import combined
from bindings import bindings
from records import verify


def validate(data):
    cases=lambda name: {q['case']:q for q in data[name+'.csv']}
    loops=cases('Loop')
    assert loops['selected']['PM_deg']>=50. and loops['selected']['GM_dB']>=10.
    assert loops['interleaved']['radius']<1.<loops['free_unstable_test']['radius']
    assert loops['wire_10mF']['PM_deg']<50.
    assert cases('Bootstrap')['cold06']['screen']=='passive_unbounded'
    for table,source,load in [('Stack.csv','floor_W','need_W'),('Power.csv','available_W','load_W')]:
        for r in data[table]:
            assert r['gross_headroom_W']==r[source]-r[load] and r['recovery_margin_W']==''
    # Older comparisons remain regression cases only.
    assert cases('Stack')['unity']['spare_W']<0.
    assert cases('Stack')['stronger_plus_stack']['spare_W']>0.
    assert cases('Stack')['stronger_weak_inverter']['spare_W']<0.
    if 'Preview.csv' in data:
        tests=data['Preview.csv']
        reliable=[q for q in data['Sustained.csv'] if q['group']=='appointment']
        assert len(reliable)==72 and all(q['screen']=='averaged_only' for q in reliable)
        assert any('support' in q['screen'] and q['group']=='early' for q in data['Sustained.csv'])
        assert len(tests)==66 and all(q['screen']=='averaged_only' for q in tests)
        assert max(max(q['crossing_D503_us'],q['crossing_export_us']) for q in tests)<=2000.
    for name,minimum in [('Sources.csv',19),('PriceEvidence.csv',33)]:
        with (bridge.HERE/name).open() as source:
            lines=list(DictReader(source))
            assert len(lines)>=minimum
            for line in lines:
                assert line['status']=='HOLD' and line['authorized_J']=='0'
                assert fullmatch('[a-f0-9]{64}',line['response_SHA256'])
    for name in ('Quick','Dense'):
        if name+'.csv' not in data:
            continue
        trials=cases(name)
        assert trials['actual_fitted']['failures']>0 and trials['G_missed']['failures']>0
        for label in ('G_ABC_nom','G_AAA_slow','G_CCC_fast'):
            assert trials[label]['failures']==0, trials[label]


def run():
    cli=argparse.ArgumentParser(description=__doc__)
    ops=cli.add_mutually_exclusive_group(required=True)
    ops.add_argument('--write',action='store_true',help='regenerate the selected tables')
    ops.add_argument('--check',action='store_true',help='compare the selected tables byte for byte')
    cli.add_argument('--grid',action='store_true',help='also recalculate the denser studies')
    args=cli.parse_args()
    if not __debug__:
        raise RuntimeError('Enable Python assertions')
    model=bridge.Model()
    outputs={'Bindings.csv':list(bindings())}
    outputs.update(admission.reports())
    for module in (energy,inner,sensors,pilot,network,ripple,studies):
        print('Calculating',module.__name__,flush=True)
        outputs.update(module.reports() if module==energy else module.reports(model))
    print('Calculating quick sweep',flush=True)
    outputs['Quick.csv']=survey.campaign(model)[0]
    outputs['Margins.csv']=list(combined(outputs['Quick.csv'],outputs['Rails.csv'],outputs['Input.csv']))
    if args.grid:
        print('Calculating dense sweep',flush=True)
        summary,cases=survey.campaign(model,True)
        outputs['Dense.csv']=summary
        outputs['MarginsDense.csv']=list(combined(summary,outputs['Rails.csv'],outputs['Input.csv']))
        outputs['Preview.csv']=list(survey.preview(model))
        sustained,projection=survey.sustained(model)
        outputs['Sustained.csv']=sustained
        outputs['Projection.csv']=projection
        logs=[]
        for title in ('G_AAA_slow','G_ABC_nom','G_CCC_fast','G_missed','actual_fitted'):
            item,earlier=cases[title]
            result,trace=studies.run_case(model,title,survey.scenario(item),detail=True)
            assert result==earlier
            logs.extend(trace)
        outputs['Corners.csv']=logs
    validate(outputs)
    verify(bridge.HERE,outputs,args.write)
    print('Offline regulator study reproduced. HOLD, 0 J.')


if __name__=='__main__':
    run()
