from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
models.pop('mix45');models.pop('guard6_64')
with np.load(D/'near22.npz') as ds:labels=json.loads(str(ds['labels']));data={k:ds[k] for k in labels}
assert len(labels)==32
print(Counter(g for l in labels.values() for _,_,g,_ in l))
exec((D/'near22.py').read_text().split('def task(job):')[0][:0]+'def task(job):'+(D/'near22.py').read_text().split('def task(job):')[1])
