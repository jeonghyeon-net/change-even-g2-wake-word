"""Cache independent eSpeak variants, without reusing evaluation voices for training."""
from speech_fit import *
from concurrent.futures import ThreadPoolExecutor
from shutil import copyfile
import os
CACHE=tp.root/'speech8'

def generate():
    CACHE.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        exe=build(Path(td))
        def job(item):
            dest,w=item
            with tempfile.TemporaryDirectory(dir=td) as sub:
                binary=Path(sub)/'grus';os.link(exe,binary)
                y=infer(binary,w)
                with dest.open('xb') as f: np.save(f,y)
        def items():
            for voice in ['m1','f1','m2','f2','m3','f3']:
                train=voice[-1]!='3'
                for text in TEST:
                    if train and text=='고래야말로':continue
                    for speed in ([115,145,175,205] if train else [125,155,185]):
                        path=CACHE/f'{voice}_{text}_{speed}.npy'
                        if not path.exists():yield path,windows(say('ko+'+voice,text,speed))
        with ThreadPoolExecutor(6) as pool: print('generated',len(list(pool.map(job,items()))))
if __name__=='__main__':generate()
