from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
exec((D/'train22.py').read_text().split('\nconfigs=[')[0])
with np.load(D/'colddata25.npz') as ds:
 cids=ds['ids'];ends=ds['ends'];all25=np.vstack([ds['z'],ds['n']]).astype('f')
off25=len(x)+np.arange(len(all25))*32
x=np.vstack([x,np.pad(np.concatenate((all25,np.ones((*all25.shape[:2],1),'f')),2),((0,0),(10,0),(0,0))).reshape(-1,43)])
ix25=(off25[len(ends):,None]+np.arange(22)).ravel();groups.append(len(ix25));ng=np.r_[ng,ix25];assert sum(groups)==len(ng) and ng.max()+11<=len(x)
pos25=off25[:len(ends),None]+np.clip(ends[:,None]+np.arange(-2,6),0,21)
assert np.array_equal(np.bincount(cids),np.full(11,56)) and not np.intersect1d(pos25,ng).size
configs=[(.045,.0010,.032,2.1,3.,.002),(.07,.0013,.044,3.,4.,.002),(.08,.0015,.062,4.,4.,.0015),(.045,.0018,.035,4.,6.,.002),(.075,.0011,.06,5.,8.,.0015),(.092,.0017,.074,6.,8.,.001),(.057,.0013,.043,3.,7.,.002),(.066,.0016,.054,5.,5.,.002)]
def train(spec):
 num,name,exc=spec;rate,ratef,ratee,cw,nw,reg=configs[num];lr=(rate,rate*1.3,ratef,ratee)
 initial=params((D/f'mix23_222_{name}.raw').read_bytes());sel=~np.isin(cids,exc);sub=~np.isin(ids,exc);use=~np.isin(newids,exc)
 assert sum(sel)==56*(11-len(exc)) and sum(use)==32*(11-len(exc)) and sum(sub)==112*(11-len(exc)) and not np.intersect1d(np.r_[ids[sub],newids[use],cids[sel]],exc).size
 cold=pos25[sel];posbags=bags2[sub];pairpos=af[use];paircut=ac[use];cutweight=5.*(frac[use]<=.805)
 r=np.random.default_rng(328125+num);ps=[a.copy() for a in initial];m=[0]*4;v=[0]*4;best=(np.inf,);size=224;steps=241;penalty=np.array([2.,1.,.6,.15,0,0,0,.16,.45]);ix=np.arange(len(posbags));ip=np.arange(len(pairpos));wneg=np.repeat([19,10,12,11,12,15,nw,13],size);targets=np.repeat([7,3.3,4.,4.5,4.,4.5,2.5,4.],size)
 for step in range(1,steps+1):
  pp=quant(ps);mm,qq,ff,ee=pp
  if step%40==1:
   warm=np.r_[basepos,posbags[ix,(bags(posbags,pp)-penalty).argmax(1)],pairpos[ip,(bags(pairpos,pp)-penalty).argmax(1)]]
   pc=cold[np.arange(len(cold)),(bags(cold,pp)-np.array([1.3,.4,.1,0,0,.15,.5,1.])).argmax(1)]
   pos=np.r_[pc,warm];up=predict(warm,pp);sp=predict(syn,pp);cc=predict(pc,pp);z0=predict(ng,pp);s0=z0[:bg];s1=z0[bg:];hard=mine(z0,groups,size);assert len(hard)==size*8
   cp=bags(paircut,pp).max(1)[cutweight>0];violations=int(sum(s1>=0));cost=(int(sum(s0>=-.5)),violations*5+int(sum(cp>=0))+int(sum(up<1.2))+.55*int(sum(sp<.7))+1.4*int(sum(cc<1.2)),float(np.maximum(0,s0+5).sum()+np.maximum(0,s1+2).sum()))
   stat=(round(float(s0.max()),2),int(sum(s1>.273)),int(sum(cp>.273)),int(sum(up>.273)),int(sum(sp>.273)),int(sum(cc>.273)))
   if step==1:before=stat
   if step>1 and cost<best:best=cost;save=pp;msg=(num,name,step,before,stat)
  if (step-1)%20==0:bad=paircut[ip,bags(paircut,pp).argmax(1)]
  rnd=r.choice(len(ng),256,replace=False);idx=np.r_[pos,syn,bad,ng[hard],ng[rnd]];s,a,h,u,z=score(idx,*pp);i=len(pos);j=i+len(syn);k=j+len(bad);t=k+len(hard)
  gp=6*np.clip(3.6-s[:i],0,4);gp[:len(pc)]=cw*np.clip(2.6-s[:len(pc)],0,3);gc=cutweight*np.clip(-2.2-s[j:k],-4,0);contrast=.55*cutweight*np.clip(5.-s[i-len(bad):i]+s[j:k],0,4);gp[-len(bad):]+=contrast;gc-=contrast
  g=np.r_[gp,8*np.clip(2.4-s[i:j],0,2.8),gc,wneg*np.clip(-targets-s[k:t],-4,0),np.clip(-2-s[t:],-3,0)].astype('f');assert len(g)==len(s)
  dv=np.where(z>=0,1.0507,z+1.7581)*g[:,None]*qq*.00101684;dg=dv@mm.T;res=ff.copy();res[-1]+=1
  de=a.reshape(-1,43)[:,:42].T@(dg[:,None,:]*res).reshape(-1,64)*scale
  grads=(u.T@dv,z.T@g,np.einsum('nc,ntc->tc',dg,h),de)
  for k,(p,grad,allowed,alpha,limit) in enumerate(zip(ps,grads,(active,mask[:,0],1,enabled),lr,(127,127,2,127))):
   m[k]=.9*m[k]+.1*grad;v[k]=.99*v[k]+.01*grad**2
   p+=alpha*(1-.92*step/steps)*(m[k]/(np.sqrt(v[k])+1e-7)-reg*(p-initial[k])/alpha)*allowed;np.clip(p,-limit,limit,out=p)
 out=output(save);assert out!=output(initial)
 with (D/f'cold25_{num}_{name}.raw').open('xb') as f:f.write(out)
 return msg
if __name__=='__main__':
 jobs=[(i,'full',[]) for i in range(len(configs))] if not args else [(int(i),f'fold{j}',exc) for i in args for j,exc in enumerate(splits)]
 with mp.get_context('fork').Pool(min(8,len(jobs))) as pool:
  for res in pool.imap_unordered(train,jobs):print('done',res,flush=True)
