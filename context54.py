"""Matched counterfactuals for dialogue 53, keeping sample phase fixed."""
import json
from conversation53 import stock, build, scores, replay, np, Path, tempfile, ThreadPoolExecutor, hashlib


def main():
    with np.load('conversation53.npz') as d:
        x = d['pcm']
        labels = json.loads(str(d['labels']))
    assert hashlib.sha256(x.tobytes()).hexdigest() == '0e59a35bf497197836ba2cd0e394438f077fdde7e2f1cbac8452bbdeb12ae454'
    a,b,text = labels[162]
    assert (a,b,text)==(5107350,5130406,'요즘 어떻게 지내')
    start = (a//640-250)*640
    stop = b+2320
    noise = 100*np.random.default_rng(530).normal(size=stop)
    speech = x[start:stop].astype(float)
    isolated = speech.copy()
    isolated[:a-start] = 0
    removed = speech.copy()
    removed[a-start:b-start] = 0
    cases = {'matched':speech+noise[start:], 'clean':speech,
             'no_history':isolated+noise[start:], 'no_phrase':removed+noise[start:],
             'isolated_clean':isolated}
    left,right,_ = labels[161]
    prev = np.zeros_like(speech)
    prev[left-start:right-start] = speech[left-start:right-start]
    cases['only_previous_and_current'] = isolated+prev+noise[start:]
    cases['drop_previous_only'] = speech-prev+noise[start:]
    for seed in range(16):
        cases[str(seed)] = speech+100*np.random.default_rng(seed).normal(size=len(speech))
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(6) as pool:
        path = Path(tmp)/'trial'
        path.write_bytes(build(stock.read_bytes()))
        ref = scores((path,x[:stop]+noise))
        rows = list(pool.map(scores,[(path,y) for y in cases.values()]))
        # Compare the entire utterance and preceding debounce history.
        offset = a//640-15-start//640
        assert np.array_equal(ref[start//640+offset:],rows[0][offset:])
        for name,r in zip(cases,rows,strict=True):
            events = replay(path,r)
            assert events == replay(stock,r)
            hits = [start+640*t+400 for t,_,_ in events if a<=start+640*t+400<b]
            end = start+640*np.arange(len(r))+2320
            peak = r[(a<=end)&(end<b),0].max()
            print(name,float(peak),hits)
            if name=='matched':assert hits==[5115280]

if __name__=='__main__':main()
