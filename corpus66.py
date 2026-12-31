"""Synthetic continuous-listening sessions for stock-structure head training.

Offline only. Speech is eSpeak NG with voice variants, pitch and rate changes,
then speed, room, microphone-response, level and background perturbations.
Each session is one continuous stream, so the frozen front keeps real history
across utterances, as it does while the glasses listen. Labels mark every
utterance; keyword utterances are the positives for output 0 and the stock
English phrases are kept labelled so stock behaviour can be compared.

This is not a recording of the glasses microphone and not a speaker model.
"""
import ctypes as c
import hashlib
from pathlib import Path

import numpy as np

import audio_probe as ap
from projection30 import capture
from event12 import stock as REPRESENTATIVE
from stock23 import features

RATE = 16000
VARIANT_DIR = Path(ap.e.get_data_path())/'voices'/'!v'
# Variants that do not sound like a person are kept for training only.
ROBOTIC = {'UniRobot', 'anikaRobot', 'robosoft', 'robosoft2', 'robosoft3', 'robosoft4',
           'robosoft5', 'robosoft6', 'robosoft7', 'robosoft8', 'croak', 'Tweaky', 'RicishayMax',
           'RicishayMax2', 'RicishayMax3', 'kaukovalta'}


# 'Demonic' crashes the synthesiser on some Korean input.
EXCLUDED = {'Demonic'}


def variants():
    names = sorted(p.name for p in VARIANT_DIR.iterdir() if p.name not in EXCLUDED)
    held = [n for n in names if n not in ROBOTIC and int(hashlib.sha256(n.encode()).hexdigest(), 16) % 4 == 0]
    return [n for n in names if n not in held], held


KEYWORD = ['고래야', '고래야!', '고래야?', '고래야.']
NEAR = ['고래', '고래가', '고래는', '고래고래', '오래야', '그래야', '노래야', '놀래야', '골라야', '고려야',
        '코레아', '고래요', '그래', '그래요', '거래야', '구래야', '오래오래', '고르라고', '모래야', '도래야',
        '고래 봤어', '그래야지', '노래 해', '노래방 가자', '고래밥', '그러니까', '고맙다', '괜찮아']
KOREAN = [
    '주말에 뭐 했어', '집에서 책 읽었어', '예약은 했니', '두 자리 남았대', '출발할 준비 됐어', '잠시만 신발 신고',
    '지갑 어디 뒀지', '가방 안에 있잖아', '다음 역에서 내려', '왼쪽 문 맞지', '어제 영화 어땠어', '끝이 좀 아쉽더라',
    '이건 무슨 맛이야', '복숭아 맛이래', '창가에 앉을까', '저쪽이 좋겠다', '사진은 잘 나왔니', '나중에 보내 줄게',
    '숙제 다 했어', '한 장 남았어', '장 보러 갈까', '우유도 사야 돼', '이거 입어 봐', '다른 색은 없나요',
    '카드로 할게요', '영수증 드릴까요', '배고프지 않아', '아까 빵 먹었어', '오늘 회의 있어', '오후로 옮겼어',
    '요즘 어떻게 지내', '늘 비슷하지', '먼저 들어가세요', '내일 뵙겠습니다', '누가 왔나 봐', '내가 나가 볼게',
    '어느 쪽으로 가야 돼', '이쪽으로 돌아가자', '어디까지 읽었어', '거의 다 읽었어', '점심 뭐 먹을래', '국수 어때',
    '날씨가 꽤 춥네', '목도리 챙겨', '버스 언제 와', '오 분 남았어', '이 노래 좋다', '가수가 누구야',
    '불 좀 꺼 줘', '창문 닫을까', '물 한 잔 줄래', '냉장고에 있어', '전화 왔었어', '나중에 다시 걸게',
    '이번 주 금요일 시간 돼', '저녁에 약속 있어', '커피 마실래', '따뜻한 걸로', '길이 많이 막히네', '다른 길로 가자',
    '고양이 밥 줬어', '아침에 줬어', '휴가 어디로 가', '바다 보러 갈까', '그 책 재밌어', '생각보다 길더라',
    '음악 소리 좀 줄여 줘', '이 정도면 돼', '택배 왔대', '문 앞에 두래', '운동 다녀올게', '조심해서 다녀와',
    '오늘 몇 시에 끝나', '여섯 시쯤', '이것 좀 도와줄래', '잠깐만 기다려', '어디 아파', '머리가 좀 아파',
    '약 먹었어', '아까 먹었어', '차 막히니까 일찍 나가자', '그래 그러자', '여기 자리 있어요', '네 앉으세요',
    '계산은 어디서 해요', '저쪽 카운터요', '얼마예요', '만 이천 원입니다', '포장되나요', '네 가능해요',
    '빨래 좀 개 줘', '이따 할게', '아이들 데리러 갈게', '세 시 반까지 가면 돼', '오랜만이다', '잘 지냈어',
    '그동안 뭐 하고 지냈어', '일이 좀 바빴어', '이번 역은 시청입니다', '내리실 문은 오른쪽입니다',
    '안녕하세요 반갑습니다', '처음 뵙겠습니다', '혹시 이거 떨어뜨리셨어요', '아 감사합니다',
    '오늘 하루 어땠어', '그냥 그랬지 뭐', '이거 얼마 주고 샀어', '세일해서 싸게 샀어', '내일 비 온대',
    '우산 챙겨야겠다', '시험 잘 봤어', '생각보다 어려웠어', '배터리가 거의 없어', '충전기 빌려 줄까']
