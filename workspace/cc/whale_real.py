from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import sys; sys.path.insert(0, str(CODE/'cc'))
from common import *
import glob, json
from fastdec import fast
files=sorted(glob.glob(str(CC/'real_ho'/'s*.npz')))
ws=[np.load(f)['w'] for f in files]; labs=[json.loads(str(np.load(f)['labels'])) for f in files]
for m in ('stock','v8','v9','F','H'):
    rows=scores(m, ws, workers=8)
    ev=[fast(np.asarray(r,'f')) for r in rows]
    n0=sum(sum(1 for _,s in e if s==0) for e in ev); n1=sum(sum(1 for _,s in e if s==1) for e in ev)
    print(m, 'real Korean 80 min: out0 events', n0, 'out1 events', n1, flush=True)
