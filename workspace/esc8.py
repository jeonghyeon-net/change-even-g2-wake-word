from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import csv,io,wave,re,subprocess as sp
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
D = WORK
base='https://raw.githubusercontent.com/karolpiczak/ESC-50/master/'
def fetch(ref):return sp.check_output(['curl','-fsS','--max-time','25','--retry','2',base+ref])
def build():
 rows=list(csv.DictReader(io.StringIO(fetch('meta/esc50.csv').decode())))
 cats=[23,24,25,30,31,32,33,35,36,38,16,17]
 def load(row):
  name=row['filename'];assert re.fullmatch(r'[1-5]-[0-9]+-[A-Z]-[0-9]+\.wav',name)
  b=fetch('audio/'+name)
  with wave.open(io.BytesIO(b)) as w:assert w.getframerate()==44100 and w.getnchannels()==1 and w.getnframes()==220500
  a=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-f','wav','-i','-','-ar','16000','-f','s16le','-'],input=b),'<i2');assert len(a)==80000
  return a
 for fold in [5,1,2,4]:
  out=D/f'esc8_{fold}.npz'
  if out.exists():continue
  sel=[r for r in rows if int(r['fold'])==fold and int(r['target']) in cats];assert len(sel)==len(cats)*8
  with ThreadPoolExecutor(6) as pool:pcm=np.stack(list(pool.map(load,sel)))
  with out.open('xb') as f:np.savez(f,a=pcm,cat=[r['category'] for r in sel],src=[r['src_file'] for r in sel])
  print(fold,pcm.shape,sorted(set(r['category'] for r in sel)),flush=True)
if __name__=='__main__':build()
