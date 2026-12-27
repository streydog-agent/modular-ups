"""Run with python3 -B verification/cost/redesign/test_model.py."""
from collections import Counter
from decimal import Decimal as D
from hashlib import sha256
from itertools import combinations
import unittest

from architecture import HERE, OFFERS, table
import model


class Redesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kit = {r['site']: r for r in table('Kit')}
        cls.orders = {r['mpn']: r for r in table('Orders')}
        cls.steps = {r['step']: r for r in table('Steps')}

    def test_snapshots(self):
        src = {r['file']: r['sha256'] for r in table('Inputs')}
        for k, target in [('verification/tap/Placement', 'S3Placement'),
                          ('electronics/distribution/SharedStation/TapPins', 'S3Pins'),
                          ('verification/cost/Support', 'Support'),
                          ('verification/shared/Feeders', 'Feeders')]:
            digest = sha256((HERE / (target + '.csv')).read_bytes()).hexdigest()
            self.assertEqual(src[k + '.csv'], digest)
        self.assertTrue(all(len(r['sha256']) == 64 and r['url'].startswith('https://')
                            for r in table('Sources')))
        self.assertEqual(len(table('S3')), 164)
        self.assertEqual(sum(len(s['Pin_order'].split()) for s in table('S3Pins')), 541)
        self.assertEqual(sum(s['Status'] == 'DNP' for s in table('S3')), 2)
        self.assertEqual([r['Key'] for r in table('S3Key') if r['Cold'] == '1'], ['H'] * 6)

    def test_accounting(self):
        for scenario in self.steps.values():
            name = scenario['step']
            rows = [r for r in table('Delta') if r['step'] == name]
            for band in model.BANDS:
                tag = 'delta_' + band
                self.assertEqual(sum(D(r[tag]) for r in rows), D(scenario[tag]))
        for b in model.BANDS:
            self.assertEqual(sum(D(r['cash_' + b]) for r in table('Kit')), D(self.steps['Candidate'][b]))
        self.assertEqual(self.steps['Base']['low'], '4968.07')
        self.assertEqual(self.steps['Candidate']['low'], '4858.08')
        self.assertEqual(self.steps['Shop']['delta_plan'], '-16.72')
        self.assertTrue(all(D(s['low']) > 2000 for s in table('Stress')))
        for step in ['Lap', 'Hybrid', 'Crest', 'Lean']:
            case = self.steps[step]
            self.assertEqual(D(case['low']) - D(case['delta_low']), D(self.steps['Candidate']['low']))

    def test_order_coverage(self):
        counts = Counter()
        for s in self.kit.values():
            if s['basis'] != 'Allowance':
                counts[s['mpn']] += int(s['units'])
        self.assertEqual(counts, {m: int(s['fitted']) for m, s in self.orders.items()})
        for code, s in self.orders.items():
            q = OFFERS[s['tag'], code]
            self.assertGreaterEqual(int(s['paid']), max(int(s['fitted']), int(q['moq'])))
            self.assertEqual(int(s['paid']) % int(q['increment']), 0)
            if s['basis'] == 'Counted':
                self.assertGreaterEqual(int(s['stock']), int(s['paid']))
        self.assertEqual(self.orders['WSK25122L000DEA']['basis'], 'Short')
        self.assertEqual(self.orders['LCMXO2-1200HC-6SG32I']['basis'], 'Counted')

    def test_single_purchase_pool(self):
        open_codes = {s['mpn'] for s in self.kit.values() if s['rate'] and s['mpn']}
        self.assertFalse(open_codes.intersection(self.orders))
        resistor = self.orders['RT0603BRD0778K7L']
        self.assertEqual(set(resistor['sites'].split(' | ')),
                         {'Cooling.R90331', 'Supervisor.R2153', 'Supervisor.R2154'})
        self.assertEqual((resistor['fitted'], resistor['paid'], resistor['cash_USD']),
                         ('5', '10', '0.85'))
        self.assertEqual(self.orders['NTS-450-148US']['vendor'], 'TRC Electronics')

    def test_protection_and_assembly(self):
        self.assertEqual(sum(int(s['units']) for s in self.kit.values() if s['group'] == 'Bare PCBs'), 10)
        for key in ['Front.K8101', 'Front.K90008', 'Front.U401', 'Control.U535', 'Power.U501',
                    'SharedStation.R9670', 'SharedStation.R9672', 'SharedStation.U97320',
                    'SharedStation.U97200', 'SharedStation.F9671', 'SharedStation.F9673',
                    'Tee.K90007', 'Disconnect.R90203.sense', 'Clip.FSRC', 'Power.R581']:
            self.assertEqual(self.kit[key]['units'], '3', key)
        for site in ['Control.R535', 'Control.R546', 'SharedStation.R97700',
                     'SharedStation.R97701', 'SharedHead.U91001', 'SharedStation.K9671']:
            self.assertNotIn(site, self.kit)
        for code, qty in [('TPS56C215RNNR', 2), ('UWE-12/10-Q48N-C', 1), ('NTS-450-148US', 1),
                          ('G7SA-3A1B DC12', 2), ('261G3-LPBK', 54), ('1331', 8), ('AQY410EHAX', 9),
                          ('TPSI3050QDWZRQ1', 6), ('IPT015N10N5ATMA1', 17)]:
            self.assertEqual(int(self.orders[code]['fitted']), qty)
        for key in ('U97300', 'R9682', 'U97322', 'U97310', 'U97311'):
            self.assertEqual(self.kit['SharedHead.' + key]['units'], '1')

    def test_sheet(self):
        rectangles = []
        for row in table('Sheet'):
            x, y, w, h = (float(row[s]) for s in ['x_mm', 'y_mm', 'blank_W_mm', 'blank_H_mm'])
            self.assertTrue(x >= 10 and y >= 10 and x + w <= 1209.2 and y + h <= 904.4)
            rectangles.append((x, y, x + w, y + h))
        self.assertEqual(len(rectangles), 24)
        for (x, y, x2, y2), (u, v, u2, v2) in combinations(rectangles, 2):
            self.assertTrue(x2 + 2 <= u or y2 + 2 <= v or u2 + 2 <= x or v2 + 2 <= y)

    def test_no_generalization(self):
        rails = table('Rail')
        self.assertTrue(all(min(float(r[k]) for k in ('UV_reserve_mV', 'OV_reserve_mV')) > 0
                            for r in rails if float(r['mOhm_each']) == 1))
        self.assertTrue(any(float(r['UV_reserve_mV']) < 0 for r in rails))
        self.assertTrue(any(float(r['max_us']) < 55 for r in table('Blackout')))
        self.assertTrue(any(float(r['after_V']) < 18 for r in table('Start')))
        self.assertTrue(all('brick' in r['veto'] for r in table('Demand') if r['stations'] == '6'))
        self.assertTrue(all(int(r['corners']) == 1024 for r in table('Harmonic')))


if __name__ == '__main__':
    unittest.main()
