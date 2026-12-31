from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
import sys,re
from hashlib import sha256
import left_codec as lc
D = WORK
assert sys.flags.optimize==0 and len(sys.argv)==5 and sys.argv[1] in ('mix23_142_full','mix23_222_full')
name,trial,header,payload=sys.argv[1:]
for i in (trial,header,payload):assert re.fullmatch('[0-9a-f]{64}',i)
b=(D/(name+'.bin')).read_bytes();[seg]=[s for s in lc.evenota.validate(b) if s.name==lc.KEY];h=b[seg.offset:seg.payload_offset];p=seg.payload(b)
assert [sha256(i).hexdigest() for i in [b,h,p]]==[trial,header,payload]
for prefix in ['transition','restart','loop']:
 s=(CODE/f'{prefix}15.py').read_text()
 for k in ['transition','left','attempt','end','reset']:s=s.replace(k+'15',k+'23')
 if prefix=='transition':
  def literal(k):return re.search('^'+k+"='([0-9a-f]{64})'$",s,re.M)[1]
  prev=literal('TRIAL');oldpayload=literal('PAYLOAD')
  assert prev=='9e3cc1c7f8c855645eab5b0bebb68f214b9bac80d442528db1fa4ac6c22089fa'
  for field,val in [('TRIAL',trial),('HEADER',header),('PAYLOAD',payload)]:s=s.replace(literal(field),val)
  s=s.replace('calls15_full.bin',name+'.bin').replace('guard8.bin','calls15_full.bin').replace('9d9973a5516d2b56d6fda479dbe976037f952a91e43b27a2509070d08e934b39',prev).replace('63aa713ca82d90798a3a486b22bb3efc11c47ea3192f6dde8a064faf361941c2',oldpayload)
  s=s.replace('0.0.2.9','0.0.3.0').replace('0.0.2.8','0.0.2.9').replace("(D/'left8.pin').read_bytes()","(D/'left15.pin').read_bytes()==(D/'left8.pin').read_bytes()")
  s=s.replace("if action=='send':require(not (D/'attempt23').exists(),'already attempted')", "if action in ('before','send'):require(not any((D/k).exists() for k in ('attempt23','end23','reset23.once')),'already attempted')\n        if action=='after':require((D/'attempt23').read_bytes()==b'started' and (D/'end23').read_bytes()==b'END 8' and (D/'reset23.once').read_bytes()==b'consumed','missing activation history')")
 elif prefix=='loop':
  s=s.replace('guard8.bin','calls15_full.bin').replace("'0.0.2.99'","'0.0.2.99','0.0.2.10','0.0.3.0','0.0.3.1'").replace("'0.0.2.9' if after else '0.0.2.8'","'0.0.3.0' if after else '0.0.2.9'")
 compile(s,prefix,'exec')
 with (CODE/f'{prefix}23.py').open('x') as f:f.write(s)
print('generated only; no device connection')
