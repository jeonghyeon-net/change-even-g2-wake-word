from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
s=(D/'train20.py').read_text();exec(s.split('# Parent, step rates')[0])
with np.load(D/'contrast22.npz') as ds:zs=[ds[k].astype('f') for k in ds.files]
start=len(x);inds=[];parts=[]
for a22 in zs:
 parts.append(np.pad(np.c_[a22,np.ones(len(a22),'f')],((10,0),(0,0))));inds.append(start+np.arange(len(a22)));start+=len(a22)+10
x=np.vstack([x,*parts]);ix22=np.concatenate(inds);assert min(ix22)>ac.max()+10 and max(ix22)+11<=len(x);ng=np.r_[ng,ix22];groups.append(len(ix22));assert sum(groups)==len(ng);print('groups',groups)
configs=[('end21_0',(.05,.08,.0008,.035),5.,4.5,5.,.805,6),('end21_0',(.085,.13,.0012,.06),6.,5.,5.,.805,6),('end21_0',(.095,.14,.0015,.07),7.,5.,6.,.805,6),('end21_0',(.12,.18,.002,.09),7.,5.,7.,.805,7),('end21_0',(.09,.15,.0015,.08),8.,4.8,6.,.805,6),('end21_0',(.07,.12,.001,.05),5.,4.6,5.,.805,7),('end21_6',(.09,.14,.0013,.055),7.,5.,6.,.805,7),('end21_6',(.115,.155,.0018,.08),7.,4.8,6.,.805,7),('end21_6',(.06,.11,.001,.05),6.,5.,5.,.805,6),('end21_0',(.08,.1,.001,.05),6.,4.8,5.,.805,6)]
s=(D/'train20.py').read_text();s=s[s.index('def train(spec):'):]
for a22,b22 in [('steps=477','steps=409'),('size=320','size=256'),('12,15],size','12,15,[4,7,10,14,6,14,10,14,6,9][num]],size'),('4.,margin],size','4.,margin,[1.5,2.,2.8,3.5,2.,3.,2.5,3.,2.,2.5][num]],size'),('len(hard)==size*6','len(hard)==size*7'),('if cost<best:', 'if step>1 and cost<best:'),('end20_', 'con22_'),('int(sum(s1>=0)),int(sum(cp>=0)),int(sum(up<1.2))+.55*int(sum(sp<.7))','int(sum(s1[:-len(ix22)]>=0))*8+int(sum(s1[-len(ix22):]>=0))*4+int(sum(cp>=0))+.75*int(sum(up<1.2))+.5*int(sum(sp<.7))')]:
 assert s.count(a22)==1,a22;s=s.replace(a22,b22)
exec(compile(s,'contrast22','exec'))
