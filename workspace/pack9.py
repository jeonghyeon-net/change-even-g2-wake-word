from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import left_codec as lc,check31,sys,struct,zlib
from pathlib import Path
from hashlib import sha256
from g2lab import fwpk,version
from g2lab.portable import locate,CMD,TOTAL
from prepare_ota import bump_package_version as bump
D = WORK
assert sys.flags.optimize==0 and len(sys.argv)==2 and sys.argv[1] in ('joint9_noise','joint9_max','joint9_clip')
s=Path('firmware/2.5.1.12.bin').read_bytes();old=(D/'guard8.bin').read_bytes()
assert sha256(s).hexdigest()==lc.STOCK and sha256(old).hexdigest()=='9d9973a5516d2b56d6fda479dbe976037f952a91e43b27a2509070d08e934b39'
g,_,_=lc.prepare(s,Path(str(LAB_IMAGE)).read_bytes(),Path(str(FLASHER)).read_bytes())
raw,prev=[lc.evenota.extract(a,lc.KEY) for a in [s,old]]
assert sha256(prev).hexdigest()=='63aa713ca82d90798a3a486b22bb3efc11c47ea3192f6dde8a064faf361941c2' and fwpk.Container.parse(prev).version==0x208
c,p=locate(raw);w=p+c.by_type(2).offset;assert w-CMD==0x1964c
patch=(D/(sys.argv[1]+'.raw')).read_bytes();assert len(patch)==12080
v=check31.apply(raw,patch,True,True);candidate=bump(bump(bump(v)))
trial=lc.evenota.replace_component(s,lc.KEY,candidate)
assert len(trial)==len(s)==len(old) and lc.evenota.replace_component(trial,lc.KEY,prev)==old and lc.evenota.replace_component(trial,lc.KEY,raw)==s
orig={a.name:a.payload(s) for a in lc.evenota.validate(s)};new={a.name:a.payload(trial) for a in lc.evenota.validate(trial)}
assert len(new)==6 and sorted(orig)==sorted(new) and [k for k in orig if orig[k]!=new[k]]==[lc.KEY]
[seg]=[a for a in lc.evenota.validate(trial) if a.name==lc.KEY];head=trial[seg.offset:seg.payload_offset];a=seg.payload(trial);assert a==candidate
assert len(head)==128 and len(a)==329884 and len(g.validate_firmware(trial))==6
assert a[w-CMD:w]==raw[w-CMD:w] and a[w:w+TOTAL-CMD]==v[w:w+TOTAL-CMD]
assert b''.join(a[w+j:w+j+n] for j,n in check31.FIELDS)==patch
k=fwpk.Container.parse(a);assert k.version==0x209 and k.by_type(1).data==c.by_type(1).data and k.build(check_limit=False)==a
assert version.check_consistency(k)['consistent'] and version.set_version(k,0x206).build(check_limit=False)==v
fw=fwpk.Container.parse(a).by_type(2).data;assert len(fw)==291600 and fw[:12]==b'BINH\xaaU\xaaU\x09\x02\0\0'
assert fw.count(b'0.0.2.9\0')==2 and all(fw[i:i+8]==b'0.0.2.9\0' for i in [39016,245892])
magic,fmt,i,n,h,j,m,y,z=struct.unpack('<4s8I',fw[-36:]);assert (magic,fmt,i,n,j,m)==(b'FINT',65536,0,len(fw)-36-0x17680,len(fw)-36-0x17680,0x17680)
assert [zlib.crc32(q) for q in [fw[:n],fw[j:-36],fw[-36:-4]]]==[h,y,z]
for obj in [trial,head,a]:print(len(obj),sha256(obj).hexdigest())
path=D/(sys.argv[1]+'.bin')
if not path.exists():
 with path.open('xb') as f:f.write(trial)
assert path.read_bytes()==trial
print('verified stock and previous roundtrips, new package, banners and FINT; offline only')
