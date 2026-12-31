from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
import sys,multiprocessing as mp
args=sys.argv[1:];sys.argv=sys.argv[:1]
exec((D/'train17.py').read_text().split('\nexec(program)\n')[0])
with np.load(D/'data19.npz') as ds:
 plus=ds['positive'].astype('f');owner19=ds['owners'];n19=[ds[str(i)].astype('f') for i in range(27)]
off=len(x)+np.arange(len(plus))*77
x=np.vstack([x,np.pad(np.concatenate((plus,np.ones((*plus.shape[:2],1),'f')),2),((0,0),(10,0),(0,0))).reshape(-1,43)])
bags2=np.vstack([bags2,off[:,None]+np.arange(47,56)]);ids=np.r_[ids,owner19];assert np.array_equal(np.bincount(ids),np.full(11,112))
start=len(x);segments=[];indices=[]
for z in n19:
 segments.append(np.pad(np.c_[z,np.ones(len(z),'f')],((10,0),(0,0))));indices.append(start+np.arange(len(z)));start+=len(z)+10
x=np.vstack([x,*segments]);more=np.concatenate(indices);groups.append(len(more));ng=np.r_[ng,more];assert max(ng)+11<=len(x) and sum(groups)==len(ng) and bg==groups[0] and len(groups)==6 and not np.intersect1d(bags2,ng).size
print('groups',groups,'positives',len(ids))
configs=[
 ('ctx16',(.09,.135,.0016,.065),5,10,2,5.2,1),
 ('ctx16',(.07,.15,.0011,.045),6,12,2.5,5.8,1),
 ('ctx16',(.115,.18,.0024,.08),6,13,3,6.2,1),
 ('ctx16',(.13,.185,.0023,.12),6,9,1.8,4.5,1),
 ('ctx16',(.075,.16,.001,.025),4,13,2.2,5.2,1),
 ('ctx16',(.095,.17,.0018,.08),5,12,1.3,5.6,.65),
 ('calls15',(.175,.22,.003,.135),6,11,2,5.5,.8),
 ('calls15',(.16,.21,.003,.13),6,10,1.5,5.,.65),
 ('ctx16',(.095,.17,.0023,.09),5,10,1.6,5.,.6),
 ('ctx16',(.145,.19,.0029,.12),5,9,2.2,4.6,.5)]
def train(spec):
 num,name,excluded=spec;parent,lr,weight,rate,synthetic,margin,newweight=configs[num];initial=params((D/f'{parent}_{name}.raw').read_bytes());subset=~np.isin(ids,excluded);assert not np.intersect1d(ids[subset],excluded).size and sum(subset)==112*(11-len(excluded))
 windows=bags2[subset];part=np.arange(len(ids))[subset];r=np.random.default_rng(71191+num);ps=[a.copy() for a in initial];m=[0]*4;v=[0]*4;best=(np.inf,);size=320;steps=613
 # Centre assignments near utterance end, then retain near-ties until the previous window is no longer competitive.
 offsets=np.arange(9);penalty=.19*(np.maximum(0,3-offsets)**2+np.maximum(0,offsets-6)**2);keep=None;ix=np.arange(len(windows));weights=np.r_[np.ones(len(basepos)),np.where(part<704,1.,newweight)]*weight
 wneg=np.repeat([16,rate,rate,rate,rate,rate*1.45],size);targets=np.repeat([7,3.2,4.,margin,4.1,margin],size)
 for step in range(1,steps+1):
  pp=quant(ps);mm,qq,ff,ee=pp
  if step%34==1:
   vals=bags(windows,pp)-penalty
   if keep is not None:vals[ix,keep]+=.65
   keep=vals.argmax(1);pos=np.r_[basepos,windows[ix,keep]];up=predict(pos,pp);sp=predict(syn,pp)
   z0=predict(ng,pp);s0=z0[:bg];s1=z0[bg:];hard=mine(z0,groups,size);assert len(hard)==size*6
   cost=(int(sum(s0>=-.5)),int(sum(s1>=0)),int(sum(up<1.2)),int(sum(sp<.45)),float(np.maximum(0,s0+5).sum()+np.maximum(0,s1+2).sum()))
   if cost<best:best=cost;save=pp;msg=(num,name,step,round(float(s0.max()),2),int(sum(s1>.273)),int(sum(up>.273)),int(sum(sp>.273)))
  rnd=r.choice(len(ng),320,replace=False);idx=np.r_[pos,syn,ng[hard],ng[rnd]];s,a,h,u,z=score(idx,*pp);i=len(pos);j=i+len(syn);t=j+len(hard)
  g=np.r_[weights*np.clip(3.7-s[:i],0,4),synthetic*np.clip(1.85-s[i:j],0,2.8),wneg*np.clip(-targets-s[j:t],-4,0),np.clip(-2-s[t:],-3,0)].astype('f');assert len(g)==len(s)
  dv=np.where(z>=0,1.0507,z+1.7581)*g[:,None]*qq*.00101684;dg=dv@mm.T;res=ff.copy();res[-1]+=1
  de=a.reshape(-1,43)[:,:42].T@(dg[:,None,:]*res).reshape(-1,64)*scale
  grads=(u.T@dv,z.T@g,np.einsum('nc,ntc->tc',dg,h),de)
  for k,(p,grad,allowed,alpha,limit) in enumerate(zip(ps,grads,(active,mask[:,0],1,enabled),lr,(127,127,2,127))):
   m[k]=.9*m[k]+.1*grad;v[k]=.99*v[k]+.01*grad**2
   p+=alpha*(1-.92*step/steps)*(m[k]/(np.sqrt(v[k])+1e-7)-.00021*(p-initial[k])/alpha)*allowed;np.clip(p,-limit,limit,out=p)
 with (D/f'fit19_{num}_{name}.raw').open('xb') as f:f.write(output(save))
 return msg
if __name__=='__main__':
 jobs=[(i,'full',[]) for i in range(len(configs))] if not args else [(int(i),f'fold{j}',exc) for i in args for j,exc in enumerate(splits)]
 with mp.get_context('fork').Pool(min(10,len(jobs))) as pool:
  for res in pool.imap_unordered(train,jobs):print('done',res,flush=True)
