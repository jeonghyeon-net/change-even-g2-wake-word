"""No-keyword synthetic speech; count every event, including gaps."""
from build_mix45 import build
from relay35 import stock, scores, replay, np, Path, tempfile, ThreadPoolExecutor, Counter, hashlib
from audio_probe import say
from dynamic50 import Adaptive


PAIRS = [
    ('주말에 뭐 했어', '집에서 책 읽었어'), ('예약은 했니', '두 자리 남았대'),
    ('출발할 준비 됐어', '잠시만 신발 신고'), ('지갑 어디 뒀지', '가방 안에 있잖아'),
    ('다음 역에서 내려', '왼쪽 문 맞지'), ('어제 영화 어땠어', '끝이 좀 아쉽더라'),
    ('이건 무슨 맛이야', '복숭아 맛이래'), ('창가에 앉을까', '저쪽이 좋겠다'),
    ('사진은 잘 나왔니', '나중에 보내 줄게'), ('숙제 다 했어', '한 장 남았어'),
    ('장 보러 갈까', '우유도 사야 돼'), ('이거 입어 봐', '다른 색은 없나요'),
    ('카드로 할게요', '영수증 드릴까요'), ('배고프지 않아', '아까 빵 먹었어'),
    ('오늘 회의 있어', '오후로 옮겼어'), ('요즘 어떻게 지내', '늘 비슷하지'),
    ('먼저 들어가세요', '내일 뵙겠습니다'), ('누가 왔나 봐', '내가 나가 볼게'),
    ('어느 쪽으로 가야 돼', '이쪽으로 돌아가자'), ('어디까지 읽었어', '거의 다 읽었어')]


def corpus():
    rng = np.random.default_rng(53)
    parts, labels, n = [], [], 0
    for v, w in [('ko+m4','ko+f5'), ('ko+f3','ko+m5')]:
        for speed in (132, 158, 187):
            for idx in rng.permutation(len(PAIRS)):
                for voice, text in zip((v, w), PAIRS[idx]):
                    x = say(voice, text, speed)
                    u = np.flatnonzero(abs(x)>100)
                    x = x[u[0]:u[-1]+1]
                    gap = int(rng.integers(3200, 12800))
                    parts.extend([np.zeros(gap), x])
                    n += gap + len(x)
                    labels.append((n-len(x), n, text))
    audio = np.concatenate(parts+[np.zeros(16000)])
    print(len(labels), len(audio)/16000, hashlib.sha256(audio.tobytes()).hexdigest())
    # Append positive controls without changing any complete dialogue window.
    tail = np.concatenate([say(v, '고래야', s) for v in ('ko+m4','ko+f5') for s in (132,158,187)])
    full = np.concatenate([audio,tail])
    return full.astype('<f4'), labels, len(audio)


def main():
    import json
    path = Path('conversation53.npz')
    if not path.exists():
        pcm, labels, end = corpus()
        with path.open('xb') as f:
            np.savez_compressed(f,pcm=pcm,labels=json.dumps(labels),end=end)
    with np.load(path,allow_pickle=False) as data:
        pcm,labels,end=data['pcm'],json.loads(str(data['labels'])),int(data['end'])
    print('fixed',len(labels),end/16000,hashlib.sha256(pcm.tobytes()).hexdigest())
    audio=[pcm.astype(float),pcm+100*np.random.default_rng(530).normal(size=len(pcm))]
    cut = 1+(end-2320)//640
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(4) as pool:
        p = Path(tmp)/'mix45'
        p.write_bytes(build(stock.read_bytes()))
        jobs = [(q,i,pool.submit(scores,(q,x))) for q in (stock,p) for i,x in enumerate(audio)]
        for q,i,job in jobs:
            rows = job.result()
            ev = replay(q,rows)
            assert ev == replay(stock if q==p else p,rows)
            controls = [(t,payload) for t,_,payload in ev if t>=cut+3]
            print(q.name,i,'control events',len(controls))
            if q==p:
                assert controls and all(payload==b'd\0' for _,payload in controls)
            ev = [e for e in ev if e[0]<cut+3]
            times = [640*t+400 for t,_,_ in ev]
            print(q.name,i,'unadjusted',len(ev),Counter(next((text for a,b,text in labels if a<=s<b),'gap') for s in times))
            for interval in (500,50,5):
                probe = Adaptive(q)
                print(q.name,i,interval,sum(len(probe.step(row,interval=interval)) for row in rows[:cut]))

if __name__=='__main__':main()
