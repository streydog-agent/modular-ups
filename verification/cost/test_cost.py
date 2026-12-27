"""Directed accounting checks, no builds or purchases."""
from decimal import Decimal as D
import unittest

import cost
from population import population


class Prices(unittest.TestCase):
    def setUp(self):
        self.terms = {'mpn': 'example', 'channel': 'Catalog', 'moq': '5', 'increment': '5',
                      'stock': '15', 'tiers': {1: D('2'), 12: D('1')}}

    def test_packs_breaks_and_stock(self):
        line = cost.evaluate(self.terms, 8)
        # The 12+ price requires buying 15 because the step is five.
        self.assertEqual((line['minimum'], line['buy'], line['cash']), (10, 15, D('15')))
        some = cost.evaluate(dict(self.terms, stock='10'), 8)
        self.assertEqual((some['buy'], some['kind']), (10, 'Counted'))
        short = cost.evaluate(dict(self.terms, stock='7'), 8)
        self.assertEqual(short['kind'], 'Short')
        self.assertEqual(cost.evaluate(dict(self.terms, stock='InStock'), 8)['kind'], 'Flag')
        self.assertEqual(cost.evaluate(dict(self.terms, channel='Assembly'), 8)['kind'], 'Assembly')
        self.assertEqual(cost.evaluate(dict(self.terms, channel='Reel'), 8)['kind'], 'Reel')

    def test_dont_extend_an_unknown_price_downward(self):
        with self.assertRaises(AssertionError):
            cost.evaluate(dict(self.terms, tiers={10: D('1')}), 4)

    def test_rounding_and_split(self):
        self.assertEqual(cost.cents(D('0.005')), D('0.01'))
        from population import Site
        sites = {name: Site(name, 'example', 1, 'example', 'code') for name in ('b', 'c', 'a')}
        q = dict(self.terms, tiers={1: D('0.015')}, moq=1, increment=1)
        _, lines, fit, _ = cost.pricing(sites, {'code': q}, {})
        self.assertEqual(lines['code']['fit'], D('0.05'))
        self.assertEqual(fit, {'a': D('0.02'), 'b': D('0.02'), 'c': D('0.01')})

    def test_missing_gap_fails(self):
        from population import Site
        with self.assertRaises(AssertionError):
            cost.pricing({'a': Site('a', 'example', 1, 'example', 'code')}, {}, {})


class Compact(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sites, cls.ex = population()
        cls.quotes = cost.offers()
        cls.gaps = cost.indexed('Unpriced', 'mpn')
        cls.qty, cls.lines, cls.fit, _ = cost.pricing(cls.sites, cls.quotes, cls.gaps)

    def test_physical_boundaries(self):
        _, boards, assembly = cost.support(self.sites)
        cost.scope_checks(self.sites, self.qty, boards)
        self.assertEqual(assembly, {'SMT': 1258, 'HAND': 16})
        self.assertEqual(self.qty['CSS4J-4026K-5L00F'], 9)
        self.assertEqual(self.qty['BSC035N10NS5ATMA1'], 32)
        self.assertEqual(self.qty['WSK25122L000DEA'], 9)
        self.assertEqual(self.sites['Harness.Return'].qty, 6)
        self.assertEqual(sum(s.qty for s in self.sites.values() if s.rate == 'FACE') * 6, 42)
        self.assertEqual(self.sites['SharedHead.C91001'].qty, 4)
        self.assertFalse(any(k.startswith('Pod.') or '.INT' in k for k in self.sites))
        self.assertIn(('SharedHead', 'U91001', 'Covered by Carrier.U2501'), self.ex)
        self.assertNotIn('SharedHead.U91001', self.sites)

    def test_no_silicon_service_reel_or_unmatched_in_catalog(self):
        fitted = sum(self.fit.values())
        self.assertFalse(any(k in self.fit for k, v in self.sites.items() if v.mpn in self.gaps))
        self.assertEqual(fitted, sum(l['fit'] for l in self.lines.values() if l['kind'] in cost.CATALOG))
        self.assertTrue(all(l['cash'] <= l['min_cash'] and l['cash'] >= l['fit']
                            for l in self.lines.values() if 'fit' in l))
        self.assertTrue(all(l['buy'] <= int(self.quotes[k]['stock'])
                            for k, l in self.lines.items() if l['kind'] == 'Counted'))

    def test_six_boards_and_wire_lots(self):
        _, _, _, items = cost.allowances(self.sites, cost.indexed('Rates', 'rate'), self.gaps,
                                         cost.indexed('Fabrication', 'board'))
        purchase = {r[0]: r[3] for r in items}
        self.assertEqual([purchase[k] for k in ('WIRE10', 'WIRE24', 'WIRE16')], [15, 71, 2])
        self.assertEqual([purchase[k] for k in ('Control', 'Power', 'Carrier', 'ClockHead',
                                                'Supervisor', 'Tail')], [3, 3, 1, 3, 1, 3])


if __name__ == '__main__':
    unittest.main()
