from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from projection30 import unpack,pack,stock,W,np,Path
from early39 import unpack42,pack42
from train34 import filt,T,forward
from stream27 import mask
from check31 import apply
from concurrent.futures import ThreadPoolExecutor
from g2lab.hard_negatives import mine,checkpoint_key
D = WORK
with np.load(D/'data9.npz') as d:
 x=np.c_[d['x'].astype('f'),np.ones(len(d['x']),'f')];ng=d['idx'];bg=int(d['bg']);user=d['user'];sy=d['sy']
# The first ten zero history rows of each segment must have no bias either.
x[(x[:,:42]==0).all(1),42]=0
base=(D/'guard6_64.raw').read_bytes();mix=Path('patches/mix45.raw').read_bytes();raw=apply(stock.read_bytes(),base,True,True)
B=np.frombuffer(raw,'<f2',64,W+0x2bfc).astype('f');b=np.frombuffer(raw,'<f2',128,W+766).astype('f');scale=.0016279220581054688
bias=float(np.frombuffer(raw,'<f2',1,W)[0]);M,active=unpack(raw);E,enabled=unpack42(raw)
def params(h):
 a=apply(stock.read_bytes(),h,True,True);q=np.zeros((128,2),'f');q[mask]=np.frombuffer(a,'u1',250,W+516).astype('f')-127
 return [unpack(a)[0].astype('f'),q[:,0].copy(),np.frombuffer(a,'<f2',704,T).astype('f').reshape(11,64),unpack42(a)[0].astype('f')]
def quant(ps):return [a.astype('<f2').astype('f') if k==2 else np.rint(a) for k,a in enumerate(ps)]
def score(v,mm,qq,ff,ee):
 a=x[v[:,None]+np.arange(11)];h=(a.reshape(-1,43)@np.vstack([ee*scale,B])).reshape(-1,11,64);u=filt(h,ff);s,z=forward(u,mm,b,qq);return s+bias,a,h,u,z
def predict(v,p):
 return np.concatenate([score(m,*p)[0] for m in np.array_split(v,len(v)//4500+1)])
def output(p):
 mm,qq,ff,ee=p;out=bytearray(base);np.frombuffer(out,'u1',250,4)[np.nonzero(mask)[1]==0]=(qq[mask[:,0]]+127).astype('u1');out[254:8059]=pack(mm,active);out[8059:9467]=ff.astype('<f2').tobytes();out[9467:]=pack42(ee,enabled);assert len(out)==12080;apply(stock.read_bytes(),bytes(out),True,True);return out
init=params(base);assert output(init)==base
# Assign consistent real peaks on the current working model; prevent issue where max drifts earlier on partial syllables.
def bags(v,p):return predict(v.ravel(),p).reshape(v.shape)
keep=bags(user,init).argmax(1);pos=user[np.arange(len(user)),keep];p0=predict(pos,init);p1=bags(sy,init);syn=sy[np.arange(len(sy)),p1.argmax(1)];syn=syn[p1.max(1)>-.4];print('baseline',sum(p0>.273),len(pos),len(syn))
def train(job):
 name,lr,mg,weight,anchor,rate=job;r=np.random.default_rng(198);ps=[a.copy() for a in init];m=[0]*4;v=[0]*4;best=(np.inf,);hard=np.array([],int)
 for step in range(1,482):
  pp=quant(ps);mm,qq,ff,ee=pp
  if step%24==1:
   z0=predict(ng,pp);s0=z0[:bg];s1=z0[bg:];hard=mine(z0,[bg,len(ng)-bg],512)
   up=predict(pos,pp);sp=predict(syn,pp);cost=checkpoint_key(s0,s1,up,margin=mg,positive=1.2)+(int(sum(sp<.45)),)
   if cost<best:
    best=cost;save=pp;msg=(name,step,round(float(s0.max()),2),int(sum(s0>.273)),int(sum(s1>.273)),int(sum(up>.273)),int(sum(sp>.273)))
  rnd=r.choice(len(ng),384,replace=False);idx=np.r_[pos,syn,ng[hard],ng[rnd]]
  s,a,h,u,z=score(idx,*pp);i=len(pos);j=i+len(syn);t=j+512
  g=np.r_[weight*np.clip(np.maximum(2.3,p0*.8)-s[:i],0,3),np.clip(1.3-s[i:j],0,2),3*np.clip(-mg-s[j:t],-3,0),2*np.clip(-1.25-s[t:t+512],-3,0),np.clip(-2-s[t+512:],-3,0)].astype('f')
  dv=np.where(z>=0,1.0507,z+1.7581)*g[:,None]*qq*.00101684;dg=dv@mm.T;res=ff.copy();res[-1]+=1
  de=a.reshape(-1,43)[:,:42].T@(dg[:,None,:]*res).reshape(-1,64)*scale
  grads=(u.T@dv,z.T@g,np.einsum('nc,ntc->tc',dg,h),de)
  for k,(p,grad,allowed,alpha,limit) in enumerate(zip(ps,grads,(active,mask[:,0],1,enabled),lr,(127,127,2,127))):
   if not alpha:continue
   m[k]=.9*m[k]+.1*grad;v[k]=.99*v[k]+.01*grad**2
   p+=alpha*(1-.92*step/481)*(m[k]/(np.sqrt(v[k])+1e-7)-anchor*(p-init[k])/alpha)*allowed;np.clip(p,-limit,limit,out=p)
 with (D/f'joint9_{name}.raw').open('xb') as f:f.write(output(save))
 print(*msg,flush=True)
if __name__=='__main__':
 jobs=[('hold',(.145,.14,0,0),2.,4,.002,0),('time',(.11,.12,.002,0),2.2,5,.003,0),('all',(.105,.12,.0019,.055),2.4,4,.003,0),('deep',(.145,.19,.003,.1),3.4,4,.001,0)]
 with ThreadPoolExecutor(4) as pool:list(pool.map(train,jobs))
