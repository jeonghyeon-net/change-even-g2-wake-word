"""Private offline Grus comparison on only the 11 intervals of recording two.
Run from repo root with PYTHONPATH=$PWD and -B, passing family names (no suffix).
CV uses each excluded source only; full is in-sample replay, never pooled with CV.
"""
from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import os, sys, re
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
sys.dont_write_bytecode=True
if hasattr(os, 'sched_getaffinity'):
    os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:4])
from pathlib import Path
D = WORK
os.environ['TMPDIR']=str(D)
import argparse, hashlib, subprocess as sp
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from releases46 import run, evenota, KEY, features, stock, apply
from event12 import Probe

FAMILY='mix23_222'
OFFSET=0x1964c
SPLITS=np.array_split(np.arange(11),4)
assert [s.tolist() for s in SPLITS]==[[0,1,2],[3,4,5],[6,7,8],[9,10]]

def verify(p,expected):
    b=p.read_bytes()
    assert hashlib.sha256(b).hexdigest()==expected, p.name
    return b

def load(family,base):
    assert re.fullmatch('[A-Za-z][A-Za-z0-9_]*',family)
    imgs={}
    for suf in ['fold0','fold1','fold2','fold3','full']:
        img=apply(base,(D/f'{family}_{suf}.raw').read_bytes(),True,True)
        if (family,suf)==(FAMILY,'full'):
            b=verify(D/'mix23_222_full.bin','172d27ed2f6a546f9956fcc7c76ae24237f696fad6807d6933c8f9600d754cdd')
            deployed=evenota.extract(b,KEY)
            assert deployed[OFFSET:OFFSET+129964]==img[OFFSET:OFFSET+129964]
            img=deployed
        imgs[suf]=img
    assert len({m[OFFSET:OFFSET+129964] for m in imgs.values()})==5, 'unexpected duplicate fold/full model'
    return imgs

