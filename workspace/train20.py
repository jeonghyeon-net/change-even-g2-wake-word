from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
exec((D/'train19.py').read_text().split('\nconfigs=[')[0])
with np.load(D/'pair20.npz') as ds:
 newids=ds['ids'];both=np.vstack([ds['af'],ds['ac']]).astype('f');frac=ds['frac']
assert np.array_equal(np.bincount(newids),np.full(11,32)) and both.shape==(704,67,42)
start20=len(x);of=start20+np.arange(len(both))*77;xf=np.pad(np.concatenate((both,np.ones((*both.shape[:2],1),'f')),2),((0,0),(10,0),(0,0))).reshape(-1,43);x=np.vstack([x,xf]);af=of[:352,None]+np.arange(48,57);ac=of[352:,None]+np.arange(39,62)
assert ng.max()+11<=start20 and ac.max()+11<=len(x) and not np.intersect1d(af,ac).size
# Parent, step rates, synthetic weight, speech margin, cut weight, fraction cap, real weight
configs=[('fit19_2',(.105,.16,.0018,.08),6.,5.,5.,.805,5),('fit19_2',(.11,.18,.002,.09),8.,5.5,7.,.76,5),('fit19_2',(.08,.145,.0014,.07),5.,5.6,5.,.78,6),('fit19_2',(.065,.15,.0014,.045),10.,5.6,8.,.805,6),('fit19_2',(.12,.16,.0021,.1),12.,5.2,5.,.79,5),('fit19_2',(.105,.18,.0019,.07),7.,6.,9.,.805,7),('fit19_4',(.095,.15,.0017,.06),7.,5.,6.,.805,5),('fit19_4',(.13,.21,.0024,.095),10.,5.7,8.,.78,6),('fit19_4',(.075,.15,.0016,.04),9.,5.5,5.,.805,5),('fit19_4',(.11,.19,.0019,.08),13.,6.,7.,.805,6)]
def train(spec):
 num,name,exc=spec;parent,lr,ws,margin,wc,cap,wr=configs[num];initial=params((D/f'{parent}_{name}.raw').read_bytes());sub=~np.isin(ids,exc);use=~np.isin(newids,exc);assert sum(use)==32*(11-len(exc)) and sum(sub)==112*(11-len(exc));assert not np.intersect1d(np.r_[ids[sub],newids[use]],exc).size
 posbags=bags2[sub];pairpos=af[use];paircut=ac[use];cutweight=wc*(frac[use]<=cap);assert len(pairpos)==len(paircut)==len(cutweight)
 r=np.random.default_rng(828320+num);ps=[a.copy() for a in initial];m=[0]*4;v=[0]*4;best=(np.inf,);size=320;steps=477;penalty=np.array([2.,1.,.6,.15,0,0,0,.16,.45]);ix=np.arange(len(posbags));ip=np.arange(len(pairpos));wneg=np.repeat([16,10,12,11,12,15],size);targets=np.repeat([7,3.3,4.,margin,4.,margin],size)
 for step in range(1,steps+1):
  pp=quant(ps);mm,qq,ff,ee=pp
  if step%34==1:
   pos=np.r_[basepos,posbags[ix,(bags(posbags,pp)-penalty).argmax(1)],pairpos[ip,(bags(pairpos,pp)-penalty).argmax(1)]]
   up=predict(pos,pp);sp=predict(syn,pp);z0=predict(ng,pp);s0=z0[:bg];s1=z0[bg:];hard=mine(z0,groups,size);assert len(hard)==size*6
   cp=bags(paircut,pp).max(1)[cutweight>0]
   cost=(int(sum(s0>=-.5)),int(sum(s1>=0)),int(sum(cp>=0)),int(sum(up<1.2))+.55*int(sum(sp<.7)),float(np.maximum(0,s0+5).sum()+np.maximum(0,s1+2).sum()))
   if cost<best:best=cost;save=pp;msg=(num,name,step,round(float(s0.max()),2),int(sum(s1>.273)),int(sum(cp>.273)),int(sum(up>.273)),int(sum(sp>.273)))
  if (step-1)%17==0:bad=paircut[ip,bags(paircut,pp).argmax(1)]
  rnd=r.choice(len(ng),320,replace=False);idx=np.r_[pos,syn,bad,ng[hard],ng[rnd]];s,a,h,u,z=score(idx,*pp);i=len(pos);j=i+len(syn);k=j+len(bad);t=k+len(hard)
  gp=wr*np.clip(3.6-s[:i],0,4);gc=cutweight*np.clip(-2.2-s[j:k],-4,0);contrast=.55*cutweight*np.clip(5.-s[i-len(bad):i]+s[j:k],0,4);gp[-len(bad):]+=contrast;gc-=contrast
  g=np.r_[gp,ws*np.clip(2.4-s[i:j],0,2.8),gc,wneg*np.clip(-targets-s[k:t],-4,0),np.clip(-2-s[t:],-3,0)].astype('f');assert len(g)==len(s)
  dv=np.where(z>=0,1.0507,z+1.7581)*g[:,None]*qq*.00101684;dg=dv@mm.T;res=ff.copy();res[-1]+=1
  de=a.reshape(-1,43)[:,:42].T@(dg[:,None,:]*res).reshape(-1,64)*scale
  grads=(u.T@dv,z.T@g,np.einsum('nc,ntc->tc',dg,h),de)
  for k,(p,grad,allowed,alpha,limit) in enumerate(zip(ps,grads,(active,mask[:,0],1,enabled),lr,(127,127,2,127))):
   m[k]=.9*m[k]+.1*grad;v[k]=.99*v[k]+.01*grad**2
   p+=alpha*(1-.92*step/steps)*(m[k]/(np.sqrt(v[k])+1e-7)-.00021*(p-initial[k])/alpha)*allowed;np.clip(p,-limit,limit,out=p)
 with (D/f'end20_{num}_{name}.raw').open('xb') as f:f.write(output(save))
 return msg
if __name__=='__main__':
 jobs=[(i,'full',[]) for i in range(len(configs))] if not args else [(int(i),f'fold{j}',exc) for i in args for j,exc in enumerate(splits)]
 with mp.get_context('fork').Pool(min(10,len(jobs))) as pool:
  for res in pool.imap_unordered(train,jobs):print('done',res,flush=True)
