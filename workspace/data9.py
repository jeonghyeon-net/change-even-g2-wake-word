from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
s9=(D/'short5.py').read_text();exec(s9[:s9.index('rest=program')])
from noise8 import env,quiet
from projection30 import capture
from check31 import apply
from stream27 import mask
from releases46 import run
raw=apply(stock.read_bytes(),(D/'guard6_64.raw').read_bytes(),True,True)
from cal43 import say
from concurrent.futures import ThreadPoolExecutor
r9=np.random.default_rng(9191)
files=[]
for fold in [1,2]:
 for mode in ['orig','soft','mid']:
  pcm,_=env(fold,mode);files.extend(np.split(pcm,4))
for seed in [9185,6712]:files.extend(y for k,y in quiet(seed) if k!='silence')
files.append(np.zeros(48000));files.extend(noise);en=len(files)
files.extend([conv,conv+r9.normal(0,85,len(conv))])
for voice in ['ko','ko+m1','ko+f2','ko+f1','ko+m3','ko+f4']:
 pcs=[]
 for rate in [125,163,187,207]:
  for text in r9.permutation(['게','네','네네','그래','예','그게','이게','어','개','왜','맞네','그러게','어떻게','올게','같이 갈게요','제가 확인할게요','저기요','걸어서 갈래요','그래야','그래요','오늘 어디서 만나','네 알겠습니다','그게 아닌데요','이게 아닌가','헤이 이븐','하이 이븐','Hi Even','Hey Even','고래','고래 그림','고래가 보여','고래는','노래야','오래야','거래야']):
   a=say('en-us' if text.isascii() else voice,str(text),int(rate+r9.integers(-6,7)));lo,hi=np.flatnonzero(abs(a)>100)[[0,-1]];pcs.extend([np.zeros(int(r9.integers(1200,14000))),a[lo:hi+1]])
 a=np.concatenate(pcs+[np.zeros(6400)]);files.extend([a,a+r9.normal(0,84,len(a))])
nt=len(files);files.extend(a for a,l in extra);np0=len(files)
for i,a in enumerate(aug):
 files.append(a)
 if i%3==0:
  snd=files[int(r9.integers(0,24))];start=r9.integers(0,len(snd)-len(a));noise9=snd[start:start+len(a)];files.append(a+noise9*r9.uniform(25,270)/max(5,noise9.std()))
print('streams',en,nt,np0,len(files))
def one9(a):return capture(features(a),raw,early=True)[0].astype('<f2')
with ThreadPoolExecutor(10) as pool:cap=list(pool.map(one9,files))
parts=[];idx=[];sy=[];user=[];cuts=[];start=0
for i,z in enumerate(cap):
 parts.append(np.pad(z,((10,0),(0,0))));keep=np.ones(len(z),bool)
 if nt<=i<np0:
  for lo,hi,ispos in extra[i-nt][1]:
   if ispos:
    keep[lo:hi]=False;sy.append(start+np.minimum(np.arange(lo+5,lo+20),hi-1))
 elif i>=np0:
  keep[21:37]=False;user.append(start+np.arange(24,35))
 idx.extend(start+np.flatnonzero(keep));start+=10+len(z);cuts.append(len(idx))
print('sets',len(user),len(sy),len(idx),cuts[en-1]);assert np.intersect1d(idx,np.ravel(user)).size==0 and np.intersect1d(idx,np.ravel(sy)).size==0
with (D/'data9.npz').open('xb') as f:np.savez(f,x=np.concatenate(parts),user=user,sy=sy,idx=idx,bg=cuts[en-1])
