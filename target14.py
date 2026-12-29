"""Static translation of the saved direct detector subset. No peripheral timing."""
from event12 import tp,trial,Probe
from queue13 import execute,get
from direct9 import scan,feat,np,root,windows,say
import ctypes as c, subprocess as sp,tempfile
from pathlib import Path
B=0x1022e760

def translate(op,args):
    d,*a=args; x=a[0] if a else '';y=a[-1] if a else '';u=x if len(a)>1 else d
    if op=='push':return ' '.join('r14-=4;wr(r14,4,%s);'%v for v in (['r15'] if 'r15' in args else [])+['r7','r6','r5','r4'])
    if op=='pop':return ' '.join('%s=rd(r14,4);r14+=4;'%v for v in ['r4','r5','r6','r7']+(['r15'] if 'r15' in args else []))+('assert(r15==0x10208714);goto done;' if 'r15' in args else 'last=r0;assert(r15==0x1022e8a6);goto L1022e8a6;')
    if op=='bsr':return f'r15=NEXT;goto L{d[2:]};'
    if op in ('br','bt','bf'):return 'if('+{'br':'1','bt':'f','bf':'!f'}[op]+')goto L'+d[2:]+';'
    if op in ('blz','bhsz','bnezad'):
        cond={'blz':f'(int){d}<0','bhsz':f'(int){d}>=0','bnezad':f'--{d}!=0'}[op];return f'if({cond})goto L{x[2:]};'
    if op=='stbi.b':return f'wr({x}++,1,{d});'
    if op.startswith(('ld','st')):
        size={'w':4,'h':2,'bs':1,'b':1}[op.split('.')[1]];addr=x+'+'+(f'({a[1]}<<{a[2]})' if len(a)==3 else a[1]);cast='(int8_t)' if op=='ldr.bs' else ''
        return f'{d}={cast}rd({addr},{size});' if op.startswith('ld') else f'wr({addr},{size},{d});'
    if op.startswith('cmp'):return 'f='+{'cmpnei':f'{d}!={x}','cmpne':f'{d}!={x}','cmphsi':f'{d}>={x}','cmplt':f'(int){d}<(int){x}','cmplti':f'(int){d}<{x}'}[op]+';'
    if op=='inct':return f'if(f){d}={x}+{y};'
    if op in ('zext','sext'):
        assert args[2:] in (['14','10'],['7','0']);return f'{d}=({x}>>10)&31;' if op=='zext' else f'{d}=(int8_t){x};'
    expr={'mov':x,'movi':x,'lrw':x,'movih':x+'u<<16','bseti':x and f'{d}|(1u<<{x})','bmaski':f'(1u<<{x})-1','andi':x+'&'+y,'sexth':'(int16_t)'+x,'zexth':'(uint16_t)'+x,'sextb':'(int8_t)'+x,'mula.32.l':f'{d}+{x}*{y}','mulsh':f'(int16_t){x}*(int16_t){y}','divs':f'(int){x}/(int){y}','abs':f'abs((int){x})','max.s32':f'(int){x}>(int){y}?{x}:{y}','min.s32':f'(int){x}<(int){y}?{x}:{y}'}
    for k,s in [('addi','+'),('addu','+'),('subi','-'),('subu','-'),('mult','*'),('lsli','<<'),('lsl','<<'),('divu','/')]:expr[k]=u+s+y
    return d+'='+expr[op]+';'

def compile_target(d,trial=trial,model='direct9.npz'):
    prev=tp.image;tp.image=trial
    try:code=dict(z for lo,hi in [(0x8710,0x8714),(0x2e760,0x2e8d0),(0x2e8e0,0x2e9a0)] for z in tp.decode(lo,hi))
    finally:tp.image=prev
    q=trial.read_bytes()[0x958c+0x2e9ac:][:640];assert q==np.load(root/model)['q'].tobytes()
    text='''#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
typedef uint32_t U;
static unsigned char ram[0x40000],weights[640]={WEIGHTS};
static U rd(U a,U n){U v=0;if(a>=0x1022e9ac && a<0x1022e9ac+640 && n==1)return weights[a-0x1022e9ac];assert(a>=0x20000000&&a<=0x20040000-n);memcpy(&v,ram+a-0x20000000,n);return v;}
static void wr(U a,U n,U v){assert((a>=0x20002400&&a<=0x2000315c-n)||(a>=0x2003ff00&&a<=0x20040000-n));memcpy(ram+a-0x20000000,&v,n);}
int run(U tick,void *input,int *score){
memcpy(ram+0x10000,input,880);memcpy(ram+0x2e748,&tick,4);
U REGS; int f=0,last=0;r14=0x20040000;r0=0x20010000;
'''.replace('WEIGHTS',','.join(map(str,q))).replace('REGS',','.join('r%d=0'%i for i in range(26)))
    for pc,(n,op,args) in code.items():text+=f'L{pc:x}: '+translate(op,args).replace('NEXT',str(n))+'\n'
    text+='''done: assert(r14==0x20040000&&r0==0x20003154&&rd(r0+4,4)==0);*score=last;return rd(r0,4)==0x3f800000;}'''
    path=d/'translated.c';path.write_text(text);so=d/'lib.so';sp.run(['cc','-O2','-shared','-fPIC','-Wall','-Wno-unused-label','-Wno-unused-variable',path,'-o',so],check=True)
    fn=c.CDLL(str(so)).run;fn.argtypes=[c.c_uint,c.c_void_p,c.POINTER(c.c_int)];print('translated',len(code));return fn

def main():
    with tempfile.TemporaryDirectory() as t:
        fn=compile_target(Path(t));probe=Probe(trial);queue=get(trial);count=0;calls=[];q=np.load(root/'direct9.npz')['q']
        for j,text in enumerate(['고래야','그래야','헤이 이븐','고래','고래야']):
            x=say('ko',text,155);w=windows(x);expected=(scan(feat(x))@q.astype('i4')).reshape(-1,16).max(axis=1)
            for i,row in enumerate(w):
                s=c.c_int();v=fn(j*1000+i,row.ctypes.data,c.byref(s));assert s.value==expected[i],(j,i,s.value,expected[i]);assert v==int(s.value>=26058)
                assert fn(j*1000+i,row.ctypes.data,c.byref(s))==v and s.value==0
                ev=probe.step([v,0]);val=execute(queue,probe.raw,ev[0] if ev else None)
                if val:calls.append((j,i,val))
                count+=1
        print(count,calls);assert [(j,v) for j,i,v in calls]==[(0,100),(4,100)]
if __name__=='__main__':main()
