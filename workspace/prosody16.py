from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
exec((D/'new5.py').read_text().split('for floor in')[0]);peaks=ranges(500);assert len(peaks)==11
from audio_probe import say
models.pop('mix45')
trial=(D/'calls15_full.bin').read_bytes();assert hashlib.sha256(trial).hexdigest()=='9e3cc1c7f8c855645eab5b0bebb68f214b9bac80d442528db1fa4ac6c22089fa'
model=evenota.extract(trial,KEY);assert model[0x1964c:0x1964c+129964]==models['calls15_full'][0x1964c:0x1964c+129964];models['calls15_full']=model

def trim(w,level=500):
 rms=np.sqrt(np.mean(w[:len(w)//160*160].reshape(-1,160)**2,axis=1));a,b=np.flatnonzero(rms>=level)[[0,-1]];return w[(a-2)*160:(b+3)*160].copy()

def rubber(y,pitch,tempo):
 a=np.pad(y,(3200,3200));out=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-f','s16le','-ar','16000','-ac','1','-i','-','-af',f'rubberband=tempo={tempo}:pitch={pitch}:formant=preserved','-f','s16le','-'],input=a.astype('<i2').tobytes()),'<i2').astype(float);return trim(out)

def fade(q):
 q=q.copy();q[:160]*=np.linspace(0,1,160);q[-160:]*=np.linspace(1,0,160);return q
calls=[fade(x[(a-2)*160:(b+2)*160]) for a,b in peaks]
hey=fade(trim(say('ko+m4','헤이 이븐',162)));talk=fade(trim(say('ko+f3','그러니까',182)))

def make():
 rows={}
 for i,y in enumerate(calls):
  items={'alone':(None,0,y)}
  for nm,u in [('repeat',y),('hey',hey),('talk',talk)]:
   for gap in [0,120,400,800]:items[nm+str(gap)]=(u,gap,y)
  for nm,p,t in [('r0',1,1),('low',.89,1),('high',1.12,1),('fast',1,1.18),('slow',1,.85)]:items[nm]=(None,0,fade(rubber(y,p,t)))
  for nm,(u,gap,v) in items.items():
   for delta in [0,160,320,480]:
    b=40000+delta;w=np.zeros(64000);w[b:b+len(v)]=v
    if u is not None:
     t=b-gap*16;assert t>len(u);w[t-len(u):t]=u
    if v is y:assert np.array_equal(w[b:b+len(y)],y)
    rows.setdefault(nm,[]).append((features(w),b,b+len(v)))
 return rows

def check(pair):
 n,k=pair;rows=poolin[k];out=run((0x1964c,[models[n]],[w for w,_,_ in rows]));c=Counter();p=[]
 for (_,a,b),r in zip(rows,out,strict=True):
  ends=np.arange(len(r))*640+2320;mask=(ends>=(a+b)//2)&(ends<b+5600);ev=events(r);hit=any(mask[i] for i in ev);raw=np.any((r[:,0]*1000).astype(int)[mask]>567);c['hit']+=int(hit);c['raw']+=int(raw);c['earlier']+=int(any(ends[i]<(a+b)//2 for i in ev));p.append(float(r[mask,0].max()))
  if ev and any(mask[i] for i in ev) and not raw:raise AssertionError
 return n,k,len(rows),c['hit'],c['raw'],c['earlier'],round(float(np.median(p)),3)
if __name__=='__main__':
 poolin=make();print('name condition N emitted threshold prior median',flush=True)
 with ThreadPoolExecutor(7) as pool:
  for row in pool.map(check,[(n,k) for n in models for k in poolin]):print(*row,flush=True)
