"""Compare only exact decoder fragments; normalize PC for the host interpreter."""
from check31 import Path,evenota,KEY,apply,locate,hashlib,json
from event12 import Probe,stock,dp
from tempfile import TemporaryDirectory


def exercise(path):
    p=Probe(path);counts=[]
    for slot in range(2):
        hits=0
        for j in range(1001):
            p.reset();scores=[0.,0.];scores[slot]=j/1000
            ids=[e[1] for e in p.step(scores)]
            assert ids==([100+slot] if j>(567,460)[slot] else [])
            hits+=len(ids)
        counts.append(hits)
    p.reset();events=[]
    for i in range(32):
        events.extend((i,e[1]) for e in p.step([float(i in (0,3,14)),float(i in (1,5,18))]))
    assert events==[(0,100),(1,101),(14,100),(18,101)]
    return counts,events


def main():
    ref=stock.read_bytes();pc=dp.FW+0x8780;code=ref[pc:pc+246];table=ref[dp.TABLE:dp.TABLE+176]
    groups={};patch=Path('patches/mix45.raw').read_bytes()
    for row in json.loads(Path('firmware/index.json').read_text()):
        ota=Path('firmware/'+row['version']+'.bin').read_bytes()
        assert hashlib.sha256(ota).hexdigest()==row['sha256']
        groups.setdefault(evenota.extract(ota,KEY),[]).append(row['version'])
    assert len(groups)==7
    checked=skipped=0
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'host-only';expected=exercise(stock)
        for raw,versions in groups.items():
            fw=locate(raw)[0].by_type(2);trial=apply(raw,patch,True,True)
            assert fw.data.count(table)==1
            t=fw.offset+fw.data.index(table);assert trial[t:t+176]==table
            if not fw.data.count(code):
                print('table only',versions);skipped+=len(versions);continue
            assert fw.data.count(code)==1
            c=fw.offset+fw.data.index(code)
            for image in (raw,trial):
                # Not a firmware image. Only the two disassembly spans and records are mapped.
                buf=bytearray(dp.TABLE+176);buf[pc:pc+246]=image[c:c+246];buf[dp.TABLE:]=image[t:t+176]
                assert buf[pc:pc+246]==code and buf[dp.TABLE:]==table
                path.write_bytes(buf);assert exercise(path)==expected
            print(hex(c-fw.offset),hex(t-fw.offset),versions);checked+=len(versions)
    assert (checked,skipped)==(17,5)
    print(checked,skipped,expected)

if __name__=='__main__':main()
