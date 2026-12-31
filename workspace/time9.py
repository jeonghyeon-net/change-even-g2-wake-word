from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
exec((D/'eval5.py').read_text().split('def check(')[0]);xx=x.copy()
def control(ix):
 cut=xx.copy()
 for lo,hi in peaks:
  n=int((lo+(hi-lo)*ix)*160);k=hi*160
  cut[n:k]*=np.minimum(1,np.maximum(0,1-np.arange(k-n)/240))
 return features(cut)
ctrl=[control(j) for j in [0,.33,.55,.7,.85]]
def examine(n):
 r,*rr=run((0x1964c,[models[n]],[inputs[1],*ctrl]));t=np.arange(len(r))*.04+.145;ii=[np.where((t>=a/100)&(t<b/100+.35))[0] for a,b in peaks];arg=[j[r[j,0].argmax()] for j in ii];before=[round((t[i]-b/100)*1000) for i,(a,b) in zip(arg,peaks)];print(n,'peaks',np.round(r[arg,0],2),'end ms',before,'cut', [len(events(v)) for v in rr])
with ThreadPoolExecutor(6) as p:list(p.map(examine,models))
