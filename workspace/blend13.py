from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from joint9 import *
a=params((D/'joint9_noise.raw').read_bytes());b=params((D/'joint10_gap.raw').read_bytes());c=params((D/'distill12_anchor.raw').read_bytes())
for tag,r,s in [('lo',.45,.31),('med',.55,.29),('hi',.67,.22),('plus',.73,.32),('edge',.34,.44),('dir',.62,.4)]:
 p=quant([x+(y-x)*r+(z-x)*s for x,y,z in zip(a,b,c)])
 for i in [0,1,3]:np.clip(p[i],-127,127,out=p[i])
 with (D/f'blend13_{tag}.raw').open('xb') as f:f.write(output(p))
