"""Regenerate B3 offline study. From repository root, run with -B."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import argparse
import csv
import io
from math import isfinite
from time import monotonic
from xml.etree import ElementTree

import bank
from bank import HERE, read
import endpoint
import island
import retry
import sharing
import surge


def table(rows):
    stream=io.StringIO()
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow([*rows[0],'clearance'])
    for row in rows:
        assert list(row)==list(rows[0])
        def show(x):
            if isinstance(x,(str,int)): return x
            assert isfinite(x)
            return f'{x:.6f}' if abs(x)>=.5e-6 else '0.000000'
        writer.writerow([*(show(v) for v in row.values()),'HOLD'])
    return stream.getvalue()


def check(write):
    start=monotonic()
    total=0
    def record(name,rows):
        nonlocal total
        rows=list(rows)
        total+=len(rows)
        file(name+'.csv',table(rows))

    def file(name,text):
        p=HERE/name
        if write: p.write_text(text)
        elif not p.exists() or p.read_text()!=text:
            raise SystemExit(f'B3 comparison failed for {name}')

    ph=read(HERE.parent/'network/Phases.csv')
    assert tuple(float(r['nominal_ns'])/1000 for r in ph if r['n']=='3' and r['leg']=='1')==sharing.LEGS
    assert abs(endpoint.RBR-sharing.BR)<1.e-12 and bank.FSUM==sharing.SUM
    assert abs(bank.b2()[0]-570.913824)<1e-5
    assert abs(bank.C_HV*1.e6-1324.5498)<1e-4
    corrected=bank.audit()
    t=next(r for r in corrected if r['ticks']==600 and r['case']=='one open' and r['start_V']==47.6)
    assert t['old_OV_room_us'] < -300 and .2508<t['tail_J']<.2509
    record('Pending',corrected)
    record('Review',surge.peer())
    record('Bank',bank.ripple())
    record('Service',bank.discharge())
    record('Prospective',bank.shorts())
    record('Reach',endpoint.reach())
    record('Return',endpoint.returns())
    record('Freewheel',endpoint.freewheel())
    record('Isolated',endpoint.islands())
    record('Pins',retry.thresholds())
    record('Contact',retry.contacts())
    record('Wire',retry.proof())
    record('Reset',retry.sequence())
    record('Reverse',surge.reverse())
    record('Weld',surge.welds())
    sag,loss=bank.sag()
    record('Sag',sag)
    edge=list(endpoint.edges())
    assert max(x['peak_V'] for x in edge)>100.
    record('Edge',edge)
    hf,members=sharing.run()
    record('Switching',hf)
    record('Members',members)
    crest={label:max(x['HV_pk_V']-x['HV_dc_V'] for x in hf if x['case']==label) for label in ('high','640')}
    rejected,feeds=endpoint.reject(crest)
    record('Reject',rejected)
    opened,curves=island.run_cases()
    assert any(x['case']=='600 no C502' and x['HV_LOCAL_max_V']<80 for x in opened)
    assert any(x['HV_above95_longest_ns']>50 for x in opened)
    record('Island',opened)
    from figure import chart
    graph=chart(feeds,loss,curves)
    ElementTree.fromstring(graph)
    file('Stress.svg',graph)
    print(f'B3 HOLD | {total} rows, figure, energy and adversarial checks | {monotonic()-start:.2f} s')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    group=cli.add_mutually_exclusive_group(required=True)
    group.add_argument('--check',action='store_true')
    group.add_argument('--write',action='store_true')
    check(cli.parse_args().write)
