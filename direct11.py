"""Lab-only direct scorer: assumes IEEE half features, stable SRAM and stride 4."""
from direct9_check import src, root, np, sp, c, hashlib
from direct9 import scan
from audio_probe import say,windows
import link_probe as link

adapter=r'''
typedef struct { Detector d; unsigned magic,last; float score[2]; } State;
#ifdef HOST
static State state;
static unsigned counter;
void tick(unsigned n){counter=n;}
#define S (&state)
#else
#define S ((State*)0x20002400)
#define counter (*(volatile unsigned*)0x2002e748)
#endif
_Static_assert(sizeof(State)<=3840,"tail overflow");
__attribute__((section(".text.entry"))) float *entry(const unsigned short *buf){
    State *s=S; unsigned now=counter;
    if(s->magic==0x57484c45 && s->last==now)return s->score;
    int first=s->magic!=0x57484c45 || s->last+1!=now || s->d.n>85;
    if(first){for(unsigned i=0;i<sizeof(Detector);i++)((unsigned char*)&s->d)[i]=0;}
    s->last=now;s->magic=0x57484c45;s->score[0]=s->score[1]=0;
    int score=0;
    for(int i=first?0:7;i<11;i++){
        int sum=0,x[40]; signed char v[40];
        for(int k=0;k<40;k++){
            unsigned a=buf[i*40+k],e=(a>>10)&31;
            if(e>20){s->magic=0;return s->score;}
            x[k]=e<11?0:(int)((1024+(a&1023))<<(e-11));
            if(a&32768)x[k]=-x[k];
            sum+=x[k];
        }
        for(int k=0;k<40;k++){
            int a=(40*x[k]-sum)*6,b=40*16384,m=a<0?-a:a,z=m/b,r=m%b;
            z+=(2*r>b || (2*r==b && (z&1)));if(z>127)z=127;
            v[k]=a<0?-z:z;
        }
        score=feed(&s->d,v);
    }
    if(hit(score))s->score[0]=1;
    return s->score;
}
'''

def build(d,name='direct9.npz'):
    model=np.load(root/name);q=model['q'];t=int(model['t'])
    assert (hashlib.sha256(q).hexdigest(),t)=={
        'direct9.npz':('8c0f6594d38e0af733b63c4d77f78a453e9e88a5a1cc708955900795799abfab',26058),
        'candidate17.npz':('016d4af6d72ab19e71ca073bdb1966624fa6212f268f8775e62b9bf1c7a2c7f7',19378)}[name]
    path=d/'direct.c';path.write_text(src.replace('WEIGHTS',','.join(map(str,q.tolist()))).replace('THRESHOLD',str(t))+adapter)
    so=d/'test.so';sp.run(['cc','-DHOST','-shared','-fPIC','-Os',path,'-o',so],check=True)
    host=c.CDLL(str(so));host.entry.argtypes=[c.c_void_p];host.entry.restype=c.POINTER(c.c_float)
    from event12 import Probe,trial
    probe=Probe(trial);count=0;hits=[];calls=[]
    for j,text in enumerate(['고래야','그래야','헤이 이븐','고래','고래야']):
        w=windows(say('ko',text,155));f=np.vstack((w[0],w[1:,-4:].reshape(-1,40))).astype(float)
        v=np.rint((f-f.mean(axis=1,keepdims=True))*6).clip(-127,127).astype('i1');expected=(scan(v)@q.astype('i4')).reshape(-1,16).max(axis=1)>=t
        for n,row in enumerate(w):
            host.tick(j*1000+n)
            for repeat in range(2):assert host.entry(row.ctypes.data)[:2]==[float(expected[n]),0.0]
            for event in probe.step(host.entry(row.ctypes.data)[:2]):calls.append((j,event[1]))
            count+=1
        hits.append(bool(expected.any()))
    print('activation calls',calls);assert calls==[(0,100),(4,100)]
    print('PASS host entry vs reference',count,'windows including repeated calls',hits)
    tc=link.TC;elf=d/'test.elf';ld=d/'map.ld';blob=d/'blob'
    ld.write_text('SECTIONS { . = 0x1022e760; .text : { *(.text.entry) *(.text*) *(.rodata*) } }')
    sp.run([tc+'gcc','-std=c11','-Os','-ffreestanding','-mcpu=ck804ef','-mhard-float','-nostdlib','-T',ld,path,'-o',elf],check=True)
    assert not sp.check_output([tc+'nm','-u',elf]).strip()
    assert '1022e760 T entry' in sp.check_output([tc+'nm',elf],text=True)
    sp.run([tc+'objcopy','-O','binary','-j','.text',elf,blob],check=True)
    body=blob.read_bytes();assert body.count(q.tobytes())==1
    return body
if __name__=='__main__':link.main(build)
