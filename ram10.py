"""Exercise the candidate RAM layout on the Grus simulator, no flash changes."""
from direct9_check import src, root, np, sp, tempfile, Path, hashlib
from audio_probe import build,infer,say,windows,tp
from direct9 import scan

adapter=r'''
#include <string.h>
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
static struct {
    unsigned char work[9056], guard[160];
    Detector detector;
    unsigned char tail[436];
} arena __attribute__((aligned(64)));
_Static_assert(sizeof arena==13056 && offsetof(__typeof__(arena),detector)==9216,"RAM size");
#define scratch arena.work
static unsigned char snapshot[4000];
static void verify(void){
    if(memcmp(snapshot,(unsigned char*)&arena+9056,4000))exit(31);
}
static void score_frame(unsigned short *p){
    int sum=0,x[40]; signed char v[40];
    for(int k=0;k<40;k++){
        unsigned a=p[k],e=(a>>10)&31;
        if(e==31)exit(32);
        x[k]=e<5?0:((1024+(a&1023))<<(e-5));
        if(a&32768)x[k]=-x[k];
        sum+=x[k];
    }
    for(int k=0;k<40;k++){
        long long a=(40LL*x[k]-sum)*6;
        long long b=40LL*1048576;
        long long z=llabs(a)/b,r=llabs(a)%b;
        z+=(2*r>b || (2*r==b && (z&1)));
        if(z>127)z=127;
        v[k]=a<0?-z:z;
    }
    score=feed(&arena.detector,v);
}
'''

def make(d,q,t):
    s=(root/'grus_run.c').read_text();assert 'scratch[9056],' in s
    code=src.replace('WEIGHTS',','.join(map(str,q.tolist()))).replace('THRESHOLD',str(t))
    s=code+'\nstatic int score;\n'+adapter+s.replace('scratch[9056], ','')
    s=s.replace('while(fread','''int first=1;
    memset(arena.guard,0x5a,sizeof arena.guard);memset(arena.tail,0xa5,sizeof arena.tail);
    while(fread''').replace('done=0;', '''
    for(int i=first?0:7;i<11;i++)score_frame(in.feats+i*40);
    first=0;
    for(int i=0;i<160;i++)if(arena.guard[i]!=0x5a)return 33;
    for(int i=0;i<436;i++)if(arena.tail[i]!=0xa5)return 34;
    memcpy(snapshot,(unsigned char*)&arena+9056,4000);
    done=0;''').replace('memcpy(in.state','''if(getenv("INJECT_COLLISION"))arena.detector.n^=1;
    verify();fwrite(&score,sizeof score,1,dest);
    memcpy(in.state''')
    path=d/'shared.c';path.write_text(s);g=Path('/tmp/g2gxhost/grus');exe=d/'shared'
    sp.run(['gcc','-no-pie',path,'-I',g/'include','-L',g/'lib','-ldriver','-lcmodel','-lm','-lpthread','-lstdc++','-o',exe],check=True)
    return exe

def main():
    m=np.load(root/'direct9.npz');q=m['q'];t=int(m['t']);assert hashlib.sha256(q).hexdigest()=='8c0f6594d38e0af733b63c4d77f78a453e9e88a5a1cc708955900795799abfab'
    assert hashlib.sha256(tp.image.read_bytes()).hexdigest()=='74090425f09aa6b354dc34bd24352f519ff69960aa06a6c5e59b04a41f112356'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);ref=build(d);exe=make(d,q,t);dest=d/'out';args=[exe,tp.image,dest]
        x=np.concatenate([say(v,s,155) for v in ('ko','ko+m3','ko+f3') for s in ('고래야','그래야','오래야','고래야','헤이 이븐','고래가')]);w=windows(x)
        baseline=infer(ref,w);sp.run(args,input=w.tobytes(),cwd=d,timeout=60,check=True)
        res=np.fromfile(dest,dtype=[('score','<i4'),('probs','<f4',42)])
        np.testing.assert_array_equal(res['probs'].view('u4'),baseline.view('u4'))
        f=np.vstack((w[0],w[1:,-4:].reshape(-1,40))).astype(float)
        v=np.rint((f-f.mean(axis=1,keepdims=True))*6).clip(-127,127).astype('i1')
        scores=(scan(v)@q.astype('i4')).reshape(-1,16).max(axis=1)
        np.testing.assert_array_equal(res['score'],scores)
        print('PASS continuous windows',len(w),'unchanged NPU floats',baseline.size,'scores identical; guard bytes',596)
        import os
        result=sp.run(args,input=w[:1].tobytes(),cwd=d,env=dict(os.environ,INJECT_COLLISION='1'),timeout=10)
        assert result.returncode==31;print('PASS intentional one-bit state collision detected')
if __name__=='__main__':main()
