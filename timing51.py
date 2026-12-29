"""Compare timing stores, not runtime clocks or the actual microphone DSP."""
from check31 import Path, evenota, KEY, locate, apply, json, hashlib
from stock23 import features, stock, np, tempfile
import target_probe as tp


def fields(data, start, tmp):
    prev=tp.image
    try:
        tp.image=Path(tmp)/'host'
        tp.image.write_bytes(bytes(0x958c)+data)
        result={}
        for _,(_,op,args) in tp.decode(start,start+18):
            if op=='movi' and args[0]=='r2':v=int(args[1])
            elif op=='lsli' and args[:2]==['r2','r2']:v<<=int(args[2])
            elif op=='st.w' and args[:2]==['r2','r4']:result[int(args[2],0)]=v
            else:raise ValueError((op,args))
        return result
    finally:tp.image=prev


def main():
    anchor=stock.read_bytes()[0x958c+0x6df8:0x958c+0x6e06]
    groups={};patch=Path('patches/mix45.raw').read_bytes()
    for row in json.loads(Path('firmware/index.json').read_text()):
        ota=Path('firmware/'+row['version']+'.bin').read_bytes()
        assert hashlib.sha256(ota).hexdigest()==row['sha256']
        groups.setdefault(evenota.extract(ota,KEY),[]).append(row['version'])
    assert len(groups)==7 and sum(map(len,groups.values()))==22
    with tempfile.TemporaryDirectory() as tmp:
        for raw,versions in groups.items():
            fw=locate(raw)[0].by_type(2);assert fw.data.count(anchor)==1
            start=fw.data.index(anchor);trial=apply(raw,patch,True,True)
            cfg=fields(fw.data,start,tmp)
            assert fields(trial[fw.offset:fw.offset+len(fw.data)],start,tmp)==cfg
            hop,rate,stride,extra=[cfg[k] for k in (28,32,36,40)]
            assert (hop,rate,stride)==(10,16000,4) and extra in (4,12)
            print(versions[0],len(versions),hex(start),cfg)
    step=hop*rate*stride//1000
    x=np.random.default_rng(51).normal(0,1000,rate)
    w=features(x)
    assert len(w)==1+(rate-2320)//step
    for j,row in enumerate(w):
        one=features(x[j*step:j*step+2320])
        assert len(one)==1 and np.array_equal(row,one[0])
    print('host input step',step,'samples, windows',len(w))

if __name__=='__main__':main()