ENGLISH = [
    'how are you', 'what time is it', 'let me know', 'good evening', 'hey Evan', 'hey Eden', 'hi Evan',
    'hey Stephen', 'see you tomorrow', 'turn on the light', 'where are my keys', 'that sounds good',
    'I will call you later', 'can you hear me', 'thank you so much', 'not right now', 'even so',
    'have a nice day', 'is it raining', 'let us go home', 'what do you think', 'every evening',
    'heaven knows', 'hey everyone', 'hi there', 'okay', 'seven eleven', 'eleven', 'evening news']
STOCK = ['Hey Even', 'Hi Even']


def split(items, salt):
    key = lambda s: int(hashlib.sha256((salt+s).encode()).hexdigest(), 16) % 4
    return [s for s in items if key(s)], [s for s in items if not key(s)]


def speak(variant, text, rate, pitch, spread):
    lang = 'en-us' if text.isascii() else 'ko'
    ap.parts.clear()
    assert ap.lib.espeak_SetVoiceByName(f'{lang}+{variant}'.encode()) == 0
    for parameter, value in ((1, rate), (3, pitch), (4, spread)):
        assert ap.lib.espeak_SetParameter(parameter, int(value), 0) == 0
    s = text.encode()
    assert ap.lib.espeak_Synth(s, c.c_size_t(len(s)+1), 0, 1, 0, 1, None, None) == 0
    x = np.frombuffer(b''.join(ap.parts), '<i2').astype(float)
    if len(x) < 1600 or np.ptp(x) < 1000:
        return None
    x = np.interp(np.arange(0, len(x), ap.hz/RATE), np.arange(len(x)), x)
    a = np.flatnonzero(abs(x) > 0.02*abs(x).max())
    return x[a[0]:a[-1]+1]


def room(rng):
    if rng.random() < .45:
        return None
    rt60 = rng.uniform(.12, .6)
    n = int(rt60*RATE)
    t = np.arange(n)/RATE
    tail = rng.normal(size=n)*np.exp(-6.9*t/rt60)*10**rng.uniform(-1.6, -.6)
    tail[:int(.003*RATE)] = 0
    tail[0] = 1
    return tail


def microphone(rng, n):
    hz = np.fft.rfftfreq(n, 1/RATE)
    anchors = [0, 120, 300, 700, 1500, 3000, 5000, 8000]
    curve = rng.normal(0, .25, len(anchors))
    mode = rng.random()
    if mode < .3:      # pre-emphasis like tilt
        k = rng.uniform(.5, .97)
        tilt = abs(1-k*np.exp(-2j*np.pi*hz/RATE))
    elif mode < .5:    # dull microphone
        tilt = 1/np.sqrt(1+(hz/rng.uniform(1800, 4500))**4)
    else:
        tilt = np.ones_like(hz)
    tilt *= 1/np.sqrt(1+(rng.uniform(60, 250)/np.maximum(hz, 1))**4)    # handling high-pass
    return np.exp(np.interp(hz, anchors, curve))*tilt


