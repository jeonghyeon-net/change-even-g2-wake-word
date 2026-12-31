from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
program7=(D/'head6_train.py').read_text();exec(program7[:program7.index('keep=ns')].replace('short28.raw','guard6_64.raw').replace('9706','9770'))
streams=[]
for v in ['ko','ko+m1','ko+f1','ko+m2','ko+f2','ko+f4','ko+m3']:
 parts=[]
 for rate in (116,137,150,169,179,191,203):
  for text in rand.permutation(['Hey Even','헤이 이븐']*6+['Hi Even','하이 이븐']*2):
   y=say('en-us' if text.isascii() else v,str(text),int(rate+rand.integers(-5,6)));idx=np.flatnonzero(abs(y)>100);parts.extend([np.zeros(int(rand.integers(6400,18720))),y[idx[0]:idx[-1]+1]*rand.uniform(.65,1.35)])
 pcm=np.concatenate(parts+[np.zeros(8000)])
 for sd in [0,100]:streams.append(pcm+rand.normal(0,sd,len(pcm)))
with ThreadPoolExecutor(8) as pool:oldneg=np.vstack(list(pool.map(get,streams)))
os=oldneg@q+bias;print('old negative windows',len(os),'above',sum(os>.273))
# Keep difficult negatives and a margin above the high-correction decision point.
keep=ns>-7;ko=os>-7;kp=ps>.28;kv=vs>-.9
nk=neg[keep];ok=oldneg[ko];pk=pos[kp];vk=protect[kv]
A=np.vstack([-nk,-ok,pk,vk]);print('fit rows',len(A))
for label,cap,reg,pen,real_goal,real_w,neg_w in [('hold',22,.002,5.,1.4,2.,2.),('lift',42,.0007,7.,2.7,4.,2.),('strict',48,.00025,12.,2.,2.,5.),('boost',60,.00015,9.,3.2,8.,3.)]:
 bound=np.r_[ns[keep]+.17,os[ko]+.55,1.15-ps[kp],real_goal-vs[kv]]
 wt=np.repeat([neg_w,pen,1.,real_w],[len(nk),len(ok),len(pk),len(vk)])
 exec('if True:\n'+program7[program7.index(' l=np.maximum'):].replace("'head6_{cap}.raw'","'focus7_{label}.raw'"))
 print(label,'old false windows',int(sum(oldneg@(q+d)+bias>.273)))
