"""Regression tests of the arithmetic, independent of hardware or firmware."""
import unittest
from model import (contact, divider, bead, proof, thresholds, precharge,
                   peak, Source, flow, evaluate, aux, energy, useful)


class Sensor(unittest.TestCase):
    def test_contact(self):
        m = contact()
        self.assertAlmostEqual(m['attenuation'], .990119, 6)
        self.assertAlmostEqual(m['step_V'], .1976, 4)
        self.assertGreater(m['slot_left_s'], .0015)
        self.assertTrue(proof(.001, m['step_V']+.001, .001))

    def test_invalid_proof(self):
        for triple in [(0,0,0), (0,.122,0), (.055,.25,.055),
                       (0,.200,.006), (0,.28,0), (0,float('nan'),0)]:
            self.assertFalse(proof(*triple))

    def test_thermistors(self):
        for ohm in (0, 3019.7, 4158.3, 10000, 27348):
            self.assertAlmostEqual(bead(divider(ohm,400),400),ohm)
        self.assertAlmostEqual(divider(10000),.49975,5)
        with self.assertRaises(ValueError):
            bead(divider(float('inf')))

    def test_thresholds(self):
        for r,rising,lo,hi in [(140000,True,8.707,9.521),
                               (140000,False,7.930,8.663),
                               (604000,True,35.627,38.986),
                               (604000,False,32.446,35.473)]:
            a,b = thresholds(r,rising)
            self.assertAlmostEqual(a,lo,delta=.001)
            self.assertAlmostEqual(b,hi,delta=.001)


class Faults(unittest.TestCase):
    def test_tail(self):
        q = precharge()
        self.assertAlmostEqual(q['limit_V'],.08801)
        self.assertAlmostEqual(q['no_leak_energy_J'],102.4)
        self.assertTrue(22 < q['earliest_after_hold_s'] < 32)
        self.assertGreater(precharge(leak=.004)['earliest_after_hold_s'],32)
        self.assertEqual(precharge(leak=.005)['earliest_after_hold_s'],float('inf'))

    def test_fault_integrator(self):
        for u,c,l,k,s,value in [(39,235,68,float('inf'),None,69.9),
                                (39,235,68,27,13.6e-6,141.1),
                                (31.5,470,54.4,float('inf'),None,87.5)]:
            for dt in (50e-9,25e-9):
                i,t = peak(u,c*1e-6,l*1e-6,knee=k,saturated=s,dt=dt)
                self.assertAlmostEqual(i,value,delta=.08)
                self.assertLess(t,.00025)
        i,_ = peak(39,235e-6,68e-6,0)
        self.assertAlmostEqual(i,39*(235/68)**.5,places=4)

    def test_bank(self):
        self.assertAlmostEqual(energy(.12,48,46),11.28)
        self.assertAlmostEqual(energy(.18,48,46)/220,.0769,4)


class Dispatch(unittest.TestCase):
    def test_reserve(self):
        for off,w,uncapped in [(0,2443.58,1679.38),(1,2255.62,1544.04),
                               (2,2067.65,1408.71)]:
            q = evaluate('H'*(12-off)+'-'*off+'LL')
            self.assertAlmostEqual(q['low_W'],w,2)
            self.assertAlmostEqual(q['uncapped_W'],uncapped,2)
            self.assertLessEqual(q['useful_W'],1500)
        self.assertAlmostEqual(evaluate('HLH-')['useful_W'],258.34,2)
        self.assertEqual(evaluate('---')['useful_W'],0)
        self.assertEqual(useful(100)[-1],0)

    def test_envelope(self):
        for n in (1,3,14,16):
            for order in ['H'*n,'L'*n,'-'*n, 'H'*(n-1)+'-']:
                for r in (.35,.50,.60):
                    q = evaluate(order,r,enforce_path=True)
                    self.assertLessEqual(q['rise_mV'],200)
                    self.assertLessEqual(q['high_W'],2944)
                    self.assertLessEqual(q['first_A'],64)
        self.assertEqual(Source(24,0).cap,0.)
        self.assertEqual(Source(10,12).cap,0.)
        self.assertLess(Source(24,26).cap,9.)

    def test_direction(self):
        seg,dv,loss = flow([-1,-2],[.1,.2],.01)
        self.assertEqual(seg,[-3,-2])
        self.assertAlmostEqual(dv[-1],-.73)
        self.assertAlmostEqual(loss,1.79)
        self.assertGreater(aux(16,16)['first_segment_A'],0)
        self.assertLess(aux(16,0)['first_segment_A'],0)

    def test_section49(self):
        order = 'H'*12+'LL'
        q = evaluate(order)
        self.assertAlmostEqual(q['sum_segment_A'],441.67,2)
        self.assertAlmostEqual(q['rise_mV'],179.68,2)
        self.assertAlmostEqual(q['loss_W'],8.26,2)
        self.assertAlmostEqual(q['low_W']-q['loss_W'],
                               evaluate(order,net_efficiency=False)['low_W'])
        self.assertFalse(evaluate(order,.50)['within_200mV'])
        self.assertLess(evaluate(order,.50,enforce_path=True)['useful_W'],1500)
        self.assertGreater(evaluate(order[::-1])['rise_mV'],q['rise_mV'])

    def test_far_envelope(self):
        for total,dv,watts in [(41.15,.306,11.19),(64,.388,19.58),(70,.399,21.11)]:
            s = [min(total,5*(16-i)) for i in range(16)]
            _,d,p = flow([x-y for x,y in zip(s,s[1:]+[0])],[.0006]*16,0)
            self.assertAlmostEqual(d[-1],dv,3)
            self.assertAlmostEqual(p,watts,delta=.0050001)  # 21.105 W rounds half up in §49

    def test_reject_inconsistent_inputs(self):
        with self.assertRaises(ValueError):
            evaluate('')
        with self.assertRaises(ValueError):
            evaluate('H'*17)
        with self.assertRaises(ValueError):
            flow([1,1],[1],.01)
        with self.assertRaises(ValueError):
            Source(12,12.2).power(10)


if __name__=='__main__':
    unittest.main()
