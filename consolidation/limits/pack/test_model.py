"""No board I/O. Fixtures use the inhibited C host receipts as data."""
import csv
import itertools
import math
import unittest
import model as m

with m.SOURCE.open() as f:
    CASES={r['case']:r for r in csv.DictReader(f)}

def fixture(**kw):
    base=dict(battery_mA=12000,system_mA=11295,aux_high_mA=800,tracking_mA=100,
              command_limit_mA=6100,policy='USER_LIMIT',programmed_mA=7000,
              proof_current=True)
    return m.study(**(base|kw))

class Test(unittest.TestCase):
    def inhibited(self,r):
        self.assertEqual((r.HARD_OK,r.authorized_W,r.release),(0,0,'HOLD'))
        self.assertEqual((r.static_word,r.study_word,r.estimated_boost_mA),(0,0,0))

    def test_host(self):
        for key,row in CASES.items():
            self.inhibited(m.from_row(row))
            r=m.from_row(row,proof_current=True)
            self.assertEqual((r.HARD_OK,r.authorized_W,r.release),(0,0,'HOLD'))
            if key in ('expired','pack_disabled'):
                self.inhibited(r)
            else:
                self.assertGreater(r.study_word,0,key)
                self.assertEqual(r.cap_mA,int(row['post_limit_mA']))
                self.assertLessEqual(r.estimated_boost_mA,int(row['command_limit_mA']))
                self.assertLessEqual(r.arrest_ceiling_mA,r.cap_mA)
                self.assertGreater(m.envelope(r.study_word+1)['arrest_mA'],r.cap_mA)
                self.assertLessEqual(m.envelope(r.static_word)['late_mA'],r.cap_mA)
                self.assertGreater(m.envelope(r.static_word+1)['late_mA'],r.cap_mA)
        self.assertEqual(m.from_row(CASES['pack_program'],True),fixture())
        self.assertEqual((fixture().static_word,fixture().study_word,fixture().estimated_boost_mA),(258,247,4762))

    def test_invalid(self):
        for key,vals in [('policy',['UNKNOWN','USE_QUALIFIED']),('proof_current',[False,None,1]),
                         ('isolated',[True,0]),('programmed_mA',[0,-1,None,True,1,200,7000.0,65536]),
                         ('battery_mA',[0,-1]),('system_mA',[0]),('aux_high_mA',[6500,-1]),
                         ('tracking_mA',[6500,-1]),('command_limit_mA',[0,-1])]:
            for x in vals:self.inhibited(fixture(**{key:x}))
        for key,val in [('post_limit_mA','6999'),('programmed_mA',''),('isolated','2'),('release','GO'),
                        ('tracking_mA','0.1'),('authorized_W','1'),('programmed_mA','-3000')]:
            self.inhibited(m.from_row(CASES['pack_program']|{key:val},True))
        self.inhibited(m.from_row({},True))
        self.inhibited(fixture(battery_mA=23000,system_mA=23000,programmed_mA=23000))

    def test_clipping(self):
        self.assertEqual(fixture(programmed_mA=17000).cap_mA,11295)
        self.assertEqual(fixture(battery_mA=5000).cap_mA,5000)
        self.assertEqual(fixture(command_limit_mA=100).estimated_boost_mA,100)
        self.assertEqual(fixture(policy='USE_QUALIFIED',programmed_mA=0).cap_mA,11295)

    def test_monotonic_all_words(self):
        prior=m.envelope(1)
        for i in range(2,m.COUNTS):
            e=m.envelope(i)
            for k in ['low_set_mV','high_set_mV','late_mA','early_mA','arrest_mA']:
                self.assertGreaterEqual(e[k],prior[k])
            prior=e

    def test_direct_RC(self):
        # Solve directly for each constant exponential pair without the
        # conservative duty transformation in envelope(). Include both ±Q edges.
        for w in (92,208,247,258,364,415,750):
            e=m.envelope(w)
            for r,c,f,on,off,sign in itertools.product(
                (m.RMIN,m.RMAX),(m.CMIN,m.CMAX),(m.FMIN,m.FMAX),
                (0,m.RON),(0,m.RON),(-1,1)):
                d=(w+sign*m.WIDTH_ERROR)/m.COUNTS
                a=math.exp(-d/f/((r+on)*c))
                b=math.exp(-(1-d)/f/((r+off)*c))
                ref=m.VREF*(1+sign*.001)
                q=sign*m.Q/c
                low=((ref*(1-a)+q)*b+q)/(1-a*b)
                high=ref*(1-a)+low*a+q
                self.assertGreaterEqual(min(low,high,low-q,high-q)*1000,e['low_set_mV'])
                self.assertLessEqual(max(low,high,low-q,high-q)*1000,e['high_set_mV'])
        self.assertLess(2.51*math.exp(-.012/m.TAU_SET),.00025)

if __name__=='__main__':
    unittest.main()
