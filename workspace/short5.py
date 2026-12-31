from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
program=(D/'prefix_train.py').read_text();first=program[:program.index("exec(parent[parent.index")];exec(first)
rgen=np.random.default_rng(1785);aug=aug[:24];dur=[]
for j in range(64):
 speed=rgen.uniform(1.25,2.45);pitch=rgen.uniform(.88,1.16)
 a=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-f','s16le','-ar','16000','-ac','1','-i','-','-filter:a',f'atempo={speed**.5},atempo={speed**.5}','-f','s16le','-'],input=x.astype('<i2').tobytes()),'<i2').astype(float)
 u=np.interp(np.arange(0,len(a),pitch),np.arange(len(a)),a)
 env=np.sqrt((u[:len(u)//160*160].reshape(-1,160)**2).mean(1));lo,hi=np.flatnonzero(env>500)[[0,-1]];dur.append((hi-lo+1)/100)
 pre=20480-(hi+1)*160+int(rgen.integers(-640,640));assert pre>0
 g=rgen.uniform(.45,1.65);t=pre+lo*160-1440;z=np.pad(u,(pre,16000))[:32000]*g
 assert t>0;fade=np.linspace(0,1,480);z[:t]=0;z[t:t+480]*=fade
 freq=np.fft.rfftfreq(len(z),1/16000);curve=np.exp(np.interp(freq,[0,200,450,800,1200,1900,3000,5000,8000],rgen.normal(0,.26,9)))
 z=np.fft.irfft(np.fft.rfft(z)*curve,len(z));noisy=z+rgen.normal(0,rgen.uniform(28,132),len(z))
 prior=np.tile(x[:7200],4)[:t+480].copy();prior[-480:]*=1-fade
 back=z.copy();back[:t+480]+=prior*rgen.uniform(.35,1.45)
 aug.extend([z,noisy,back])
print('real train variants',len(aug),'approx durations',np.percentile(dur,[0,25,50,75,100]))
rest=program[program.index("exec(parent[parent.index"):].replace("'prefix{center}.raw'","'short{center}.raw'").replace('[(28,.1),(29,.03),(30,.15)]','[(26,.05),(28,.03),(30,.1)]').replace('0,3)*3.5','0,3)*1.85').replace('range(1,602)','range(1,802)').replace('.87*t/601','.87*t/801')
exec(rest)
