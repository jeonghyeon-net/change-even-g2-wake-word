from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
s=(D/'joint10.py').read_text().split('exec(program)')[0]
s=s.replace('x=np.vstack(parts);ng=', '''for z in np.load(D/'edges11.npy'):
 parts.append(np.pad(np.c_[z.astype('f'),np.ones(len(z),'f')],((10,0),(0,0))));idx[0].extend(range(start,start+len(z)));start+=len(z)+10
x=np.vstack(parts);ng=''')
exec(s)
# Include all positive peaks from the noise-trained reference plus adjacent strong target windows.
peaks=bags(user,init);pos=np.unique(np.r_[pos,user[peaks>1.2]]);p0=predict(pos,init)
sp=bags(sy,init);syn=sy[np.arange(len(sy)),sp.argmax(1)];syn=syn[sp.max(1)>-.35];targ=np.clip(predict(syn,init)*.95,2.5,5.5)
print('protected peaks',len(pos),len(syn))
program=program.replace('joint10_','joint11_').replace('np.clip(1.3-s[i:j],0,2)','4*np.clip(targ-s[i:j],0,3)').replace('np.maximum(3.5,p0*.9)','np.maximum(4.,p0*.95)').replace('-3.-s[t:t+384]','-1.8-s[t:t+384]').replace('-3.8-s[t+384:t+768]','-2.2-s[t+384:t+768]').replace('-4.2-s[t+768:t+1152]','-2.8-s[t+768:t+1152]')
exec(program)
jobs=[('soft',(.14,.18,.002,.11),5.5,6,.0001,4),('edge',(.2,.25,.004,.17),7.,6,.0001,5),('firm',(.18,.22,.003,.15),6.,4,.0001,10),('keep',(.12,.22,.002,.09),6.,8,.0001,7)]
with ThreadPoolExecutor(4) as pool:list(pool.map(train,jobs))
