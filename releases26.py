from concurrent.futures import ThreadPoolExecutor
import subprocess as sp, re, hashlib, json
from pathlib import Path
from g2lab import evenota,fwpk,portable
versions='2.0.1.14 2.0.3.20 2.0.5.12 2.0.6.14 2.0.7.16 2.0.8.20 2.0.9.20 2.1.1.8 2.1.1.12 2.2.0.24 2.2.4.34 2.2.6.10 2.2.7.14 2.2.8.4 2.2.9.22 2.2.10.10 2.3.0.24 2.3.2.14 2.4.0.24 2.4.1.4 2.5.0.14 2.5.1.12'.split()
def get(url):return sp.check_output(['curl','--retry','1','-fsSL','--max-time','35',url])
def sha(x):return hashlib.sha256(x).hexdigest()
def run(v):
    r={'version':v}
    try:
        loc=f'kalanihelekunihi/evenRealities-openCFW/HEAD/g2/blobs/official/g2-{v}/metadata.json' if v<'2.4' else f'rayriffy/even-g2-thai/HEAD/docs/rebases/{v}.md'
        meta=get('https://raw.githubusercontent.com/'+loc).decode();ident=re.search(r'https://(?:cdn.evenreal.co|cdn-az.evenrealities.com)/firmware/([a-f0-9]{32}.bin)',meta)[1]
        path=Path('data')/(v+'.bin');url='https://cdn.evenreal.co/firmware/'+ident;r['url']=url
        raw=path.read_bytes() if path.exists() else get(url);r['sha256']=sha(raw);evenota.validate(raw);codec=evenota.extract(raw,portable.KEY);assert evenota.replace_component(raw,portable.KEY,codec)==raw
        if not path.exists():path.write_bytes(raw)
        r['codec']=sha(codec);c=fwpk.Container.parse(codec);assert c.build(check_limit=False)==codec;r['fwpk']=hex(c.version);data=c.by_type(2).data;r['anchor']=data.find(portable.PREFIX)
        head=portable.process(codec);assert portable.process(codec,head)==codec
        pos=r['anchor']+portable.CMD
        trial=portable.process(raw,head[:-1]+bytes([head[-1]^1]))
        assert len(trial)==len(raw)
        changed=evenota.extract(trial,portable.KEY);cc=fwpk.Container.parse(changed)
        assert cc.build(check_limit=False)==changed
        assert [i for i,(x,y) in enumerate(zip(data,cc.by_type(2).data)) if x!=y]==[pos+765]
        assert evenota.replace_component(trial,portable.KEY,codec)==raw
        r['known']=True
    except Exception as ex:r['error']=str(ex)
    print(v,r.get('fwpk'),r.get('codec','')[:10],r.get('known'),r.get('error',''),flush=True);return r
if __name__=='__main__':
    with ThreadPoolExecutor(5) as pool:entries=list(pool.map(run,versions))
    Path('data/results.json').write_text(json.dumps(entries,indent=2))
