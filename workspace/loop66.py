from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
if not __debug__: raise RuntimeError('assertions required')
from transition66 import prepare,check,version,Stop,D,lc
from unittest.mock import patch
import unittest,os
import test_left_codec as tests
assert not any((D/f).exists() for f in ['left66.pin','attempt66','end66','reset66.once'])
g,h,p=prepare();check(h,p)
def rejects(fn,*args):
 try:fn(*args)
 except Stop:return
 raise AssertionError('accepted invalid input')
rejects(check,h[::-1],p);rejects(check,h,p[:-1]);rejects(check,h,lc.evenota.extract((D/'cold25_110_full.bin').read_bytes(),lc.KEY))
for after in [True,False]:
 for v in ['0.0.0.0','0.0.2.6','0.0.2.7','0.0.2.8','0.0.2.9','0.0.2.99','0.0.2.10','0.0.3.0','0.0.3.1','0.0.3.2','0.0.3.10']:
  info=f'Software version: [2.5.1.12]\nCodec version: [{v}]\n'.encode()
  if v==('0.0.3.2' if after else '0.0.3.1'):assert version(info,after)==v
  else:rejects(version,info,after)
  rejects(version,info+info,after);rejects(version,info.replace(b'2.5.1.12',b'2.5.1.13'),after)
# Only mock the source of test payload in the existing frame reconstruction test.
with patch.object(lc,'prepare',return_value=(g,h,p)) as mock:
 case=tests.Transfer('test_real_frames');result=unittest.TextTestRunner(verbosity=2).run(case)
 assert not result.skipped and result.wasSuccessful() and mock.call_count==1
assert len(p)==329884
print('PASS 81 blocks, versions, digests; no physical connection')
