from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from faster_whisper import WhisperModel
from pathlib import Path
import numpy as np,subprocess as sp
x=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',str((RECORDINGS/'음성 261231_150250.m4a')),'-ac','1','-ar','16000','-f','s16le','-']),'<i2').astype('f')/32768
m=WhisperModel('medium',device='cpu',compute_type='int8',cpu_threads=10,local_files_only=True)
def analyze(a):
 segs,_=m.transcribe(a,language='ko',temperature=0,beam_size=5,condition_on_previous_text=False,word_timestamps=True,no_speech_threshold=None)
 for s in segs:
  for w in s.words:
   t=w.word.strip(' .,!?:'); print(t if t in ['고래야','고래','야','그래야','거래야','오래야','고래가','오늘','날씨','어때','그래','고려야','골애야','이븐','하이','고래여','꼬레야','고레야','거래','오래','고래야고래야'] else 'other', round(w.probability,2),end=';')
 print()
analyze(x)
for lo,hi in [(0,1.9),(1.9,3.7),(3.7,5.6),(5.6,7.3),(7.3,9.1),(9.1,11),(11,13.5),(13.5,15.6),(15.6,17),(17,18.2),(18.2,20.2)]:
 analyze(np.pad(x[int(lo*16000):int(hi*16000)],(4800,8000)))
