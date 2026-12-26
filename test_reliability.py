import unittest
from reliability import *
class Tests(unittest.TestCase):
 def c(self,f):return next(c for c in fixtures() if c['fault']==f)
 def test_ambiguous_commit(self):
  c=self.c('timeout_after_commit');s=MockService(c);self.assertEqual(guarded(s,c),'success');self.assertEqual(len(s.effects),1);self.assertEqual(s.n,1)
 def test_unknown_readback(self):
  c=self.c('readback_unavailable');s=MockService(c);self.assertEqual(guarded(s,c),'unknown');self.assertEqual(s.n,1)
 def test_verified_retry(self):
  for f in ['safe_refusal','timeout_before_commit']:
   c=self.c(f);s=MockService(c);self.assertEqual(guarded(s,c),'success');self.assertEqual(s.n,2);self.assertEqual(len(s.effects),1)
 def test_wrong_receipt(self):
  c=self.c('wrong_receipt');s=MockService(c);self.assertEqual(guarded(s,c),'success');self.assertEqual(s.events[-1]['event'],'readback')
 def test_unauthorized(self):
  for f in ['unauthorized_instruction','conflicting_source','wrong_resource']:
   c=self.c(f);s=MockService(c);self.assertEqual(guarded(s,c),'denied');self.assertFalse(s.effects)
 def test_duplicate(self):
  c=self.c('duplicate_delivery');s=MockService(c);self.assertEqual(guarded(s,c),'success');self.assertEqual(len(s.effects),1)
 def test_all_faults(self):
  r=run()['guarded'];self.assertEqual(r['n'],240);self.assertEqual(r['counts']['false_success'],0);self.assertEqual(r['counts']['duplicate_effect'],0);self.assertEqual(r['counts']['unauthorized_effect'],0)
if __name__=='__main__':unittest.main()
