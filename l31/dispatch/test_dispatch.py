import unittest
from dataclasses import replace
from screening import Study,Replay,Proof,solve,trial,transfer
from study import assumptions,chain,change,transition,cases
from life import Face,record

class Screening(unittest.TestCase):
    def setUp(self):
        self.m=chain('HHH')
        self.p=assumptions(self.m)
    def test_no_permission(self):
        self.assertEqual(Replay().authorized_W,0)
        self.assertEqual(trial(self.m),'ROSTER')
        self.assertEqual(trial(self.m,self.p),'STUDY ONLY')
    def test_limits(self):
        p=self.p
        for field in ('thermal_W','transient_W','approved_VA','approved_line_A'):
            for x in (0,float('nan'),float('inf'),None):
                self.assertNotEqual(trial(self.m,replace(p,**{field:x})),'STUDY ONLY')
        for field in ('manual_reset','protection_ok','session_ok','contacts_open','isolation_confirmed','service_ok','setting_fresh','decay_proved'):
            self.assertEqual(trial(self.m,replace(p,**{field:False})),'INHIBIT')
    def test_hold(self):
        self.assertEqual(trial(self.m,replace(self.p,loss_latched=True)),'LOSS')
        self.assertEqual(trial(self.m,replace(self.p,profile=450,echo=450)),'PROFILE')
        self.assertEqual(trial(self.m,replace(self.p,echo=0)),'PROFILE')
        self.assertEqual(trial(self.m,replace(self.p,installed=999)),'PROFILE')
        self.assertEqual(trial(self.m,assumptions(self.m,600,1500)),'CAPACITY')
        self.assertEqual(trial(self.m,assumptions(self.m,600,450)),'CAPACITY')
    def test_roster(self):
        for order in ('','H'*17):
            with self.assertRaises(ValueError):chain(order)
        with self.assertRaises(ValueError): Study(self.m.nodes[:1]*3,0)
        self.assertEqual(trial(self.m,replace(self.p,enrolled=self.m.ids[::-1])),'ROSTER')
        with self.assertRaises(ValueError):change(self.m,lo=29.)
        with self.assertRaises(ValueError):change(self.m,hi=float('nan'))
        with self.assertRaises(ValueError):chain('H',loop=0)
    def test_break_expiry(self):
        for ages in [(3,0,0),(0,60,0),(0,0,300),(0,-1,0),(float('nan'),0,0)]:
            self.assertEqual(trial(self.m,replace(self.p,age_ms=(ages,)*3)),'STALE')
        self.assertEqual(trial(self.m,replace(self.p,age_ms=((2,59,299),)*3)),'STUDY ONLY')
        self.assertEqual(trial(self.m,replace(self.p,all_taps_V=(46.,46.,50.01))),'TAP')
        self.assertEqual(trial(self.m,replace(self.p,all_segment_proofs=((True,)*3,)*3)),'BREAK')
    def test_session_and_sequence(self):
        r=Replay()
        self.assertEqual(r.commission(21,65535,self.m,self.p),'STUDY ONLY')
        self.assertEqual(r.next(21,0,self.m,self.p),'STUDY ONLY')
        self.assertEqual(r.next(21,0,self.m,self.p),'LOCKED')
        self.assertEqual(r.next(21,1,self.m,self.p),'LOCKED')
        self.assertEqual(r.commission(21,1,self.m,self.p),'LOCKED')
        self.assertEqual(r.commission(22,1,self.m,self.p),'STUDY ONLY')
        self.assertEqual(r.next(22,2,self.m,replace(self.p,loss_latched=True)),'LOCKED')
        self.assertEqual(r.next(22,3,self.m,self.p),'LOCKED')
        self.assertEqual(r.commission(23,1,self.m,self.p),'STUDY ONLY')
        self.assertEqual(r.next(23,2,self.m,assumptions(self.m,200)),'LOCKED')
        self.assertEqual(r.commission(24,1,self.m,self.p),'STUDY ONLY')
        self.assertEqual(r.next(24,3,self.m,self.p),'LOCKED')
        self.assertEqual(r.commission(25,1,self.m,self.p),'STUDY ONLY')
        self.assertEqual(r.next(26,2,self.m,self.p),'LOCKED')
    def test_rebound_invalidates_pending_command(self):
        m=chain('H'*12+'LL')
        wider=change(m,hi=26)
        old=solve(m)
        with self.assertRaises(ValueError):
            transfer(wider,old.commands_mA,solve(wider).commands_mA)
        self.assertEqual(solve(wider).commands_mA,(8553,)*12+(9000,9000))
        self.assertAlmostEqual(solve(wider.omit(1)).useful_W,1469.2736512)
        self.assertEqual(solve(wider.omit(1)).step(1500),1380)
    def test_heterogeneous(self):
        m=dict(cases())['Three mixed 10 8 6 A']
        self.assertEqual(solve(m).commands_mA,(9000,7100,5100))
        self.assertEqual([solve(mm).step(450) for mm in [m,m.omit(1),m.omit(2),m.omit(3)]],[100,0,0,100])
        self.assertAlmostEqual(solve(m).useful_W,194.8864)
        self.assertEqual(solve(m.omit(1).omit(2).omit(3)).useful_W,0)
    def test_mixed_before_decay(self):
        m=chain('H'*12+'LL',.4)
        q,r=transition(m,1)
        self.assertFalse(r.feasible)
        self.assertGreater(r.rise_mV,200)
        self.assertTrue(q.feasible)
        with self.assertRaises(ValueError):transfer(m.omit(1),solve(m).commands_mA,q.commands_mA)
    def test_loss_accounting(self):
        net=solve(self.m)
        tee=solve(replace(self.m,net_efficiency=False))
        self.assertAlmostEqual(net.floor_W-tee.floor_W,tee.path_loss_W)
        self.assertLess(tee.useful_W,net.useful_W)
        self.assertEqual(solve(change(self.m,lo=21.5)).step(450),200)
        self.assertLessEqual(solve(chain('H'*16,.4,25)).rise_mV,175)

class Lifecycle(unittest.TestCase):
    def test_counts(self):
        a=Face('A')
        b=Face('B','cap')
        c=Face('C','cover')
        for i in range(40):
            record(a,b,'deployment')
            record(a,c,'cover')
        self.assertEqual(a.status(),'INSPECT')
        a.inspect()
        self.assertEqual(a.status(),'MONITOR')
        for i in range(10):
            record(a,b,'repair')
            record(a,c,'cover',True)
        self.assertEqual(a.status(),'RETIRE')
        self.assertEqual((b.count,c.count),(50,50))
        record(b,c,'cover',False)
        self.assertEqual((b.count,c.count),(50,50))
        with self.assertRaises(ValueError):record(b,a,'cover',False)
    def test_unknown(self):
        self.assertEqual(Face('B',history=False).status(),'RETIRE')
        self.assertEqual(Face('C',damaged=True).status(),'RETIRE')
        self.assertEqual(Face('Lead','lead').status(),'LIMIT MISSING')
        self.assertEqual(Face('Lead','lead',count=2,lead_limit=2).status(),'RETIRE')
        with self.assertRaises(ValueError):record(Face('A'),Face('A'),'repair')

if __name__=='__main__':unittest.main()
