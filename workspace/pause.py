from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from margin56 import *
from projection30 import capture,pack,unpack,W
from early39 import pack42,unpack42
from train34 import forward,filt,T
import subprocess as sp
D = WORK
x=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',str((RECORDINGS/'고래야.m4a')),'-ac','1','-ar','16000','-f','s16le','-']),'<i2').astype(float)
raw=build(stock.read_bytes())
with np.load('conversation53.npz') as ds:conv=ds['pcm'][:int(ds['end'])].astype(float)
streams=[a for a,_ in fixed()]+[conv,conv+100*np.random.default_rng(530).normal(size=len(conv))]
def tr(pcm):
 v=capture(features(pcm),raw,early=True)[0].astype('f'); v=np.c_[v,np.ones(len(v),'f')]
 return np.lib.stride_tricks.sliding_window_view(np.pad(v,((10,0),(0,0))),11,axis=0).transpose(0,2,1).copy()
rng=np.random.default_rng(924)
aug=[np.pad(x*g,(j,6400)) for g in [.5,1,2] for j in [0,160,320,480]]
for i in range(20):
 scale=rng.uniform(.90,1.10); a=np.interp(np.arange(len(x))*scale,np.arange(len(x)),x,right=0)*rng.uniform(.45,1.5);aug.append(np.pad(a+rng.normal(0,130,len(a)),(int(rng.integers(640)),6400)))
