from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
from projection30 import capture
rng=np.random.default_rng(271277)
texts='고래 사진|고래 사냥|고래 소리가 들려|고래 색깔|고래 세 마리|고래 삼촌|고래상어가 헤엄친다|고래상어를 봤어|고래상을 받았다|고래 사이로|고래 잡이|고래 이야기|고래였어|고래야구단|모래야 이리 와|이건 모래야|보래야지|고려해야지|잘 고려해야 해|고려에|고려야말로|보래요|오래야지|이건 노래야|그게 거래야|모레야|가래야|골래요|모래야 됐어|고래는 커|돌고래야|돼지야|고구려야|그거 버려야|고래시장|저기 고래 세 마리|고래새끼|고래 모형|고래 옆에|고래에서|그래야 돼|모래언덕|뭐래요|사래야|올해야|모래야만 해|고래상|그래 그래|고래를 그렸어'.split('|');texts=[t for t in texts if '고래야' not in t];assert all('고래야' not in t for t in texts)
rows=[]
for v in ['ko','ko+m1','ko+m3','ko+m6','ko+f2','ko+f6']:
 for rate in [132,161,189,207]:
  parts=[]
  for txt in rng.permutation(texts):
   a=say(v,str(txt),int(rate+rng.integers(-12,12)));lo,hi=np.flatnonzero(abs(a)>100)[[0,-1]];a=a[lo:hi+1]*rng.uniform(.32,1.28);parts.extend([np.zeros(rng.integers(1200,17000)),a])
  y=np.concatenate(parts+[np.zeros(9600)]);rows.append(features((y+rng.normal(0,rng.choice([1,22,58,125]),len(y))).clip(-32767,32767)))
def one(q):return capture(q,stock.read_bytes(),early=True)[0].astype('<f2')
with ThreadPoolExecutor(9) as pool:z=list(pool.map(one,rows))
assert all(np.isfinite(q).all() and q.shape[1]==42 for q in z)
with (D/'contrast22.npz').open('xb') as f:np.savez(f,*z)
print('phrases, streams, windows',len(texts),len(z),sum(map(len,z)))
