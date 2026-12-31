from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
import sys,re,struct,zlib
from hashlib import sha256
import left_codec as lc,check31
from g2lab import fwpk,version
from g2lab.portable import locate,CMD,TOTAL
D = WORK
assert sys.flags.optimize==0 and len(sys.argv)==3 and re.fullmatch('mix23_[0-9]+_full',sys.argv[1])
patch=(D/(sys.argv[1]+'.raw')).read_bytes();assert len(patch)==12080 and sha256(patch).hexdigest()==sys.argv[2]
s=Path('firmware/2.5.1.12.bin').read_bytes();old=(D/'calls15_full.bin').read_bytes()
assert sha256(s).hexdigest()==lc.STOCK and sha256(old).hexdigest()=='9e3cc1c7f8c855645eab5b0bebb68f214b9bac80d442528db1fa4ac6c22089fa'
g,_,_=lc.prepare(s,Path(str(LAB_IMAGE)).read_bytes(),Path(str(FLASHER)).read_bytes())
raw,prev=[lc.evenota.extract(a,lc.KEY) for a in [s,old]]
assert sha256(prev).hexdigest()=='49c5eb151075491e5370824dbf06ce7298ffbf665ca9977cb11619719be6f615' and fwpk.Container.parse(prev).version==0x209
c,p=locate(raw);w=p+c.by_type(2).offset;assert w-CMD==0x1964c
v=check31.apply(raw,patch,True,True);candidate=version.set_version(fwpk.Container.parse(v),0x300).build(check_limit=False)
trial=lc.evenota.replace_component(s,lc.KEY,candidate)
assert len(trial)==len(s)==len(old) and lc.evenota.replace_component(trial,lc.KEY,prev)==old and lc.evenota.replace_component(trial,lc.KEY,raw)==s
orig={a.name:a.payload(s) for a in lc.evenota.validate(s)};new={a.name:a.payload(trial) for a in lc.evenota.validate(trial)}
assert len(new)==6 and sorted(orig)==sorted(new) and [k for k in orig if orig[k]!=new[k]]==[lc.KEY]
[seg]=[a for a in lc.evenota.validate(trial) if a.name==lc.KEY];head=trial[seg.offset:seg.payload_offset];a=seg.payload(trial);assert a==candidate
assert len(head)==128 and len(a)==329884 and len(g.validate_firmware(trial))==6
assert a[w-CMD:w]==raw[w-CMD:w] and a[w:w+TOTAL-CMD]==v[w:w+TOTAL-CMD] and a[0x1954c:0x1954c+176]==raw[0x1954c:0x1954c+176]
assert b''.join(a[w+j:w+j+n] for j,n in check31.FIELDS)==patch
k=fwpk.Container.parse(a);assert k.version==0x300 and k.by_type(1).data==c.by_type(1).data and k.build(check_limit=False)==a
assert version.check_consistency(k)['consistent'] and version.set_version(k,0x206).build(check_limit=False)==v
fw=k.by_type(2).data;assert len(fw)==291600 and fw[:12]==b'BINH\xaaU\xaaU\x00\x03\0\0'
assert fw.count(b'0.0.3.0\0')==2 and all(fw[i:i+8]==b'0.0.3.0\0' for i in [39016,245892])
magic,fmt,i,n,h,j,m,y,z=struct.unpack('<4s8I',fw[-36:]);assert (magic,fmt,i,n,j,m)==(b'FINT',65536,0,len(fw)-36-0x17680,len(fw)-36-0x17680,0x17680)
assert [zlib.crc32(q) for q in [fw[:n],fw[j:-36],fw[-36:-4]]]==[h,y,z]
for obj in [trial,head,a]:print(len(obj),sha256(obj).hexdigest())
path=D/(sys.argv[1]+'.bin')
if not path.exists():
 with path.open('xb') as f:f.write(trial)
assert path.read_bytes()==trial
print('verified stock and previous roundtrips, new package, banners and FINT; offline only')
