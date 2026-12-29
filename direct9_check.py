from direct9 import *
import subprocess as sp, tempfile, ctypes as c
src='''
static const signed char q[640]={WEIGHTS};
typedef struct {signed char ring[85][40];unsigned n;} Detector;
unsigned storage(void){return sizeof(Detector);}
int feed(Detector *s,const signed char *frame){
    unsigned n=s->n; if(n>=85)n-=85;
    for(unsigned k=0;k<40;k++)s->ring[n][k]=frame[k];
    s->n=n+1;
    int best=-2147483647;
    for(unsigned len=24;len<=84;len+=4){
        int score=0;
        for(unsigned j=0;j<16;j++){
            unsigned row=n+85-((15-j)*len+7)/15;
            if(row>=85)row-=85;
            for(unsigned k=0;k<40;k++)score+=s->ring[row][k]*q[40*j+k];
        }
        if(score>best)best=score;
    }
    return best;
}
int hit(int score){return score>=THRESHOLD;}
'''
if __name__=='__main__':
    model=np.load(root/'direct9.npz');q,t=model['q'],int(model['t']);assert hashlib.sha256(q).hexdigest()=='8c0f6594d38e0af733b63c4d77f78a453e9e88a5a1cc708955900795799abfab'
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);file=d/'model.c';file.write_text(src.replace('WEIGHTS',','.join(map(str,q.tolist()))).replace('THRESHOLD',str(t)))
        tc='/tmp/csky-tc/bin/csky-abiv2-elf-'
        sp.run([tc+'gcc','-std=c99','-mcpu=ck804ef','-mhard-float','-ffreestanding','-Os','-c',file,'-o',d/'model.o'],check=True)
        sp.run([tc+'size',d/'model.o'],check=True);assert not sp.check_output([tc+'nm','-u',d/'model.o'])
        sp.run(['cc','-shared','-fPIC','-O2',file,'-o',d/'model.so'],check=True)
        lib=c.CDLL(str(d/'model.so'));lib.feed.argtypes=[c.c_void_p,c.c_void_p];print('state bytes',lib.storage());count=0
        cases=test(q,t,['ko'],[120,140,160,180,200])+test(q,t,['ko+m3','ko+f3'],[125,155,185])+test(q,t,['ko+m4','ko+f4'],[135,165,195],100)
        for f,s in cases:
            state=c.create_string_buffer(lib.storage());scores=[]
            for i,row in enumerate(f):
                score=lib.feed(state,row.ctypes.data)
                if i>=10 and (i-10)%4==0:scores.append(score)
            expected=s.reshape(-1,16).max(axis=1);np.testing.assert_array_equal(scores,expected);count+=len(scores)
            assert lib.hit(max(scores))==int(max(expected)>=t)
        print('PASS C vs python',len(cases),'clips',count,'windows')
