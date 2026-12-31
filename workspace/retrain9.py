from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
script=(D/'joint9.py').read_text().split("if __name__=='__main__':")[0]
script=script.replace('range(1,482)','range(1,1202)').replace('481)','1201)').replace('ps=[a.copy() for a in init]',"ps=params((D/'joint9_deep.raw').read_bytes())").replace('3*np.clip(-mg-s[j:t],-3,0)','(5+rate)*np.clip(-mg-s[j:t],-4,0)').replace('np.maximum(2.3,p0*.8)','np.maximum(3.,p0*.92)').replace('int(sum(sp<.45)),','int(sum(sp<.45)),').replace('t=j+512','t=j+512').replace('2*np.clip(-1.25-s[t:t+512],-3,0)','3*np.clip(-1.6-s[t:t+512],-3,0)')
exec(script)
jobs=[('noise',(.19,.25,.004,.15),4.,3,.0001,0),('match',(.16,.2,.003,.12),3.,7,.0002,1),('clip',(.14,.16,.002,.10),3.5,5,.0001,5),('max',(.22,.26,.004,.16),5.,6,.0001,9)]
with ThreadPoolExecutor(4) as pool:list(pool.map(train,jobs))
