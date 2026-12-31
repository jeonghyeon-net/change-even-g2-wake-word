# 작업 공간: 0.0.2.8~0.0.3.3 후보 제작·검증·설치 스크립트

0.0.2.8부터 0.0.3.3까지 각 후보를 만들고 검증하고 설치할 때 실제로 실행한 스크립트를 모두 모았다. 원래 개인 작업 폴더에서 돌렸으며, 바꾼 것은 경로 지정뿐이다. 경로는 [`g2paths.py`](g2paths.py)의 환경변수로 정하고, 계산 로직은 실행 당시와 같다. 결과 해석은 [66라운드](../ROUND66.md)와 [DEVICE.md 5.49·5.50](../DEVICE.md)을 따른다.

## 구성

|위치|내용|
|---|---|
|`*.py` (113개)|0.0.2.8~0.0.3.1 시기의 실험, 데이터 구축, 학습, 패키징, 회차별 전송·재시작·모의 전송|
|`cc/*.py` (17개)|0.0.3.2·0.0.3.3의 세션 구축, 학습, 기준점 선택, Grus 정밀 검증|
|`pack66.py`·`pack67.py`·`make66.py`·`make67.py`|0.0.3.2·0.0.3.3 패키지 생성, 직전 회차 스크립트를 치환해 다음 회차 스크립트 생성|
|`transition*.py`·`restart*.py`·`loop*.py`|회차별 왼쪽 전송·재시작·81블록 모의 전송(BlueZ 전용)|
|`patches/` (209개)|후보별 12,080바이트 계수 패치(`check31.FIELDS` 순서)|
|`cc/models/` (85개)|학습 체크포인트(`head66.Head` 피클)|
|`cc/logs/` (45개)|학습·선택·정밀 검증·패키징·전송 로그|
|`meta/`|후보 선별 표|
|릴리스 [`workspace-data-1`](https://github.com/jeonghyeon-net/change-even-g2-wake-word/releases/tag/workspace-data-1)|합성·FLEURS 세션, ESC 소음, 역대 패키지, LAB 이미지. 해시는 릴리스의 `SHA256SUMS`|

### 공개하지 않은 것

- 소유자 음성 녹음, 그리고 녹음으로 만든 데이터: `user_*` 세션, 0.0.2.8~0.0.3.1 시기의 `calls15.npz`·`data9.npz` 등 특징 캐시. 음성 생체정보이기 때문이다. 녹음만 있으면 아래 명령으로 다시 만들 수 있다.
- 회차 표식(`left*.pin`·`attempt*`·`end*`·`reset*.once`). 핀은 블루투스 주소의 해시다. 표식이 없는 컴퓨터에서는 기존 전송 스크립트가 실행을 거부한다. 이는 의도한 안전장치다.

## 새 컴퓨터(맥 포함)에서 준비

```bash
git clone https://github.com/jeonghyeon-net/change-even-g2-wake-word.git
cd change-even-g2-wake-word
export G2_WORK=~/g2-work            # 데이터·모델·패키지가 놓일 곳
python3 workspace/setup_work.py     # 패치·모델 복사, 릴리스 약 780MB 내려받기·해시 검증·풀기
```

어디서 무엇이 돌아가는지는 다음과 같다.

|단계|맥에서 바로|Linux x86-64(맥은 Docker)|
|---|---|---|
|학습(`tune66c.py`·`tune67.py`), 호스트 평가(`select66.py`·`select67.py`·`shift.py`)|가능(numpy만 사용)|가능|
|세션 구축, Grus 정밀 검증(`exact66.py`), 패키징|불가|가능|
|전송·재시작·버전 조회|불가|BlueZ가 있는 Linux만 가능|

Grus C-model은 x86-64 Linux 정적 라이브러리다. 맥에서는 아래 컨테이너 안에서 돌린다. Apple 실리콘에서는 에뮬레이션이라 느리다. 이 이미지는 x86-64 Linux에서 podman으로 빌드해 확인했다. 컨테이너 안에서 0.0.3.3 모델에 FLEURS 평가 세션 하나를 Grus로 돌린 결과(1,497창, 첫 출력 최댓값 0.352)는 호스트 결과와 같았다. 맥에서 직접 빌드해 보지는 않았다.

```bash
docker build --platform linux/amd64 -t g2-work workspace
docker run --rm -it --platform linux/amd64 \
  -v "$PWD":/repo -v "$G2_WORK":/work -v ~/Downloads:/recordings g2-work bash
```

전송 스크립트에 쓰는 플래셔는 upstream에서 고정 커밋을 받는다.

```bash
git clone https://github.com/jimrandomh/g2flash.git "$G2_WORK/g2flash"
git -C "$G2_WORK/g2flash" checkout f37010b17ead24313626aab8882b4152d52bfd3c
```

컨테이너 밖에서 돌릴 때는 `PYTHONPATH=<repo>:<repo>/tests`를 지정하고, [README의 NPU 시뮬레이터](../README.md) 항목대로 `/tmp/g2gxhost`와 `/tmp/lvp_kws`를 준비한다. 파이썬 패키지 버전은 `requirements-acoustic.txt`(Python 3.12)와 `requirements-ble.txt`(Python 3.14)에 있다.

환경변수:

|변수|뜻|기본값|
|---|---|---|
|`G2_WORK`|데이터·모델·패키지·표식|`<repo>/work`|
|`G2_RECORDINGS`|소유자 녹음 폴더|`~/Downloads`|
|`G2_LAB_IMAGE`|전송 스크립트가 대조하는 LAB 이미지|`$G2_WORK/LAB-goraeya-2.5.1.12.bin`|
|`G2_FLASHER`|upstream [g2flash](https://github.com/jimrandomh/g2flash) `f37010b`의 `g2flash.py`|`$G2_WORK/g2flash/g2flash.py`|
|`G2_FLEURS`|FLEURS ko_kr `dev/`·`test/` 압축 해제 폴더|`~/.cache/g2data/fleurs_ko`|

## 재현 순서

아래 명령은 `cd $G2_WORK/cc`에서 실행하며, `W=<repo>/workspace`로 둔다. 컨테이너 안이라면 `W=/repo/workspace`다.

### 1. 세션

릴리스를 받았다면 공개 세션은 이미 있다. 직접 다시 만들려면 다음을 실행한다.

```bash
python $W/esc8.py                   # ESC-50 소음 5개 폴드 → $G2_WORK/esc8_*.npz
python $W/cc/build66.py             # eSpeak NG 합성: train66 160, held66 48, fa66 40
python $W/cc/build_real66.py        # FLEURS: real_tr(dev) 60, real_ho(test) 80
```

FLEURS 원본은 `https://huggingface.co/datasets/google/fleurs/resolve/main/data/ko_kr/audio/{dev,test}.tar.gz`에서 받는다.

|파일|SHA-256|
|---|---|
|`dev.tar.gz`|`496edcb5323e75b4a2830f5b5623684a0baf86d3728101853fd4fe503372157c`|
|`test.tar.gz`|`3489e529f2aad18d3357b746c5f955941d258b79dc60d8a102d5bced2a223184`|

녹음 세션은 `$G2_RECORDINGS`의 다음 파일에서 만든다.

- `음성 261231_150250.m4a`: 연속 호출 11회
- `고래야.m4a`
- `고래야라고.m4a`
- `안됨 이거.m4a`: 힘을 빼고 부른 호출. 앞 1.3초만 쓴다.

```bash
python $W/cc/user66.py              # user_tr 60, user_ho 20, user_all 80
python $W/cc/user66.py casual       # user_cas 100, user_cas_ho 20
```

### 2. 0.0.3.2 (`SE`, 패키지 `gw66_se25`)

```bash
R="lr=dict(E=.3,taps=.003,M=.3,q=.6,bias=.01),pull=dict(E=1e-6,taps=.01,M=1e-6),q_decay=1e-6,quantize=False,steps=6000,objective='rank',init_bias=0.,pos_weight=1.,distill=1.,hard=4096,batch=6144,rank_margin=4.,rank_tau=1."
USERW=3 python $W/cc/tune66c.py RE user_tr "$R"     # 녹음 4건을 뺀 검증용
USERW=3 python $W/cc/tune66c.py SE user_all "$R"    # 설치용
python $W/cc/select66.py RE_raw.pkl SE_raw.pkl      # 편향 이동별 검출·오호출 곡선
python $W/cc/shift.py SE_raw.pkl 2.5 SE_p25.pkl
python $W/cc/exact66.py SE_p25.pkl                  # Grus + 순정 판정 규칙
```

### 3. 0.0.3.3 (`CA`, 패키지 `gw67_ca20`)

```bash
R2="lr=dict(E=.15,taps=.0015,M=.15,q=.3,bias=.005),pull=dict(E=1e-6,taps=.01,M=1e-6),q_decay=1e-6,quantize=False,steps=1500,objective='rank',init_bias=0.,pos_weight=1.,distill=1.,hard=4096,batch=6144,rank_margin=4.,rank_tau=1.,seed=7"
START=SE_raw.pkl USERW=3 python $W/cc/tune67.py CA user_all+user_cas "$R2"
python $W/cc/select67.py SE_raw.pkl CA_raw.pkl
python $W/cc/shift.py CA_raw.pkl 2.0 CA_p20.pkl
python $W/cc/exact66.py CA_p20.pkl
```

### 4. 패키지와 회차 스크립트

```bash
cd $G2_WORK
python -c "import pickle,sys; sys.path.insert(0,'<repo>'); open('gw67_ca20.raw','xb').write(pickle.load(open('cc/CA_p20.pkl','rb')).patch())"
python $W/pack67.py gw67_ca20 $(sha256sum gw67_ca20.raw | cut -d' ' -f1)
python $W/make67.py gw67_ca20 <TRIAL> <HEADER> <PAYLOAD>   # pack67이 출력한 세 해시
G2_TEST_FLASHER=$G2_FLASHER python $W/loop67.py              # 81블록 모의 전송, 기기 연결 없음
```

이미 쓴 회차의 스크립트는 남아 있으므로 `make67.py`는 덮어쓰지 않고 멈춘다. 다음 설치는 회차 69, 버전 `0x304`(0.0.3.4)이다. 이전 패키지를 `gw67_ca20.bin`으로 두고, `pack67.py`·`make67.py`를 같은 방식으로 치환해 만든다. 학습은 BLAS 스레드 수에 따라 마지막 자리가 조금 달라질 수 있다. 설치본과 같은지는 패치의 SHA-256으로 확인한다.

## 회차 기록

|회차|패키지|코덱|결과|
|---|---|---|---|
|8|`guard8.bin`|0.0.2.8|적용. 실제 낭독 80분 오호출 66회(오프라인)|
|15|`calls15_full.bin`|0.0.2.9|적용|
|23|`mix23_222_full.bin`|0.0.3.0|적용|
|25|`cold25_110_full.bin`|0.0.3.1|적용. 착용 시 무반응|
|66|`gw66_se25.bin`|0.0.3.2|적용. 또박또박 부르면 동작|
|67|`gw67_ca20.bin`|—|블록 전송 중 끊김, END 전 중단. 0.0.3.2 유지|
|68|`gw67_ca20.bin`|0.0.3.3|적용. 힘을 빼고 불러도 동작|

`joint9_noise.bin`은 만들었지만 설치하지 않았다. 각 회차의 전송·재시작은 매번 착용 해제, 전원이 연결된 충전 케이스, 휴대폰 연결 해제를 확인하고 그 패키지 한정으로 승인받은 뒤 한 번씩만 실행했다([안전 런북](../SAFETY_RUNBOOK.md)).
