"""Independent arithmetic and counterexamples for the cost study."""
from collections import Counter
from decimal import Decimal as D
from itertools import combinations
import unittest

import absorption
import bench
import fit
from study import rows, keylist, money


class Bench(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=bench.kit()
        cls.o=keylist(cls.r['Orders'],'mpn')
        cls.b=bench.boards(3)

    def test_quantities(self):
        count=Counter()
        for x in self.r['Placement']:
            n=3 if x['zone'] in 'JPCS' else 1
            count[x['item']]+=n*int(x['per'])
        for x in self.r['Orders']:
            self.assertEqual(count.pop(x['mpn']),x['need'])
        for x in self.r['Missing']:
            self.assertEqual(count.pop(x['id']),x['need'])
        self.assertEqual(len(count),0)
        self.assertEqual(sum(x['need'] for x in self.r['Missing']),72)
        for m,q in [('GYC1K560MCW1GS',21),('FS32X225K101EGG',291),
                    ('LM74502DDFR',19),('TPSI3050DWZR',19),('CRSM038N10N4',84),
                    ('CSS4J-4026R-1L00F',3),('NTS-450-148GFCI',1),('3365/26',3)]:
            self.assertEqual(self.o[m]['need'],q)
        p={(x['zone'],x['site']):int(x['per']) for x in self.r['Placement']}
        self.assertEqual(p['P','Q401/2']+p['P','Q403..08'],8)
        self.assertEqual(p['B','Q21'],4)
        self.assertEqual(p['B','Q24'],6)
        self.assertEqual(sum(q for (z,k),q in p.items() if k.startswith('M1')),102)

    def test_cash_and_import(self):
        a=keylist(rows('Offers'),'mpn')
        a.update(keylist(rows('AlternateOffers'),'mpn'))
        for m,o in self.o.items():
            r=a[m]
            breaks={int(j):D(v) for j,v in (s.split('@') for s in r['breaks'].split())}
            price=breaks[max(i for i in breaks if i<=o['buy'])]
            self.assertGreaterEqual(o['buy'],int(r['moq']))
            self.assertEqual(o['buy']%int(r['step']),0)
            if r['stock'].isdigit():
                self.assertLessEqual(o['buy'],int(r['stock']))
            self.assertEqual(money(price*o['buy']),o['cash'])
            self.assertEqual(o['status'],'HOLD')
        self.assertEqual(sum(x['cash'] for x in self.o.values()),D('2195.57'))
        self.assertEqual(sum(x['grade']=='Unknown' for x in self.o.values()),6)
        self.assertEqual(bench.lock(self.r)['USD'],D('457.53'))
        for r in rows('BenchSources'):
            self.assertEqual(len(r['SHA256']),64)
        for r in self.r['Cuts']:
            self.assertGreaterEqual(r['waste_mm'],0)

    def test_economics(self):
        base=bench.summary(self.r,self.b,'Bench',3)
        self.assertEqual(base['low'],D('2599.40'))
        self.assertEqual(base['fab'],D('174.00'))
        b=list(bench.landed(self.r,self.b,base,D('457.53')))
        self.assertEqual([i['gross'] for i in b[:3]],list(map(D,('2789.40','5994.90','4211.77'))))
        for s in bench.ladder(base,D('457.53'),b):
            list_cap=s['remaining_list_limit']
            self.assertLess(abs((s['fixed_USD']+list_cap*(1+s['duty_rate']*
                s['import_USD']/s['list_USD']))*(1+s['tax_rate'])-2000),D('.01'))
        self.assertEqual(s['gross'],D('3311.80'))
        self.assertEqual(s['cut_list_pct'],D('52.58'))
        self.assertEqual(list(bench.phases(self.r,self.b))[-1]['cumulative'],D('2723.69'))
        work=next(bench.labor(self.r))
        self.assertEqual((work['smt'],work['hole'],work['crimp']),(5845,86,224))

    def test_physical(self):
        d=keylist(list(fit.occupation('Bench',self.r['Placement'],self.b)),'host')
        self.assertGreater(d['C']['allocated_pct']+100*65*4.2/d['C']['both_mm2'],60)
        self.assertGreater(d['B']['no_backside_pct'],80)
        self.assertEqual(sum(x['pool'] for x in self.b),D('174.00'))
        sheets=bench.aluminium()
        self.assertEqual(sum(r['piece'].startswith('FIN') for r in sheets),42)
        for a,b in combinations(sheets,2):
            self.assertTrue(any(v[axis]+v[extent]+2<=w[axis] for v,w in ((a,b),(b,a))
                                for axis,extent in [('x','w'),('y','d')]))

    def test_pulse_and_residual(self):
        pulse=list(absorption.pulse())
        for a,b in zip(pulse[::2],pulse[1::2]):
            self.assertLess(abs(a['peak_V']-b['peak_V']),.002)
            self.assertLess(abs(a['error_nJ']),.0005)
            self.assertLess(abs(a['kcl_pA']),1)
            self.assertGreater(b['post_mJ'],0)
        by_name={x['case']:x for x in pulse}
        self.assertLess(by_name['one hybrid lost']['peak_V'],52.4)
        self.assertGreater(by_name['shared land']['peak_V'],53)
        self.assertGreater(by_name['late protection']['peak_V'],52.5)
        self.assertGreater(by_name['low count']['peak_V'],52.5)
        for row in absorption.pilot():
            if row['LLS_each_mA']==2.213 or row['X_each_mA']==.015:
                self.assertEqual(row['gate'],'refuse')
            if row['gate']=='conditional':
                self.assertLess(row['local_mA']*21.2,81.5)
                self.assertLess(row['bank_mA']*23.3,90)
        self.assertEqual(sum(x['screen']=='refuse' for x in absorption.service()),2)

    def test_power(self):
        a,b,*rest=list(absorption.power())
        self.assertLess(a['margin_W'],0)
        self.assertGreater(b['margin_W'],13)
        self.assertIn('unverified',b['gate'])
        for r in [a,b]+rest:
            self.assertLessEqual((r['cmd_A']+.2)*r['post_max_V']*r['boost_max'],276.0001)
            self.assertAlmostEqual(r['margin_W']+r['reserve_W']+r['head_extra_W']+
                       r['aux_feed_W']+r['load_feed_W']+r['dock_loss_W'],r['capacity_W'])
            self.assertNotEqual(r['gate'],'arithmetic only')


if __name__=='__main__':
    unittest.main()
