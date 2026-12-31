from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
program=(D/'prefix_train.py').read_text()
first=program[:program.index("exec(parent[parent.index")]
exec(first)
rgen=np.random.default_rng(1690)
orig=aug.copy();aug=orig[:12]
for speed in [.82,.95,1.,1.12,1.22,1.31,1.45,1.58]:
 a=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-f','s16le','-ar','16000','-ac','1','-i','-','-filter:a',f'atempo={speed}','-f','s16le','-'],input=x.astype('<i2').tobytes()),'<i2').astype(float)
 for pitch in [.89,.97,1.05,1.13]:
  u=np.interp(np.arange(0,len(a),pitch),np.arange(len(a)),a)
  env=np.sqrt((u[:len(u)//160*160].reshape(-1,160)**2).mean(1));stop=(np.flatnonzero(env>900)[-1]+1)*160
  pre=20480-stop+int(rgen.integers(-300,300));assert pre>0 or len(u)+pre>21000
  z=np.pad(u[max(0,-pre):],(max(0,pre),16000))[:32000];z=z*rgen.uniform(.55,1.4)
  freq=np.fft.rfftfreq(len(z),1/16000);curve=np.exp(np.interp(freq,[0,200,450,800,1200,1900,3000,5000,8000],rgen.normal(0,.4,9)))
  z=np.fft.irfft(np.fft.rfft(z)*curve,len(z));t=int(np.flatnonzero(abs(z)>1700)[0]);p=max(t-1200,0)
  z2=z.copy();z2[:p]=rgen.normal(0,85,p)
  aug.extend([z,z2,z+rgen.normal(0,100,len(z))])
print('real train variants',len(aug))
rest=program[program.index("exec(parent[parent.index"):].replace("'prefix{center}.raw'","'speed{center}.raw'").replace('[(28,.1),(29,.03),(30,.15)]','[(27,.05),(29,.03),(31,.1)]').replace('0,3)*3.5','0,3)*2.1')
exec(rest)
