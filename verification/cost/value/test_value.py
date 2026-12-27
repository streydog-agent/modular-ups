"""Independent arithmetic and interface checks. No product qualification."""
from collections import Counter
from decimal import Decimal as D, ROUND_HALF_UP
from itertools import combinations
import unittest

import fit
import sizing
import study as s


class Cash(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.primary = s.total()
        cls.lower = s.total('Budget')
        cls.choice = s.total('Guarded')
        cls.quotes = s.keylist(s.rows('Offers'),'mpn')
        cls.gaps = s.keylist(s.rows('Gaps'),'id')

    def test_breaks(self):
        q = dict(moq='3',step='5',stock='13',breaks='1@4 10@1 15@.34')
        self.assertEqual(s.screen(q,4)['buy'],10)
        self.assertEqual(s.screen(q,13)['grade'],'Short')
        self.assertEqual(s.screen(dict(q,stock='unknown'),4)['buy'],15)
        with self.assertRaises(ValueError):
            s.screen(dict(q,step='0'),2)
        with self.assertRaises(ValueError):
            s.screen(dict(q,breaks='5@3 5@5'),3)
        with self.assertRaises(ValueError):
            s.screen(dict(q,stock='several'),3)
        with self.assertRaises(ValueError):
            s.screen(q,0)

    def test_offline_sources(self):
        for source in s.rows('Sources')+s.rows('Offers')+s.rows('Inverters')+s.rows('Alternates'):
            self.assertRegex(source.get('sha256',source.get('digest')),r'^[a-f0-9]{64}$')
            self.assertRegex(source['observed'],r'^2026-12-2[67]')
            self.assertTrue(source.get('url',source.get('listing')).startswith('https://'))
        self.assertTrue(set(self.gaps).isdisjoint(self.quotes))
        self.assertEqual(len(self.gaps),29)
        self.assertFalse(any(q['maker'].startswith('See') for q in self.quotes.values()))

    def test_all_buy_quantities(self):
        # Independent enumeration, including economical overbuy and a short reel scenario.
        for result in (self.primary,self.lower,self.choice):
            sites = result['Placement']
            demand=Counter()
            for x in sites:
                demand[x['item']]+=int(x['per'])*(3 if x['zone'] in 'PCJS' else 1)
            orders=result['Orders']
            self.assertEqual(set(demand),set(self.gaps)|{x['mpn'] for x in orders})
            self.assertEqual(len(set((x['vendor'],x['sku'])for x in orders)),len(orders))
            for x in orders:
                q=self.quotes[x['mpn']]
                self.assertEqual(x['need'],demand[x['mpn']])
                breaks=[(int(k),D(v))for k,v in (y.split('@')for y in q['breaks'].split())]
                lo=max(x['need'],int(q['moq']),min(k for k,v in breaks))
                hi=max(lo,max(k for k,v in breaks))+int(q['step'])
                stock=q['stock']
                cover=int(stock)if stock.isdecimal()else 0 if 'out' in stock.lower() else None
                choices=[]
                for n in range(lo,hi):
                    if n%int(q['step']):
                        continue
                    unit=max((k,v)for k,v in breaks if k<=n)[1]
                    cost=(unit*n).quantize(D('.01'),rounding=ROUND_HALF_UP)
                    choices.append((bool(cover is not None and cover<n),cost,n,unit))
                short,cash,buy,unit=min(choices)
                self.assertEqual((x['cash'],x['buy'],x['unit']),(cash,buy,unit),x['mpn'])
                self.assertEqual(x['grade'],'Short' if short else (
                    'Unknown' if cover is None else 'Counted'))

    def test_r90331_regression_and_aliases(self):
        order=s.keylist(self.primary['Orders'],'mpn')
        self.assertEqual(order['UWE-12/10-Q48N-C']['need'],1)
        self.assertEqual(order['TPS56C215RNNR']['need'],2)
        self.assertEqual(order['TPS552892RYQR']['need'],1)
        self.assertEqual(order[s.GATE]['need'],31)
        self.assertEqual(order['WP45-10']['buy'],20)
        self.assertEqual(order['LMK316ABJ476ML-T']['buy'],25)
        self.assertEqual(order['0324015.MXP']['need'],6)
        self.assertEqual(order['0324010.MXP']['need'],6)
        self.assertEqual(order['0314010.MXP']['need'],8)
        self.assertEqual(order['0324.375VXP']['buy'],5)
        sites={r['site']:r['item'] for r in self.primary['Placement']}
        self.assertEqual(sites['F9673'],'0324.375VXP')
        for name in ('F2501','F9671','FU86'):
            self.assertEqual(sites[name],'0324015.MXP')
        # Guard against treating the same catalog item and an open allowance as two purchases.
        self.assertEqual(order['NTS-450-148GFCI']['cash'],D('165.37'))
        self.assertNotIn('NTS-450-148US',order)
        self.assertNotIn('SFS2-DC12V',order)
        self.assertEqual(sum(x['quantity'] for x in self.primary['Placement']
                             if x['site'] in ('JAWP','JAWN')),6)
        self.assertTrue(all(o['status']=='HOLD'for o in order.values()))

    def test_cash_and_contributions(self):
        for name,low,counted,gross in [
                ('Socket','3042.36','2177.95','3213.36'),
                ('Guarded','2921.84','2082.42','3092.84'),
                ('Budget','2877.58','2038.16','3048.58')]:
            orders=s.total(name)
            fab=s.board_schedule(name,3)
            a=s.summary(orders,fab,name,3)
            self.assertEqual(a['low'],D(low))
            self.assertEqual(a['Counted'],D(counted))
            self.assertEqual(a['Short'],D('108.38'))
            self.assertEqual(a['fab'],D(170))
            self.assertEqual(a['authorized_units']+a['authorized_J'],0)
            self.assertEqual(sum(i['low']for i in orders['Missing']),D('221.28'))
            self.assertEqual(s.build(orders,fab,a)[0]['gross'],D(gross))
            split=s.staged(name,fab)
            self.assertGreater(split[-1]['cumulative'],a['low'])
            self.assertEqual(sum(h['bare']for h in split),D(170))
            self.assertEqual(split[0]['bare'],D(100))
            self.assertEqual(split[1]['bare'],D(70))
        self.assertEqual(sum(r['saving']for r in s.supply_audit()),D('164.78'))

    def test_crosswalk(self):
        cross=s.keylist(s.rows('Crosswalk'),'previous')
        self.assertEqual(sum(int(r['positions'])for r in cross.values()),1941)
        self.assertEqual(sum(D(r['cash_low_9c9374a'])for r in cross.values()),D('4858.32'))
        sites={r['zone']+'.'+r['site']for r in self.primary['Placement']}
        for r in cross.values():
            self.assertTrue(set(r['value_sites'].split())<=sites,r['previous'])

    def test_fourth_cost(self):
        q=s.keylist(s.total('Budget',4)['Orders'],'mpn')
        self.assertEqual(q['NTS-450-148GFCI']['need'],1)
        self.assertEqual(q['LM5170QPHPRQ1']['need'],4)
        self.assertEqual(q['7126']['need'],2)
        self.assertEqual(q['WP45-10']['buy'],20)
        self.assertEqual(q['LLS1K682MELB']['need'],6)
        self.assertEqual(q['UWE-12/10-Q48N-C']['need'],1)


class Fit(unittest.TestCase):
    def test_boards(self):
        a=s.board_schedule('Socket',3)
        self.assertEqual([k['pools']for k in a],[1]*4)
        self.assertEqual(sum(k['pool']for k in a),170)
        self.assertEqual(sum(k['separate_orders']for k in a),172)
        self.assertEqual(sum(k['single_design_50']for k in a),D('399.95'))
        self.assertEqual(sum(k['six_layer_lot']for k in a),D('599.95'))
        self.assertEqual(sum(k['copies']for k in a),8)
        self.assertEqual(sum(k['copies']for k in s.board_schedule('Twin',3)),9)
        limits=list(fit.occupation('Socket',s.total()['Placement'],a))
        self.assertLess(max(k['allocated_pct']for k in limits),60.)
        self.assertGreater(max(k['no_backside_pct']for k in limits),75.)
        self.assertEqual(sum(1 for p in fit.major(a)if p['site'].startswith('F211')),6)

    def test_all_rectangles(self):
        rect=fit.stock()
        self.assertEqual(len(rect),sum(int(i['count'])for i in s.rows('Blanks')))
        for stock,(w,h,margin,kerf) in fit.STOCK.items():
            pieces=[i for i in rect if i['stock']==stock]
            for p in pieces:
                self.assertGreaterEqual(min(p['x'],p['y']),margin)
                self.assertLessEqual(p['x']+p['w']+margin,w)
                self.assertLessEqual(p['y']+p['d']+margin,h)
            for p,q in combinations(pieces,2):
                self.assertTrue(any(a[k]+a[j]+kerf<=b[k] for a,b in ((p,q),(q,p))
                                    for k,j in [('x','w'),('y','d')]))
        geom=fit.geometry()
        self.assertLess(geom['Volume'][1]['litres'],20)
        self.assertGreater(geom['Volume'][2]['litres'],20)
        self.assertEqual(geom['Bends'][2]['fits_122_mm'],'Refuse')

    def test_cuts(self):
        orders,_=s.wirecuts(3)
        for q in orders:
            self.assertEqual(sum(int(piece.split('=')[1])for piece in q['schedule'].split()),
                             q['used_mm'])
            self.assertLessEqual(q['used_mm'],q['stock_mm'])
        for mpn in s.WIRE:
            needed=sum(int(x['mm'])*int(x['per'])*(3 if x['host'] in 'JS' else 1)
                       for x in s.rows('Wiring')if x['mpn']==mpn)
            self.assertEqual(sum(x['used_mm'] for x in orders if x['item']==mpn),needed)


class Limits(unittest.TestCase):
    def test_transfer(self):
        data=list(sizing.transfers())
        trial=[t for t in data if t['case']=='Staged']
        self.assertEqual(len(trial),32)
        self.assertTrue(all(p['screen']=='Model only' for p in trial))
        self.assertTrue(all(p['min_bus']>47 and p['raw_A']<8
                            for p in trial))
        self.assertTrue(all(p['command_us']+p['slew_us']<20000
                            and p['final_delta']<=.300 for p in trial))
        self.assertEqual([p['screen']for p in data if p['case']=='Heavy'],
                         ['recovery','Model only'])
        self.assertGreater(next(p['raw_A']for p in data if p['case']=='Low R bypass'),70)
        self.assertTrue(all(min(p['Q_J'],p['R_J'])>=0 for p in data))
        self.assertLess(next(p['min_pin']for p in data if p['case']=='Long gap'),18)
        self.assertLess(max(abs(p['d_mV'])for p in sizing.pulse()),10.)

    def test_guard_and_filter(self):
        nominal=next(sizing.pickup())
        self.assertGreater(nominal['early_A'],12.50)
        self.assertLess(nominal['late_A']+.70,15)
        self.assertLess(nominal['inductive_time_ns'],50)
        record=list(sizing.ripple())
        self.assertLess(record[0]['early_peak_margin'],0)
        self.assertGreater(record[2]['early_peak_margin'],0)
        self.assertGreater(record[3]['ideal_AC_rms'],4.8)
        self.assertLess(record[4]['mean_room'],0)
        arcs=list(sizing.limits())
        self.assertGreater(arcs[-1]['rms_ceiling'],arcs[-1]['separate_rms_limit'])

    def test_run(self):
        a={r['case']:r for r in sizing.scenarios()}
        self.assertAlmostEqual(a['Low H']['margin_W'],7.375713,places=4)
        for key in ('Wide recovery','Inverter miss','Efficiency miss','10 A request','Early cutoff'):
            self.assertLess(a[key]['margin_W'],0)
        self.assertEqual(a['Off']['cmd'],0)
        self.assertGreater(a['Fourth hot']['rise_V'],.2)
        self.assertEqual(next(sizing.phase())['min_spacing_ns'],1660)
        trial=list(sizing.rail_drop())
        self.assertTrue(all(q['screen']=='Static only'for q in trial
                            if q['grade']=='moderate'and q['n']==3 and q['pole_mohm']==1))
        self.assertTrue(any(q['screen']=='Refuse'for q in trial
                            if q['grade']=='moderate'and q['n']==4 and q['pole_mohm']==1))

    def test_storage(self):
        bank={q['screen']:q for q in sizing.fuse()if q['axial']=='0324010.MXP'}
        self.assertGreater(bank['age']['total_mohm'],20)
        self.assertLess(bank['tight_retire']['total_mohm'],20)
        self.assertAlmostEqual(bank['new']['nominal_melt_A2s'],206)
        self.assertTrue(all(i['insufficient']for i in sizing.steps()if i['AC_step']==450))
        self.assertTrue(all(i['gate']=='Refuse'for i in sizing.cold_ramp()if i['mA']>=3))
        self.assertTrue(any(i['time_to_0p5_s']=='unreachable'for i in sizing.discharge()))
        self.assertLess(list(sizing.timing())[-1]['before_30s'],0)

    def test_fail_closed_dc(self):
        stops=list(sizing.shutdown())
        self.assertLess(stops[0]['total_us'],150)
        self.assertTrue(all(z['gate']=='Refuse'for z in stops[1:]))
        first=next(t for t in sizing.outlet_energy() if t['C_mF']==3 and t['V']==45)
        self.assertAlmostEqual(first['DC_500W_ms'],1.512)
        for t in sizing.bank_gate():
            if t['one_mF']<6 or t['hot_mohm']>18:
                self.assertEqual(t['cap_esr_screen'],'Refuse')
            if t['initial_no_extra_load']==46:
                self.assertTrue(t['below'])
        self.assertEqual(list(s.selection())[2]['additional'],D('11.46'))

    def test_outlet(self):
        q=list(sizing.dock())
        self.assertEqual(q[0]['required_inverter_W'],450)
        self.assertGreater(q[3]['required_inverter_W'],456)
        self.assertLess(q[6]['terminal_V'],45)
        self.assertLess(list(sizing.observation())[2]['corresponding_lower_W'],413)
        self.assertAlmostEqual(q[0]['terminal_V'],45.033333,5)


if __name__=='__main__':
    unittest.main()
