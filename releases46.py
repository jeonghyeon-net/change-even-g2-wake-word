"""Run each distinct codec's NPU bytes at the verified stock file offset."""
from stock23 import build,features,stock,np,Path,sp,tempfile,hashlib
from check31 import apply,locate,json,evenota,KEY
from g2lab.portable import CMD,TOTAL
from relay35 import replay,Counter,ThreadPoolExecutor


def run(task):
    offset,images,inputs=task
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);exe=build(d,model_offset=offset);p=d/'codec';out=d/'rows'
        results=[]
        for image in images:
            p.write_bytes(image)
            for w in inputs:
                sp.run([exe,p,out],cwd=d,input=w.tobytes(),check=True,timeout=180)
                rows=np.fromfile(out,'<f4').reshape(len(w),256)
                assert (rows[:,2:].view('<u4')==0xffffffff).all()
                assert np.isfinite(rows[:,:2]).all()
                results.append(rows[:,:2].copy())
        return results


def main(name='mix45'):
    digest={
        'mix45':'245834c8ab9768d44a1fcc73509756c10b72e3b6ac245b0001bbb6069031976f',
        'margin56':'397532106eac27ac86793eea4ec1fa4ecd7e3eb93401d459dea37dc3e18398f0',
    }[name]
    patch=Path('patches/'+name+'.raw').read_bytes();groups={}
    versions=json.loads(Path('firmware/index.json').read_text());assert len(versions)==22
    for row in versions:
        ota=Path('firmware/'+row['version']+'.bin').read_bytes()
        assert hashlib.sha256(ota).hexdigest()==row['sha256']
        raw=evenota.extract(ota,KEY);c,i=locate(raw);offset=c.by_type(2).offset+i-CMD
        trial=apply(raw,patch,True,True);out=evenota.replace_component(ota,KEY,trial)
        saved=evenota.extract(out,KEY);assert saved==trial and evenota.replace_component(out,KEY,raw)==ota
        assert saved[48:offset+CMD]==raw[48:offset+CMD] and saved[offset+TOTAL:]==raw[offset+TOTAL:]
        groups.setdefault((offset,raw,saved),[]).append(row['version'])
    assert len(groups)==7
    d=np.load('frozen20.npz');x=d['x'];labels=json.loads(str(d['labels']));rng=np.random.default_rng(19)
    assert hashlib.sha256(x.tobytes()).hexdigest()=='449d1e6f7f9608f07e531efc98eca22b231427642dd8aae4c2f6419a47c8d2b2'
    inputs=[features(x+n*rng.normal(size=len(x))) for n in (0,100)]
    tasks=[(off,(r,t),inputs) for off,r,t in groups]
    with ThreadPoolExecutor(7) as pool:results=list(pool.map(run,tasks))
    ref=next(j for j,(_,raw,t) in enumerate(groups) if raw==stock.read_bytes())
    for key,rows in zip(groups,results,strict=True):
        assert all(a.tobytes()==b.tobytes() for a,b in zip(rows,results[ref],strict=True))
        print(hex(key[0]),groups[key],sum(a.size for a in rows))
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'trial';p.write_bytes(tasks[ref][1][1])
        assert hashlib.sha256(p.read_bytes()).hexdigest()==digest
        for j,rows in enumerate(results[ref]):
            events=replay(stock,rows);assert events==replay(p,rows)
            counts=Counter((next(g for i,k,_,_,_,g in labels if i<=tick<k),payload[0]) for tick,_,payload in events)
            if j>=2:
                assert all(g!='even' and v==100 for g,v in counts)
                matched=[next(r for r in labels if r[0]<=tick<r[1]) for tick,_,_ in events]
                assert len({r[0] for r in matched})==len(events)
                print(Counter(r[4] for r in matched if r[-1]=='other'))
            print(j,hashlib.sha256(rows.tobytes()).hexdigest(),counts)

if __name__=='__main__':main()
