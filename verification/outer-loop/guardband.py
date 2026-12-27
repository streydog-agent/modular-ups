"""Independent maxima, no favorable phase assignment or ripple cancellation."""
from records import row


def combined(summary,rails,inputs):
    def maximum(entries,key):
        return max(r[key] for r in entries)
    def high(key):
        return maximum(s,key)
    selected_inputs=[r for r in inputs if r['option']=='GYC1K560MCW1GS'
                     and r['lead_uH']>=.83 and not r['mismatch']]
    for name,clock in [('G','sync'),('G_route','sync'),('G_10u','sync'),('G_3u','sync'),
                       ('G','sliding'),('G','coincident'),('G_mismatch','sync')]:
        s=[q for q in rails if q['case']==name and q['mask']==7 and
           q['clock'] in (('locked','skew_low','skew_high') if clock=='sync' else (clock,))]
        if not s:
            continue
        for v in summary:
            if v['case'] not in ('G_AAA_slow','G_ABC_nom','G_CCC_fast','G_missed','G_1008us'):
                continue
            limits={
                'head_low_V':v['minimum_V']-46.10-high('head_peak_V'),
                'tee_low_V':v['low_tee_V']-46.10-high('tee_peak_V'),
                'J104_low_V':v['low_J104_V']-46.10-high('J104_peak_V'),
                'pin_low_if_unity_V':v['pin_minimum_V']-45.10-high('head_peak_V'),
                'head_trip_V':48.730-.100-v['maximum_V']-high('head_peak_V'),
                'head_ripple_V':.550-v['head_deviation_V']-high('head_peak_V'),
                'rise_tee_V':.190-v['steady_rise_V'],
                'J104_high_V':49.535-v['highest_tap_V']-high('J104_peak_V'),
                'total_ripple_V':1.20-v['worst_pp_V']-high('J104_pp_V'),
                'local_V':50.10-v['max_HV_V']-high('local_peak_V'),
                'post_rms_A':.30-v['RMS_post_A']-maximum(selected_inputs,'post_AC_A'),
                'post_rise_A':.60-v['rise_post_A']-maximum(selected_inputs,'post_abs_peak_A'),
                'post_pickup_A':12.553-v['max_post_A']-maximum(selected_inputs,'post_abs_peak_A'),
                'phase_A':15.-v['phase_A'],
                'branch_rms_A':.50-v['RMS_branch_A']-high('branch_rms_A'),
                'branch_rise_A':1.-v['rise_branch_A']-high('branch_peak_A'),
                'branch_crest_A':7.30-v['branch_A']-high('branch_peak_A'),
                'hybrid_A':2.80-high('corrected_A'),
            }
            failures=[q for q,m in limits.items() if m<0.]
            if v['failures']:
                failures.append('mean_or_protocol')
            if high('head_peak_V')>.020:
                failures.append('HF_budget')
            yield row(case=v['case'],route=name,clock=clock,**limits,
                      arithmetic=' '.join(failures) or 'independent_extrema_only')
