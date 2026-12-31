from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
parent=(D/'paired_train.py').read_text()
exec(parent[:parent.index("exec(base[base.index('with Thread")])
train_prefix=['고래','고래는 어디 살아','고래 소리 들려 줘','고래를 보러 가자','고래가 헤엄쳐','고래도 잠을 자','고래 사진 찾아 줘','고래 한 마리','고래에게','고래 잡지 마']
for j,voice in enumerate(['ko+m1','ko+f2','ko+m2','ko+f4','ko+m3','ko+f1']):
 clips=[];ranges=[];t=0
 for rate in (135,162,181):
  for text in rng.permutation(['고래야']*9+train_prefix+['오래야','그래야','거래야']):
   a=say(voice,str(text),rate);u=np.flatnonzero(abs(a)>100);a=a[u[0]:u[-1]+1];gap=int(rng.integers(5400,22600));clips.extend([np.zeros(gap),a]);t+=gap
   ranges.append((t//640-3,(t+len(a))//640+2,text=='고래야'));t+=len(a)
 pcm=np.concatenate(clips+[np.zeros(8000)])
 for sd in [0,100]:extra.append((pcm+rng.normal(0,sd,len(pcm)),ranges))
for j in range(16):
 a=x.copy();a[8000:]=0;noise.append(np.pad(a,(j*40,6400))+rng.normal(0,85,len(a)+j*40+6400))
exec(parent[parent.index("exec(base[base.index('with Thread"):parent.index('def fit')])
more=[]
for z,(_,labels) in zip(ext,extra):
 for lo,hi,ispos in labels:
  if ispos:
   start=lo+5;more.append(z[np.minimum(np.arange(start,start+15),hi-1)])
sy=np.stack(more);print('target bags',len(sy))
def fit(args):
 center,lamb=args;r=np.random.default_rng(332)
 user=np.stack([a[center-3:center+4] for a in v]).reshape(-1,11,43)
 m=M.astype('f');e=E.astype('f');f=F.copy();q=Q.copy();mom=[0]*4;var=[0]*4;best=1e9
 for t in range(1,602):
  mm=np.rint(m);ee=np.rint(e);ff=f.astype('<f2').astype('f');qq=np.rint(q)
  if t%20==1:
   rank=predict(neg,mm,ee,ff,qq);hard=np.argpartition(rank,-512)[-512:]
   up=score(user,mm,ee,ff,qq)[0].reshape(-1,7).max(1);prev=score(pos,mm,ee,ff,qq)[0]
   ys=score(sy.reshape(-1,11,43),mm,ee,ff,qq)[0].reshape(-1,15)
   latest=sy[np.arange(len(sy)),ys.argmax(1)]
   cost=(rank>.273).sum()*3+(up<1).sum()*8+(prev<.4).sum()+(ys.max(1)<.4).sum()*.5+max(0,rank.max()+.4)+max(0,1.5-up.min())
   if cost<best:
    best=cost
    result=(center,lamb,t,'real',int((up>.273).sum()),'old',int((prev>.273).sum()),'false',int((rank>.273).sum()),'extra',int((ys.max(1)>.273).sum()))
    h=bytearray(PATCH.read_bytes());out=head.copy();out[:,0]=qq
    h[4:254]=(out[mask]+127).astype('u1').tobytes();h[254:8059]=pack(mm,active);h[8059:9467]=ff.astype('<f2').tobytes();h[9467:]=pack42(ee,enabled)
    (D/f'prefix{center}.raw').write_bytes(h)
  other=r.choice(len(neg),256,replace=False)
  inp=np.concatenate([user,pos,latest,neg[hard],neg[other]])
  s,h,u,z=score(inp,mm,ee,ff,qq);peak=s[:len(user)].reshape(-1,7).argmax(1)+7*np.arange(len(v));idx=np.r_[peak,np.arange(len(user),len(s))]
  peaks=s[peak];paired=peaks.reshape(-1,3).mean(1).repeat(3)-peaks
  target=np.clip(2.-peaks,0,3)*3.5+np.clip(paired,-2,2)*.25
  old=s[len(user):len(user)+len(pos)];preserve=np.clip(1.2-old,0,2)+np.clip(prior_pos-old,-2,2)*lamb
  synth=np.clip(1.1-s[len(user)+len(pos):-768],0,2)*.9
  bad=np.clip(-.65-s[-768:-256],-3,0)*3
  anchor=np.clip(prior_neg[other]-s[-256:],-3,3)*lamb
  g=np.r_[target,preserve,synth,bad,anchor]
  z=z[idx];dv=np.where(z>=0,1.0507,z+1.7581)*g[:,None]*qq*.00101684
  dg=dv@mm.T;res=ff.copy();res[-1]+=1
  de=inp[idx].reshape(-1,43)[:,:42].T@(dg[:,None,:]*res).reshape(-1,64)*scale
  grads=(u[idx].T@dv,z.T@g,np.einsum('nc,ntc->tc',dg,h[idx]),de)
  for k,(p,grad,allowed,lr,limit) in enumerate(zip((m,q,f,e),grads,(active,mask[:,0],1,enabled),(.22,.28,.005,.17),(127,127,2,127))):
   mom[k]=.9*mom[k]+.1*grad;var[k]=.99*var[k]+.01*grad**2
   p+=lr*(1-.87*t/601)*mom[k]/(np.sqrt(var[k])+1e-7)*allowed;np.clip(p,-limit,limit,out=p)
 print(*result,flush=True)
with ThreadPoolExecutor(3) as pool:list(pool.map(fit,[(28,.1),(29,.03),(30,.15)]))
