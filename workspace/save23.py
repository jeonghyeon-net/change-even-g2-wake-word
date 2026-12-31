from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from joint9 import *
import json,sys
rows=json.loads((D/'mix23.json').read_text())
for i in [142,222]:
 n,r=rows[i][:2];assert n==('con22_4' if i==142 else 'con22_8') and r==[.3,0,.18,.2]
 for suffix in sys.argv[1:]:
  assert suffix in ['full','fold0','fold1','fold2','fold3']
  a,b=[params((D/f'{name}_{suffix}.raw').read_bytes()) for name in (n,'calls15')]
  out=output(quant([u+(v-u)*s for u,v,s in zip(a,b,r)]));assert out!=output(a) and out!=output(b)
  with (D/f'mix23_{i}_{suffix}.raw').open('xb') as f:f.write(out)
  print('saved',i,suffix)
