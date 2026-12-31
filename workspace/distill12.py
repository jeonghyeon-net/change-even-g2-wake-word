from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
s=(D/'joint11.py').read_text().split('# Include all positive')[0];exec(s)
# Preserve scores of original examples along the entire word (not only its maximum).
allpos=np.unique(user);ref=predict(allpos,init);pos=allpos[ref>-4];p0=predict(pos,init);syn=sy[np.arange(len(sy)),bags(sy,init).argmax(1)];syn=syn[predict(syn,init)>0];p1=predict(syn,init)
print('protected',len(pos),len(syn))
program=program.replace('joint10_','distill12_').replace('range(1,818)','range(1,546)').replace('step/817','step/545')
program=program.replace('weight*np.clip(np.maximum(3.5,p0*.9)-s[:i],0,3),np.clip(1.3-s[i:j],0,2)','weight*np.clip(p0-s[:i],-2,2),.75*np.clip(p1-s[i:j],-2,2)')
program=program.replace('8*np.clip(-mg','12*np.clip(-mg').replace('-3.-s[t:t+384]','-1.45-s[t:t+384]').replace('-3.8-s[t+384:t+768]','-1.6-s[t+384:t+768]').replace('-4.2-s[t+768:t+1152]','-1.9-s[t+768:t+1152]')
program=program.replace('int(sum(up<1.2)),float(np.maximum(0,s0+mg).sum()+np.maximum(0,s1+3).sum())','float(np.maximum(0,s0+mg).sum()+np.maximum(0,s1+1.5).sum()+np.abs(up-p0).sum()*.1)')
exec(program)
jobs=[('anchor',(.092,.13,.0014,.055),4.5,3,.001,5),('bg',(.16,.17,.0024,.085),6.,2,.0004,4),('talk',(.14,.16,.002,.095),5.,2,.00035,10),('min',(.125,.14,.0015,.07),5.5,1,.0005,2),('deep',(.20,.23,.0035,.14),6.,1,.0001,5)]
with ThreadPoolExecutor(5) as pool:list(pool.map(train,jobs))