from cal43 import say
extra=[]
for j,voice in enumerate(['ko+m1','ko+f2','ko+m2','ko+f4']):
 clips=[]; ranges=[]; t=0
 for rate in (121,159,189):
  for text in rng.permutation(['고래야']*5+['오래야','거래야','그래야','매일 보는 사이','별일 없어','내가 말했잖아','나중에 전화해','물 좀 줘','지금 몇 시야','알아서 해 줘','고래가 바다에 산다','고래','하이 이븐','Hey Even']):
   a=say('en-us' if text.isascii() else voice,str(text),rate);u=np.flatnonzero(abs(a)>100);a=a[u[0]:u[-1]+1];gap=int(rng.integers(4000,24500));clips.extend([np.zeros(gap),a]);t+=gap
   ranges.append((t//640-3,(t+len(a))//640+2,text=='고래야'));t+=len(a)
 pcm=np.concatenate(clips+[np.zeros(8000)])
 for noise in [0,100]:extra.append((pcm+rng.normal(0,noise,len(pcm)),ranges))
noise=[rng.normal(0,g,80000) for g in [25,100,200,500]]+[np.zeros(80000)]
for i in range(12):
 a=x[:int(rng.integers(13600,17920))].copy();a[-160:]*=np.linspace(1,0,160);noise.append(np.pad(a*rng.uniform(.25,1.8),(int(rng.integers(640)),6400)))
for i in range(16):
 a=np.pad(x*rng.uniform(.31,1.75),(int(rng.integers(640)),6400));aug.append(a+rng.normal(0,90,len(a)))
with ThreadPoolExecutor(6) as pool:
 ext=list(pool.map(tr,[a for a,l in extra]));ns=list(pool.map(tr,noise))
 bg=list(pool.map(tr,streams));v=list(pool.map(tr,aug))
M,active=unpack(raw);E,enabled=unpack42(raw)
B=np.frombuffer(raw,'<f2',64,W+0x2bfc).astype('f');scale=.0016279220581054688
b=np.frombuffer(raw,'<f2',128,W+766).astype('f');F=np.frombuffer(raw,'<f2',704,T).astype('f').reshape(11,64)
head=np.zeros((128,2),'f');head[mask]=np.frombuffer(raw,'u1',250,W+516).astype('f')-127
Q=head[:,0].copy();bias=float(np.frombuffer(raw,'<f2',1,W)[0]);print('bias',bias)
def score(a,m,e,f,q):
 h=(a.reshape(-1,43)@np.vstack([e*scale,B])).reshape(-1,11,64)
 u=filt(h,f);s,z=forward(u,m,b,q);return s+bias,h,u,z
orig=[score(a,M.astype('f'),E.astype('f'),F,Q)[0] for a in bg]
negative=bg[2:];positive=[]
for z,s,(_,l) in zip(bg,orig,fixed()):
 for a,bend,g in l:
  lo=max(0,a-3);hi=bend-3
  if g=='target':
   j=lo+s[lo:hi].argmax()
   if s[j]>.273:positive.append(z[j])
  else:negative.append(z[lo:hi])
for z,(_,labels) in zip(ext,extra):
 s=score(z,M.astype('f'),E.astype('f'),F,Q)[0];keep=np.ones(len(z),bool)
 for lo,hi,ispos in labels:
  if ispos:
   keep[lo:hi]=False;j=lo+s[lo:hi].argmax()
   if s[j]>.273:positive.append(z[j])
 negative.append(z[keep])
negative.extend(ns)
print('original positives',len(positive))
negative.extend([np.r_[a[:23],a[35:]] for a in v]);neg=np.concatenate(negative);pos=np.stack(positive);print('negative',len(neg))
def fit(center):
 user=np.stack([a[center-3:center+4] for a in v]).reshape(-1,11,43)
 m=M.astype('f');e=E.astype('f');f=F.copy();q=Q.copy();mom=[0]*4;var=[0]*4;best=1e9
 for t in range(1,301):
  mm=np.rint(m);ee=np.rint(e);ff=f.astype('<f2').astype('f');qq=np.rint(q)
  def infer(x):return score(x,mm,ee,ff,qq)[0]
  if t%12==1:
   rank=np.concatenate([infer(chunk) for chunk in np.array_split(neg,10)])
   hard=np.argpartition(rank,-384)[-384:]
   up=infer(user).reshape(-1,7).max(1);prev=infer(pos)
   cost=(rank>.273).sum()*2+(up<1).sum()*5+(prev<.4).sum()+max(0,rank.max()+.4)+max(0,1.5-up.min())+max(0,.8-prev.min())
   if cost<best:
    best=cost
    if t%60==1:print(center,t,'gain',round(float(up.min()),2),int((up>.273).sum()),'old',int((prev>.273).sum()),'false',int((rank>.273).sum()),'topneg',round(float(rank.max()),2))
    h=bytearray(PATCH.read_bytes());out=head.copy();out[:,0]=qq
    h[4:254]=(out[mask]+127).astype('u1').tobytes();h[254:8059]=pack(mm,active);h[8059:9467]=ff.astype('<f2').tobytes();h[9467:]=pack42(ee,enabled)
    (D/f'pause{center}.raw').write_bytes(h)
    if best==0:break
  inp=np.concatenate([user,pos,neg[hard],neg[rng.choice(len(neg),128,replace=False)]])
  s,h,u,z=score(inp,mm,ee,ff,qq);peak=s[:len(user)].reshape(-1,7).argmax(1)+7*np.arange(len(v));idx=np.r_[peak,np.arange(len(user),len(s))]
  g=np.r_[np.clip(1.8-s[peak],0,2)*2,np.clip(1.-s[len(user):-512],0,2),np.clip(-.7-s[-512:],-3,0)*3]
  z=z[idx];dv=np.where(z>=0,1.0507,z+1.7581)*g[:,None]*qq*.00101684
  dg=dv@mm.T;res=ff.copy();res[-1]+=1
  de=inp[idx].reshape(-1,43)[:,:42].T@(dg[:,None,:]*res).reshape(-1,64)*scale
  grads=(u[idx].T@dv,z.T@g,np.einsum('nc,ntc->tc',dg,h[idx]),de)
  for k,(p,grad,allowed,lr,limit) in enumerate(zip((m,q,f,e),grads,(active,mask[:,0],1,enabled),(.22,.25,.005,.12),(127,127,2,127))):
   mom[k]=.9*mom[k]+.1*grad;var[k]=.99*var[k]+.01*grad**2
   p+=lr*(1-.87*t/300)*mom[k]/(np.sqrt(var[k])+1e-7)*allowed;np.clip(p,-limit,limit,out=p)
for center in [29,31]:fit(center)
