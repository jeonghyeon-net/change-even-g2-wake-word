"""Two-stage lab build; verify host C on frozen continuous speech before saving."""
from direct11 import adapter,root,np,sp,c,hashlib,link,windows
from fit17 import features,scan
import json
source='''
static const signed char q[2][640]={{FIRST},{SECOND}};
typedef struct {signed char ring[85][40];unsigned n;} Detector;
static __attribute__((noinline)) int dot(Detector *s,unsigned n,unsigned len,const signed char *w){
    int score=0;
    for(unsigned j=0;j<16;j++){
        unsigned row=n+85-((15-j)*len+7)/15;
        if(row>=85)row-=85;
        for(unsigned k=0;k<40;k++)score+=s->ring[row][k]*w[40*j+k];
    }
    return score;
}
static __attribute__((noinline)) int feed(Detector *s,const signed char *frame,int evaluate){
    unsigned n=s->n;if(n>=85)n-=85;
    for(unsigned k=0;k<40;k++)s->ring[n][k]=frame[k];
    s->n=n+1;
    if(evaluate)for(unsigned len=24;len<=84;len+=4){
        if(dot(s,n,len,q[0])>=26000 && dot(s,n,len,q[1])>=33703)return 1;
    }
    return 0;
}
'''+adapter.replace('feed(&s->d,v)','feed(&s->d,v,i==10)').replace('if(hit(score))','if(score)')

def verify(host,q):
    host.entry.argtypes=[c.c_void_p];host.entry.restype=c.POINTER(c.c_float)
    data=np.load(root/'frozen20.npz');x=data['x'];labels=json.loads(str(data['labels']))
    assert hashlib.sha256(x.tobytes()).hexdigest()=='449d1e6f7f9608f07e531efc98eca22b231427642dd8aae4c2f6419a47c8d2b2'
    rng=np.random.default_rng(19)
    for noise in (0,100):
        audio=np.pad(x+noise*rng.normal(size=len(x)),6400);w=windows(audio)
        z=scan(features(audio)).astype('f4')@q.T.astype('f4');ref=((z[:,0]>=26000)&(z[:,1]>=33703)).reshape(-1,16).any(1)
        assert len(w)==len(ref)
        for i,row in enumerate(w):
            host.tick(noise*1000+i)
            for repeat in range(2):assert host.entry(row.ctypes.data)[:2]==[float(ref[i]),0.],(noise,i)
        events=ref.copy()
        for i in range(1,10):events[i:]&=~ref[:-i]
        counts=[sum(events[a+7:b+7].any() for a,b,v,s,text,k in labels if k==key) for key in ('target','even','other')]
        print('host C vs reference',noise,len(w),counts);assert counts==[44 if not noise else 33,0,1]

def build(d):
    q=np.stack([np.load(root/f'candidate{i}.npz')['q'] for i in (20,21)])
    assert [hashlib.sha256(row).hexdigest() for row in q]==['0fce4b1fe84e7aac57a191925fc4a4d57235621699a43192520011c00d099bc5','b4327de034dae1e52cba934154f4cab63554721daa6f637cae655c4065688bd7']
    path=d/'two.c';path.write_text(source.replace('FIRST',','.join(map(str,q[0]))).replace('SECOND',','.join(map(str,q[1]))))
    so=d/'two.so';sp.run(['cc','-DHOST','-shared','-fPIC','-Os',path,'-o',so],check=True);verify(c.CDLL(str(so)),q)
    tc=link.TC;elf=d/'two.elf';ld=d/'map.ld';blob=d/'blob'
    ld.write_text('SECTIONS { . = 0x1022e760; .text : { *(.text.entry) *(.text*) *(.rodata*) } }')
    sp.run([tc+'gcc','-std=c11','-Os','-ffreestanding','-mcpu=ck804ef','-mhard-float','-nostdlib','-T',ld,path,'-o',elf],check=True)
    assert not sp.check_output([tc+'nm','-u',elf]).strip()
    sym=sp.check_output([tc+'nm','-n',elf],text=True);print(sym);assert '1022e760 T entry' in sym
    sp.run([tc+'objcopy','-O','binary','-j','.text',elf,blob],check=True)
    body=blob.read_bytes();assert body.count(q.tobytes())==1 and len(body)<=3152
    return body
if __name__=='__main__':link.main(build)
