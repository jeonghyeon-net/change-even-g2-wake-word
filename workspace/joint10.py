from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
src=(D/'joint9.py').read_text();exec(src[:src.index('def train(job)')])
# Disjoint negative quotas: background, inherited speech, new short replies and new sentences.
parts=[x];idx=[list(ng[:bg]),list(ng[bg:]),[],[]];start=len(x)
with np.load(D/'extra10.npz') as ds:
 for i,group in enumerate(ds['groups']):
  feat=ds[str(i)].astype('f');assert feat.shape[1]==42 and np.isfinite(feat).all();parts.append(np.pad(np.c_[feat,np.ones(len(feat),'f')],((10,0),(0,0))))
  idx[[0,2,3][group]].extend(range(start,start+len(feat)));start+=len(feat)+10
x=np.vstack(parts);ng=np.concatenate(idx);groups=list(map(len,idx));bg=groups[0]
assert max(ng)+11<=len(x) and not np.intersect1d(user,ng).size and not np.intersect1d(sy,ng).size
print('negative partitions',groups,flush=True)
init=params((D/'joint9_noise.raw').read_bytes());p0=predict(pos,init)
# Keep real calls and previously found peaks. More margin on conversational negatives.
program=src[src.index('def train(job)'):src.index("if __name__=='__main__':")]
program=program.replace('range(1,482)','range(1,818)').replace('step/481','step/817').replace('step%24','step%34').replace('[bg,len(ng)-bg],512','groups,384').replace('t=j+512','t=j+384').replace('joint9_','joint10_')
program=program.replace('np.maximum(2.3,p0*.8)','np.maximum(3.5,p0*.9)').replace('3*np.clip(-mg-s[j:t],-3,0),2*np.clip(-1.25-s[t:t+512],-3,0),np.clip(-2-s[t+512:],-3,0)','8*np.clip(-mg-s[j:t],-4,0),rate*np.clip(-3.-s[t:t+384],-4,0),rate*np.clip(-3.8-s[t+384:t+768],-4,0),rate*np.clip(-4.2-s[t+768:t+1152],-4,0),np.clip(-2-s[t+1152:],-3,0)')
program=program.replace('cost=checkpoint_key(s0,s1,up,margin=mg,positive=1.2)+(int(sum(sp<.45)),)','cost=(int(sum(s0>=0)),int(sum(s1>=0)),int(sum(up<1.2)),float(np.maximum(0,s0+mg).sum()+np.maximum(0,s1+3).sum()),int(sum(sp<.45)))')
exec(program)
jobs=[('talk',(.13,.22,.0025,.10),5.,6,.0001,8),('hold',(.09,.12,.001,.04),4.,5,.00045,5),('gap',(.18,.23,.003,.135),6.,9,.0001,7),('speech',(.17,.25,.003,.125),5.,5,.0001,12)]
with ThreadPoolExecutor(4) as pool:list(pool.map(train,jobs))