def session(seed, words, keywords, ambient, length=60.):
    """One continuous stream with per-session room, microphone and level."""
    rng = np.random.default_rng(seed)
    voices = rng.choice(words['voices'], size=rng.integers(1, 4), replace=False)
    n = int(length*RATE)
    speech = np.zeros(n+RATE)
    labels = []
    t = int(rng.uniform(.4, 1.6)*RATE)
    while t < n-RATE:
        u = rng.random()
        if u < keywords:
            text, kind = str(rng.choice(KEYWORD)), 'keyword'
        elif u < keywords+.18:
            text, kind = str(rng.choice(words['near'])), 'near'
        elif u < keywords+.30:
            text, kind = str(rng.choice(STOCK)), 'stock'
        elif u < keywords+.45:
            text, kind = str(rng.choice(words['english'])), 'english'
        else:
            text, kind = str(rng.choice(words['korean'])), 'korean'
        x = speak(str(rng.choice(voices)), text, rng.uniform(115, 215), rng.uniform(20, 80), rng.uniform(20, 90))
        if x is None:
            continue
        x = np.interp(np.arange(0, len(x), rng.uniform(.88, 1.12)), np.arange(len(x)), x)
        x *= 10**rng.uniform(-.35, .35)/abs(x).max()
        if t+len(x) >= n:
            break
        speech[t:t+len(x)] += x
        labels.append((t, t+len(x), kind, text))
        t += len(x)+int(rng.uniform(.25, 2.6 if kind == 'keyword' else 1.4)*RATE)
    rir = room(rng)
    if rir is not None:
        speech = np.convolve(speech, rir)[:len(speech)]
    speech = np.fft.irfft(np.fft.rfft(speech)*microphone(rng, len(speech)), len(speech))
    level = 10**rng.uniform(np.log10(60), np.log10(26000))
    speech *= level/max(1e-9, abs(speech).max())
    floor = rng.normal(size=len(speech))*10**rng.uniform(0, .8)
    mode = rng.random()
    if mode < .4:
        bg = np.concatenate([ambient[i] for i in rng.integers(len(ambient), size=len(speech)//len(ambient[0])+1)])
        bg = bg[:len(speech)]*10**rng.uniform(-2.2, -.4)*level/max(1, np.percentile(abs(bg), 99.5))
    elif mode < .7:
        white = rng.normal(size=len(speech))
        pink = np.fft.irfft(np.fft.rfft(white)/np.sqrt(np.maximum(1, np.fft.rfftfreq(len(white), 1/RATE)/50)), len(white))
        bg = pink/pink.std()*10**rng.uniform(.3, 2.2)
    else:
        bg = 0
    pcm = np.rint(speech+floor+bg).clip(-32767, 32767)[:n]
    return pcm, [l for l in labels if l[1] <= n]


AMBIENT = {'train': (1, 2, 3, 4), 'held': (5,)}


def one(seed, part, keywords, out, ambient_dir):
    """Build one session file; run in its own process so a synthesiser crash only loses it."""
    import json
    path = Path(out)/f's{seed}.npz'
    if path.exists():
        return
    words = vocab()[part == 'held']
    ambient = np.vstack([np.load(Path(ambient_dir)/f'esc8_{k}.npz')['a'] for k in AMBIENT[part]]).astype(float)
    pcm, labels = session(seed, words, keywords, ambient)
    w = features(pcm)
    front = capture(w, REPRESENTATIVE.read_bytes(), early=True)[0].astype('<f2')
    tmp = path.with_name(path.stem+'.tmp.npz')
    np.savez(tmp, w=w, front=front, labels=json.dumps(labels), sha=hashlib.sha256(pcm.tobytes()).hexdigest())
    tmp.rename(path)


def build(out, part, seeds, keywords, ambient_dir, workers=16):
    import subprocess, sys
    from concurrent.futures import ThreadPoolExecutor
    Path(out).mkdir(exist_ok=True)
    here = str(Path(__file__).resolve().parent)

    def job(seed):
        r = subprocess.run([sys.executable, '-B', '-c',
                            f'import sys;sys.path.insert(0,{here!r});import corpus66;'
                            f'corpus66.one({seed},{part!r},{keywords},{str(out)!r},{str(ambient_dir)!r})'],
                           capture_output=True, timeout=900, cwd=here)
        return seed, r.returncode
    with ThreadPoolExecutor(workers) as pool:
        return [x for x in pool.map(job, seeds) if x[1] != 0]


def vocab():
    train_v, held_v = variants()
    tk, hk = split(KOREAN, 'ko66')
    te, he = split(ENGLISH, 'en66')
    tn, hn = split(NEAR, 'near66')
    return ({'voices': train_v, 'korean': tk, 'english': te, 'near': tn},
            {'voices': held_v, 'korean': hk, 'english': he, 'near': hn})


def decode(path):
    import subprocess
    raw = subprocess.check_output(['ffmpeg', '-loglevel', 'error', '-i', str(path), '-ac', '1', '-ar', str(RATE),
                                   '-f', 's16le', '-'])
    return np.frombuffer(raw, '<i2').astype(float)


def real_session(seed, clips, ambient, length=60.):
    """Continuous stream of real read speech (negatives only) with session-level perturbations."""
    rng = np.random.default_rng(seed)
    n = int(length*RATE)
    speech = np.zeros(n)
    labels = []
    t = int(rng.uniform(.3, 1.5)*RATE)
    order = rng.permutation(len(clips))
    for i in order:
        x = clips[i]
        a = np.flatnonzero(abs(x) > .03*abs(x).max())
        x = x[a[0]:a[-1]+1]
        x = x/abs(x).max()*10**rng.uniform(-.3, .3)
        if t+len(x) >= n:
            break
        speech[t:t+len(x)] = x
        labels.append((t, t+len(x), 'real', ''))
        t += len(x)+int(rng.uniform(.2, 1.5)*RATE)
    rir = room(rng)
    if rir is not None:
        speech = np.convolve(speech, rir)[:n]
    speech = np.fft.irfft(np.fft.rfft(speech)*microphone(rng, n), n)
    level = 10**rng.uniform(np.log10(60), np.log10(26000))
    speech *= level/max(1e-9, abs(speech).max())
    floor = rng.normal(size=n)*10**rng.uniform(0, .8)
    bg = 0
    if rng.random() < .4:
        bg = np.concatenate([ambient[i] for i in rng.integers(len(ambient), size=n//len(ambient[0])+1)])[:n]
        bg = bg*10**rng.uniform(-2.2, -.6)*level/max(1, np.percentile(abs(bg), 99.5))
    return np.rint(speech+floor+bg).clip(-32767, 32767), labels


def one_real(seed, folder, part, out, ambient_dir, per=12):
    import json
    path = Path(out)/f's{seed}.npz'
    if path.exists():
        return
    files = sorted(Path(folder).glob('*.wav'))
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(files), size=min(per, len(files)), replace=False)
    clips = [decode(files[i]) for i in pick]
    ambient = np.vstack([np.load(Path(ambient_dir)/f'esc8_{k}.npz')['a'] for k in AMBIENT[part]]).astype(float)
    pcm, labels = real_session(seed, clips, ambient)
    w = features(pcm)
    front = capture(w, REPRESENTATIVE.read_bytes(), early=True)[0].astype('<f2')
    tmp = path.with_name(path.stem+'.tmp.npz')
    np.savez(tmp, w=w, front=front, labels=json.dumps(labels), sha=hashlib.sha256(pcm.tobytes()).hexdigest())
    tmp.rename(path)


def build_real(out, folder, part, seeds, ambient_dir, workers=8):
    import subprocess, sys
    from concurrent.futures import ThreadPoolExecutor
    Path(out).mkdir(exist_ok=True)
    here = str(Path(__file__).resolve().parent)

    def job(seed):
        r = subprocess.run([sys.executable, '-I', '-B', '-c',
                            f'import sys;sys.path.insert(0,{here!r});import corpus66;'
                            f'corpus66.one_real({seed},{str(folder)!r},{part!r},{str(out)!r},{str(ambient_dir)!r})'],
                           capture_output=True, timeout=900, cwd=here)
        return seed, r.returncode, r.stderr[-300:]
    with ThreadPoolExecutor(workers) as pool:
        return [x for x in pool.map(job, seeds) if x[1] != 0]
