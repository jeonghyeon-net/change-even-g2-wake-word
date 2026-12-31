from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
models.pop('mix45');models.pop('guard6_64');assert list(models)==['calls15_full','end21_0_full','end21_6_full']
# Matched rerender and broader fixed set. No training on these streams.
s=(D/'blind10.py').read_text();s=s[s.index('sentences='):s.index("print('intervals'")].replace('str(g)))','str(g),str(txt)))');exec(s)
assert len(labels)==8 and sum(g=='near' for l in labels.values() for _,_,g,t in l)==128
phrases=[(g,t) for g,t in texts if g=='near']+ [('similar',t) for t in ['거래야','오래야','보래야','고려야','그래야','고래가','고래는','그래 나야','고래 보러 왔어','고래 소리','고래 한 마리','오늘 노래야','고래와 바다','그게 다야','모래야','고래를 봐']]+[('call','고래야')]*4
rng=np.random.default_rng(711225)
for vi,voice in enumerate(['ko+m4','ko+m5','ko+f3','ko+f5','ko+m2','ko+f1','ko+m7','ko+f4']):
 for s in range(3):
  parts=[];l=[];t=0
  for rate in [121,149,178,202,221]:
   for g,txt in rng.permutation(phrases):
    a=say(voice,str(txt),int(rate+rng.integers(-7,8)));lo,hi=np.flatnonzero(abs(a)>100)[[0,-1]];a=a[lo:hi+1]*rng.uniform(.35,1.23);gap=int(rng.integers(8000,16600));parts.extend([np.zeros(gap),a]);t+=gap;l.append((t/640,(t+len(a))/640+8,str(g),str(txt)));t+=len(a)
  pcm=np.concatenate(parts+[np.zeros(12800)]);k=f'large{vi}_{s}';labels[k]=l;data[k]=features((pcm+rng.normal(0,[0,23,98][s],len(pcm))).clip(-32767,32767))
for l in labels.values():assert all(a[1]<b[0] for a,b in zip(l,l[1:]))
path=D/'near22.npz'
with path.open('xb') as f:np.savez(f,labels=json.dumps(labels),**data)
print('frozen',Counter(g for k,l in labels.items() if k.startswith('large') for _,_,g,t in l))
def task(job):
 n,k=job;r=run((0x1964c,[models[n]],[data[k]]))[0];ev=events(r);assert ev==quick(r);ts=np.array(ev)+3.625;hits=[(g,t) for a,b,g,t in labels[k] if ((a<=ts)&(ts<b)).any()];return (n,k.startswith('large')),hits,len(ev)-len(hits)
cc=defaultdict(Counter);bad=defaultdict(Counter)
with ThreadPoolExecutor(12) as pool:
 for key,hits,extra in pool.map(task,[(n,k) for k in data for n in models]):
  cc[key].update(g for g,t in hits);cc[key]['extra']+=extra;bad[key].update(t for g,t in hits if g not in ('call','wake'))
for key in cc:print(key,dict(cc[key]),dict(bad[key]))
