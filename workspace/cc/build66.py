from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import sys, time; sys.path.insert(0,str(REPO))
import corpus66 as c
A=str(WORK); C=A+'/cc'
t=time.time()
for out, part, seeds, kw in [(C+'/train66','train',range(1000,1160),.22),(C+'/held66','held',range(5000,5048),.22),(C+'/fa66','held',range(7000,7040),0.)]:
    failed=c.build(out, part, seeds, kw, A, workers=18); print(out.split('/')[-1], 'failed', failed, round(time.time()-t), flush=True)
