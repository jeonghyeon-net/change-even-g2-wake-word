from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
src=(D/'short5.py').read_text();exec(src[:src.index('rest=program')])
from stream27 import trace,mask
h=(D/'short28.raw').read_bytes();raw=apply(stock.read_bytes(),h,True,True)
first=np.nonzero(mask)[1]==0
q=np.frombuffer(h,'u1',250,4)[first].astype(float)-127
bias=float(np.frombuffer(h,'<f2',1)[0]); assert len(q)==mask[:,0].sum()
phrases=['고래','고래도 있어','고래 보고 싶다','고래를 타고','고래 소리가 난다','고래 꼬리','고래가 산다','고래한테','고래 사진 보여 줄래','고래 좀 봐','고래인지 물어봐','고래는 커','고래 노래','고래 떼를 봤어','고래 친구','고래야']
more=['오래야','거래야','그래야','노래야','Hey Even','Hi Even','헤이 이븐','하이 이븐','일찍 일어났어','간식 먹을까','이게 뭐야','전화를 받으세요','저기 좀 봐','어디 갈 거야','문을 닫아 줘','오늘도 출근해']
rand=np.random.default_rng(9706);seq=[]
for v in ['ko','ko+m1','ko+f1','ko+m3','ko+f2','ko+m2','ko+f4']:
 clips=[];labels=[];t=0
 for rate in (125,156,182,204):
  for text in rand.permutation(phrases+more+['고래야']*7):
   a=say('en-us' if text.isascii() else v,str(text),int(rate+rand.integers(-6,7)));idx=np.flatnonzero(abs(a)>100);a=a[idx[0]:idx[-1]+1];gap=int(rand.integers(6000,20000));clips.extend([np.zeros(gap),a]);t+=gap
   labels.append((t/640,(t+len(a))/640+5,text=='고래야'));t+=len(a)
 pcm=np.concatenate(clips+[np.zeros(9000)])
 for sd in [0,100]:seq.append((pcm+rand.normal(0,sd,len(pcm)),labels))
seq += [(a,[]) for a in [conv,conv+100*rand.normal(size=len(conv)),*noise]]
def get(a):return trace(features(a),image=raw)[:,mask[:,0]]
neg=[];pos=[];protect=[]
with ThreadPoolExecutor(8) as pool:
 for z,(_,labels) in zip(pool.map(get,[a for a,_ in seq]),seq,strict=True):
  used=np.zeros(len(z),bool);s=z@q+bias;idx=np.arange(len(z))+3.625
  for lo,hi,ispos in labels:
   if ispos:
    eligible=(idx>=lo)&(idx<hi);used|=eligible
    j=np.argmax(np.where(eligible,s,-np.inf));pos.append(z[j])
  neg.append(z[~used])
 for z in pool.map(get,aug):
  s=z@q+bias;j=24+np.argmax(s[24:35]);protect.append(z[j]);neg.append(np.r_[z[:21],z[37:]])
neg=np.concatenate(neg);pos=np.array(pos);protect=np.array(protect)
print('sizes',len(neg),len(pos),len(protect))
ns=neg@q+bias;ps=pos@q+bias;vs=protect@q+bias
print('baseline',int((ns>.273).sum()),int((ps>.273).sum()),int((vs>.273).sum()))
keep=ns>-10;nk=neg[keep];pk=pos[ps>-5];vk=protect[vs>-4]
A=np.vstack([-nk,pk,vk]);bound=np.r_[ns[keep]+.5,1.25-ps[ps>-5],2.-vs[vs>-4]]
wt=np.repeat([1.,.5,2.5],[len(nk),len(pk),len(vk)])
# Simultaneously penalize negative peaks and retain movement toward correct positives.
for cap,reg in [(12,.002),(32,.0004),(64,.00006)]:
 l=np.maximum(-cap,-127-q);u=np.minimum(cap,127-q);d=np.zeros_like(q);vel=d.copy();rate=1/(np.linalg.norm(A.T@(A*wt[:,None]),2)+reg)
 for i in range(1800):
  g=A.T@(wt*np.maximum(0,bound-A@vel))-reg*vel
  dd=np.clip(vel+g*rate,l,u);vel=dd+(dd-d)*i/(i+3);d=dd
 d=np.rint(d)
 for step in range(150):
  err=bound-A@d;cost=wt@np.maximum(0,err)**2+reg*(d@d)
  opts=[]
  for k in (-1,1):
   c=wt@(np.maximum(0,err[:,None]-k*A)**2)+reg*(d@d+2*k*d+1);c[(d+k<l)|(d+k>u)]=np.inf
   opts.append((c.min(),np.argmin(c),k))
  val,j,k=min(opts)
  if val>=cost-1e-8:break
  d[j]+=k
 out=bytearray(h);packed=np.frombuffer(out,'u1',250,4);packed[first]=(q+d+127).astype('u1');assert out[:4]==h[:4] and out[254:]==h[254:] and np.array_equal(packed[~first],np.frombuffer(h,'u1',250,4)[~first]);apply(stock.read_bytes(),bytes(out),True,True)
 with (D/f'head6_{cap}.raw').open('xb') as f:f.write(out)
 print('cap',cap,'changed',np.count_nonzero(d),'false windows',int(((neg@(q+d)+bias)>.273).sum()),'synthetic',int(((pos@(q+d)+bias)>.273).sum()),'real',int(((protect@(q+d)+bias)>.273).sum()))
