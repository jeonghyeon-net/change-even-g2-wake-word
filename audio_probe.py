"""Offline eSpeak -> approximate fbank -> Grus C-model -> target decoder.
Requires numpy, espeakng-loader and NationalChip/gxDNN at /tmp/g2gxhost.
Not a reproduction of the stock microphone DSP.
"""
import ctypes as c, tempfile, subprocess as sp
from pathlib import Path
import numpy as np, espeakng_loader as e
import target_probe as tp

lib=c.CDLL(str(e.get_library_path()))
hz=lib.espeak_Initialize(2,0,str(e.get_data_path()).encode(),0x8000)
assert hz>0
parts=[]
@c.CFUNCTYPE(c.c_int,c.c_void_p,c.c_int,c.c_void_p)
def capture(p,n,events):
    if p and n: parts.append(c.string_at(p,n*2))
    return 0
lib.espeak_SetSynthCallback(capture)

def say(lang,text,speed):
    parts.clear();assert lib.espeak_SetVoiceByName(lang.encode())==0
    assert lib.espeak_SetParameter(1,speed,0)==0
    s=text.encode();assert lib.espeak_Synth(s,c.c_size_t(len(s)+1),0,1,0,1,None,None)==0
    samples=np.frombuffer(b''.join(parts),'<i2');assert len(samples)>2000 and np.ptp(samples.astype(float))>1000
    return np.pad(np.interp(np.arange(0,len(samples),hz/16000),np.arange(len(samples)),samples),(6400,6400))

def windows(x,width=11):
    frames=np.lib.stride_tricks.sliding_window_view(x,400)[::160]
    spec=abs(np.fft.rfft(frames*np.hamming(400),512))**2
    edges=700*np.expm1(np.linspace(np.log1p(20/700),np.log1p(8000/700),42))
    t=(np.linspace(0,8000,257)[:,None]-edges[:-1])/np.diff(edges)
    filt=np.maximum(0,np.minimum(t[:,:-1],1-t[:,1:]))
    logs=np.log(np.maximum(spec@filt,1))
    return np.stack([logs[j:j+width] for j in range(0,len(logs)-width+1,4)]).astype('<f2')

def build(d):
    grus=Path('/tmp/g2gxhost/grus');exe=d/'grus'
    sp.run(['gcc','-no-pie',tp.root/'grus_run.c','-I',grus/'include','-L',grus/'lib','-ldriver','-lcmodel','-lm','-lpthread','-lstdc++','-o',exe],check=True)
    return exe

def infer(exe,w):
    path=exe.parent/'data.f32'
    sp.run([exe,tp.image,path],input=w.tobytes(),check=True,timeout=30,cwd=exe.parent)
    y=np.fromfile(path,'<f4').reshape(-1,42);assert len(y)==len(w)
    return y

def main():
    code=dict(tp.decode(0x8710,0x8714));code.update(tp.decode(0x2e760,0x2e772));code.update(tp.decode(0x2e77c,0x2e85a))
    with tempfile.TemporaryDirectory() as d:
        exe=build(Path(d))
        for lang,text,speed in [('ko','고래야',s) for s in (120,155,190)]+[('ko','그래야',155),('en-us','Alexa',155),('en-us','Okay Google',155),('ko','무음',155)]:
            x=say(lang,text,speed) if text!='무음' else np.zeros(32000)
            w=windows(x);y=infer(exe,w)
            if speed==120: assert np.array_equal(y,infer(exe,w))
            mem=dict.fromkeys(range(tp.slot,tp.slot+20,4),0);hits=0
            for row in y: hits+=int(tp.step(code,mem,row.tolist(),set())[0])
            print(text,speed,len(y),'hits',hits,'top nonblank',[(int(v.argmax()),round(float(v.max()),2)) for v in y if v.argmax()!=41])
if __name__=='__main__':main()
