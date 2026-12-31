from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
base=(D/'pause.py').read_text()
exec(base[:base.index('aug=')])
aug=[]
for j in range(16):
 gain=[1.,.45,1.6,1.][j%4];delay=j*40
 a=np.pad(x*gain,(delay,6400))
 prior=rng.normal(0,95,len(a));prior[delay+8000:]=0
 aug.extend([a,a+prior,a+rng.normal(0,95,len(a))])
exec(base[base.index('from cal43 import say'):base.index('for i in range(16):')])
exec(base[base.index('with ThreadPoolExecutor(6)'):base.index('negative.extend([np.r_')])
negative.extend([np.r_[a[:22],a[36:]] for a in v]);neg=np.concatenate(negative);pos=np.stack(positive)
def predict(a,m,e,f,q):
 return np.concatenate([score(chunk,m,e,f,q)[0] for chunk in np.array_split(a,20)])
prior_neg=predict(neg,M.astype('f'),E.astype('f'),F,Q)
prior_pos=predict(pos,M.astype('f'),E.astype('f'),F,Q)
print('initial',len(neg),(prior_neg>.273).sum(),len(pos),flush=True)
def fit(args):
 center,lamb=args;r=np.random.default_rng(871)
 user=np.stack([a[center-3:center+4] for a in v]).reshape(-1,11,43)
 m=M.astype('f');e=E.astype('f');f=F.copy();q=Q.copy();mom=[0]*4;var=[0]*4;best=1e9
 for t in range(1,482):
  mm=np.rint(m);ee=np.rint(e);ff=f.astype('<f2').astype('f');qq=np.rint(q)
  if t%20==1:
   rank=predict(neg,mm,ee,ff,qq);hard=np.argpartition(rank,-384)[-384:]
   up=score(user,mm,ee,ff,qq)[0].reshape(-1,7).max(1);prev=score(pos,mm,ee,ff,qq)[0]
   cost=(rank>.273).sum()*2+(up<1).sum()*6+(prev<.4).sum()+max(0,rank.max()+.4)+max(0,1.5-up.min())+max(0,.8-prev.min())
   if cost<best:
    best=cost
    result=(center,lamb,t,'gain',round(float(up.min()),2),int((up>.273).sum()),'old',int((prev>.273).sum()),'false',int((rank>.273).sum()))
    h=bytearray(PATCH.read_bytes());out=head.copy();out[:,0]=qq
    h[4:254]=(out[mask]+127).astype('u1').tobytes();h[254:8059]=pack(mm,active);h[8059:9467]=ff.astype('<f2').tobytes();h[9467:]=pack42(ee,enabled)
    (D/f'pair{center}.raw').write_bytes(h)
  other=r.choice(len(neg),256,replace=False)
  inp=np.concatenate([user,pos,neg[hard],neg[other]])
  s,h,u,z=score(inp,mm,ee,ff,qq);peak=s[:len(user)].reshape(-1,7).argmax(1)+7*np.arange(len(v));idx=np.r_[peak,np.arange(len(user),len(s))]
  peaks=s[peak];paired=peaks.reshape(-1,3).mean(1).repeat(3)-peaks
  target=np.clip(2.-peaks,0,3)*2.5+np.clip(paired,-2,2)*.25
  old=s[len(user):-640];preserve=np.clip(1.2-old,0,2)+np.clip(prior_pos-old,-2,2)*lamb
  bad=np.clip(-.6-s[-640:-256],-3,0)*3
  anchor=np.clip(prior_neg[other]-s[-256:],-3,3)*lamb
  g=np.r_[target,preserve,bad,anchor]
  z=z[idx];dv=np.where(z>=0,1.0507,z+1.7581)*g[:,None]*qq*.00101684
  dg=dv@mm.T;res=ff.copy();res[-1]+=1
  de=inp[idx].reshape(-1,43)[:,:42].T@(dg[:,None,:]*res).reshape(-1,64)*scale
  grads=(u[idx].T@dv,z.T@g,np.einsum('nc,ntc->tc',dg,h[idx]),de)
  for k,(p,grad,allowed,lr,limit) in enumerate(zip((m,q,f,e),grads,(active,mask[:,0],1,enabled),(.20,.28,.005,.16),(127,127,2,127))):
   mom[k]=.9*mom[k]+.1*grad;var[k]=.99*var[k]+.01*grad**2
   p+=lr*(1-.87*t/481)*mom[k]/(np.sqrt(var[k])+1e-7)*allowed;np.clip(p,-limit,limit,out=p)
 print(*result,flush=True)
with ThreadPoolExecutor(3) as pool:list(pool.map(fit,[(27,.07),(29,.04),(31,.13)]))
