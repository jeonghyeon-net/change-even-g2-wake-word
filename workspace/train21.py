from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
s=(D/'train20.py').read_text();assert s.count('end20_')==1
old='cost=(int(sum(s0>=-.5)),int(sum(s1>=0)),int(sum(cp>=0)),int(sum(up<1.2))+.55*int(sum(sp<.7)),float(np.maximum(0,s0+5).sum()+np.maximum(0,s1+2).sum()))'
new='''cost=(int(sum(s0>=-.5)),5*int(sum(s1>=0))+2*int(sum(cp>=0))+.8*int(sum(up<1.2))+.48*int(sum(sp<.7)),float(np.maximum(0,s0+5).sum()+np.maximum(0,s1+2).sum()))
   if step==1:continue_check=True
   if step==1:cost=(np.inf,np.inf,np.inf)'''.replace('   if step==1:continue_check=True\n','')
assert s.count(old)==1 and s.count('if cost<best:')==1
s=s.replace(old,new).replace('end20_','end21_').replace('if cost<best:','if step>1 and cost<best:').replace('with (D/f\'end21_',"assert output(save)!=output(initial) and msg[2]>1\n with (D/f'end21_")
assert 'assert output(save)' in s
exec(compile(s,'paired21','exec'))
