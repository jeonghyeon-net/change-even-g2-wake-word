from target14 import *
from speech_fit import TEST
with tempfile.TemporaryDirectory() as t:
 fn=compile_target(Path(t));p=Probe(trial);code=get(trial);q=np.load(root/'direct9.npz')['q'];n=j=delta=flips=small=0
 for v,speeds in [('ko',[120,140,160,180,200]),('ko+m3',[125,155,185]),('ko+f3',[125,155,185])]:
  result=[[],[],[]]
  for speed in speeds:
   for text in TEST:
    j+=1;x=say(v,text,speed);w=windows(x);scores=(scan(feat(x))@q.astype('i4')).reshape(-1,16).max(axis=1);p.reset();calls=[]
    f=np.vstack((w[0],w[1:,-4:].reshape(-1,40))).astype(float)
    small+=np.count_nonzero((abs(f)<.0625)&(f!=0));f[abs(f)<.0625]=0
    fixed=(scan(np.rint((f-f.mean(axis=1,keepdims=True))*6).clip(-127,127).astype('i1'))@q.astype('i4')).reshape(-1,16).max(axis=1)
    for i,row in enumerate(w):
     s=c.c_int();hit=fn(j*1000+i,row.ctypes.data,c.byref(s));assert s.value==fixed[i] and hit==int(fixed[i]>=26058),(j,v,text,speed,i,s.value,scores[i],fixed[i]);n+=1
     delta+=int(s.value!=scores[i]);flips+=int(hit!=int(scores[i]>=26058))
     ev=p.step([hit,0]);val=execute(code,p.raw,ev[0] if ev else None)
     if val:calls.append(val)
    assert all(a==100 for a in calls);result[0 if text=='고래야' else 2 if text=='고래야말로' else 1].append(bool(calls))
  print(v,[(sum(a),len(a)) for a in result])
 print(j,n,small,delta,flips)
