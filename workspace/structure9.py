from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
from check31 import FIELDS
from g2lab.portable import locate,CMD,TOTAL
from prepare_ota import bump_package_version as bump
from decision_probe import TABLE
from stream27 import mask
orig=Path('firmware/2.5.1.12.bin').read_bytes();assert hashlib.sha256(orig).hexdigest()==lc.STOCK
c,j=locate(base);w=c.by_type(2).offset+j;off=w-CMD;assert off==0x1964c
assert base[off:off+CMD]==im[off:off+CMD];table=stock.read_bytes()[TABLE:TABLE+176];assert im.count(table)==base.count(table)==1 and im.index(table)==base.index(table)
print('cmd',hex(off),CMD,'table',hex(im.index(table)),len(table))
def pack(img):return b''.join(img[w+p:w+p+l] for p,l in FIELDS)
patch=pack(im);assert patch==(D/'guard6_64.raw').read_bytes() and bump(bump(apply(base,patch,True,True)))==im
old=pack(models['mix45']);assert old==Path('patches/mix45.raw').read_bytes();short=(D/'short28.raw').read_bytes();assert short[:4]==patch[:4] and short[254:]==patch[254:]
for a,b in [(pack(base),old),(old,short),(short,patch),(pack(base),patch)]:
 r=np.frombuffer(a,'u1')!=np.frombuffer(b,'u1');print('diff bytes', [int(part.sum()) for part in np.split(r,[4,254,8059,9467])],'second head',int(r[4:254][np.nonzero(mask)[1]==1].sum()))
models['stock']=base;models['short']=apply(base,short,True,True)
for name,indices in [('head',[0,1]),('proj',[2]),('time',[3]),('early',[4]),('both',[3,4]),('allbuthead',[2,3,4])]:
 a=bytearray(old);lo=0
 for i,(p,l) in enumerate(FIELDS):
  if i in indices:a[lo:lo+l]=patch[lo:lo+l]
  lo+=l
 models[name]=apply(base,bytes(a),True,True)
with np.load(D/'quiet_eval8.npz') as cache:noise=[cache[k] for k in ['silence','wide','air','steps','click','rustle']]
from pathlib import Path
x=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',str((RECORDINGS/'음성 261231_150250.m4a')),'-ac','1','-ar','16000','-f','s16le','-']),'<i2').astype(float)
real=features(x);ambient=features(env(5,'orig')[0]);
with np.load(D/'testset7.npz') as ds:oldtest=ds['6'];marks=json.loads(str(ds['labels']))[6]
def task(name):
 rows=run((off,[models[name]],[ambient,real,*noise,oldtest]));out=[]
 for r in rows:
  idx=[]
  for ch,th in enumerate([567,460]):
   hit=np.nonzero(np.int32(r[:,ch]*np.float32(1000))>th)[0];idx.extend(hit[np.diff(hit,prepend=-10)>=10])
  out.append(sorted(idx))
 if name=='stock':
  for r,i in zip(rows,out):assert events(r)==i
 ts=np.array(out[-1])+3.625
 wake=Counter(t for a,b,g,t in marks if g=='old' and np.any((ts>=a)&(ts<b)))
 return (name,'ambient',len(out[0]),'real events',len(out[1]),'noise',sum(map(len,out[2:-1])),'peak',np.round(rows[0].max(0),4),'wake',dict(wake))
with ThreadPoolExecutor(10) as p:
 for res in p.map(task,models):print(*res,flush=True)
