from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
src=(D/'eval5.py').read_text();exec(src[:src.index('with ThreadPoolExecutor(6)')]);import integrated63 as ref
with ThreadPoolExecutor(6) as pool:
 for a in pool.map(check,models):print(*a,flush=True)
actual={}
for name,image in models.items():
 row=run((0x1964c,[image],[inputs[1]]))[0];ev,_=ref.run(stock,row);ix=[j-3 for j,h,p in ev];assert ix==events(row) and all(p==b'd\0' for j,h,p in ev)
 times=np.array(ix)*.04+.145
 actual[name]={i for i,(a,b) in enumerate(peaks) if any((times>=a/100)&(times<b/100+.35))}
 assert len(actual[name])==len(times)
 print(name,'after midpoint',sum(1 for a,b in peaks if any((times>=(a+b)/200)&(times<b/100+.35))))
assert len(actual['short28'])==5
for n,a in actual.items():print(n,'retained',len(a&actual['short28']),'new',len(a-actual['short28']))