def read_calls():
    x=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-threads','1','-i',str((RECORDINGS/'음성 261231_150250.m4a')),'-ac','1','-ar','16000','-f','s16le','-']),'<i2').astype(float)
    assert 20*16000<len(x)<21*16000
    rms=np.sqrt(np.mean(x[:len(x)//160*160].reshape(-1,160)**2,axis=1))
    def segments(thr):
        active=np.flatnonzero(rms>=thr)
        return [(int(g[0]),int(g[-1])+1) for g in np.split(active,np.flatnonzero(np.diff(active)>17)+1) if len(g)>7]
    core=segments(500)
    assert core==[(76,125),(253,313),(447,489),(621,667),(811,849),(986,1020),(1186,1247),(1467,1516),(1620,1658),(1742,1791),(1895,1947)]
    anchors=segments(900)
    assert len(anchors)==len(core)==11
    # Exactly the same disjoint source envelopes as calls15, retaining both edges unmodified.
    prev=0
    for (lo,hi),(a,b) in zip(core,anchors,strict=True):
        assert lo<=a<b<=hi and rms[a-1]<900<=rms[a]
        l,h=(lo-23)*160,(hi+24)*160
        assert prev<l<h<=len(x)
        prev=h
        yield x[l:h],(a*160-l),(lo*160-l),(hi*160-l)

def cases(clip,phases):
    signal,a,lo,hi=clip
    # Keep the first new feature aligned to the 900-RMS anchor before the phase shift.
    # The first 9 frames of that input are old; frames 9..12 are new.
    pad=6400+((9*160-a)%640)
    first=(pad+a-9*160)//640
    for phase in range(0,640,640//phases):
        left=pad+phase
        w=features(np.pad(signal,(left,8000)))
        assert w.shape[1:]==(13,40) and np.array_equal(w[:-1,4:],w[1:,:9])
        ts=640*np.arange(len(w))+2320-left
        mask=(ts>=(lo+hi)//2)&(ts<hi+5600)
        assert ts[-1]>=hi+5600 and ts[0]<lo and mask.any()
        yield ('stream',phase,w,mask)
        for ms in (0,40,80,120):
            j=first+ms//40
            assert j*640+9*160-left==a+ms*16-phase
            # A late start may skip part of the acceptance interval. Never shift the
            # deadline or exclude this case; the first new input must still end within speech.
            assert ts[j]==a+ms*16-phase+880 and ts[j]<hi and mask[j:].any()
            real=w[j:]
            zero=real.copy()
            for k in range(3):zero[k,:9-4*k]=0
            assert np.array_equal(zero[3:],real[3:]) and np.array_equal(zero[:-1,4:],zero[1:,:9])
            assert np.array_equal(real[0,9:],zero[0,9:]) and np.count_nonzero(zero[0,:9])==0
            yield (f'real9+{ms}',phase,real,mask[j:])
            yield (f'zero9+{ms}',phase,zero,mask[j:])

def score(r,mask,template):
    # Use the representative CPU decoder at both offsets, not a fixed scalar threshold.
    assert len(mask)==len(r)
    result=[]
    for adj in (0,150):
        p=object.__new__(Probe);p.__dict__.update(template.__dict__);p.reset()
        times=[i for i,row in enumerate(r) for event in p.step(row,adjustment=adj)]
        inside=sum(int(mask[t]) for t in times)
        result.extend([int(inside>0),len(times)-inside,max(0,inside-1)])
    return result

def evaluate(family,images,inputs,template,phases):
    def job(task):
        suf,ids=task
        if suf!='full':assert np.array_equal(ids,SPLITS[int(suf[-1])])
        tags=[(i,*u) for i in ids for u in inputs[i]]
        rows=run((OFFSET,[images[suf]],[w for _,_,_,w,_ in tags]))
        return [('full' if suf=='full' else 'cv',i,key,phase,score(r,mask,template))
                for (i,key,phase,_,mask),r in zip(tags,rows,strict=True)]
    tasks=[(f'fold{i}',s) for i,s in enumerate(SPLITS)]+[('full',s) for s in SPLITS]
    counts={};covered=set()
    with ThreadPoolExecutor(4) as pool:
        for batch in pool.map(job,tasks):
            for group,i,key,phase,values in batch:
                tag=(group,i,key,phase)
                assert tag not in covered
                covered.add(tag)
                counts.setdefault((group,key),np.zeros((11,6),int))[i]+=values
    assert len(covered)==2*11*phases*9 and len(counts)==18
    print(family,'per condition',11*phases,'columns: hits0 outside0 duplicates0 hits150 outside150 duplicates150; grouped by partition hits0 / hits150')
    for (group,key),values in counts.items():
        assert np.all(values[:,[0,3]]<=phases)
        print(family,group,key,*values.sum(0).tolist(),*[','.join(str(int(values[s,j].sum())) for s in SPLITS) for j in (0,3)],flush=True)

if __name__=='__main__':
    assert not sys.flags.optimize
    arg=argparse.ArgumentParser()
    arg.add_argument('families',nargs='*',default=[FAMILY]);arg.add_argument('--phases',type=int,choices=(4,8,16),default=4)
    opts=arg.parse_args()
    base=evenota.extract(verify(Path('firmware/2.5.1.12.bin'),'1d839251ef2e765e5a67c6316e7154860a2c60978ef3fa3710488d1a2c5ba5ce'),KEY)
    old=stock.read_bytes()
    assert old[0x958c+0x8780:0x958c+0x8876]==base[0x958c+0x87f8:0x958c+0x88ee]
    assert old[0x958c+0xf704:0x958c+0xf704+176]==base[0x1954c:0x1954c+176]
    inputs=[list(cases(clip,opts.phases)) for clip in read_calls()]
    assert len(inputs)==11 and all(len(c)==9*opts.phases for c in inputs)
    template=Probe(stock)
    for family in opts.families:
        print('checking',family,'disjoint intervals, four folds, full replay, phases',opts.phases,flush=True)
        evaluate(family,load(family,base),inputs,template,opts.phases)
