from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
exec((D/'train17.py').read_text().split('\nexec(program)\n')[0])
import multiprocessing as mp
configs=[
 ((.12,.19,.0021,.105),6.2,6,.00015,10,2.8,'calls15'),
 ((.19,.22,.0033,.135),7.,5,.00019,12,3.8,'calls15'),
 ((.125,.18,.0024,.10),7.6,4,.00028,10,5.,'calls15'),
 ((.17,.22,.003,.13),6.5,6,.00012,12,4.7,'calls15'),
 ((.075,.13,.0016,.06),7.,4,.00032,11,3.1,'ctx16'),
 ((.115,.16,.0023,.085),7.2,5,.00018,11,5.2,'ctx16'),
 ((.085,.16,.001,.025),7.5,6,.00022,14,5.,'ctx16'),
 ((.12,.21,.0025,.09),6.5,5,.00014,12,7.,'ctx16')]
def work(spec):
 i,name,excluded=spec;lr,mg,weight,anchor,rate,synth,parent=configs[i]
 text=program.replace('ctx17_',f'grid18_{i}_').replace('"calls15_"',f'"{parent}_"').replace('2.2*np.clip(2.1',f'{synth}*np.clip(2.1').replace('default_rng(198)',f'default_rng({3791+i})')
 assert f'grid18_{i}_' in text and f'"{parent}_"' in text
 g=globals().copy();exec(text,g);g['train']((name,lr,mg,weight,anchor,rate,excluded));return i,name
if __name__=='__main__':
 import sys
 jobs=[(i,'full',[]) for i in range(len(configs))] if len(sys.argv)==1 else [(int(i),f'fold{j}',exc) for i in sys.argv[1:] for j,exc in enumerate(splits)]
 with mp.get_context('fork').Pool(min(10,len(jobs))) as pool:
  for res in pool.imap_unordered(work,jobs):print('done',res,flush=True)
