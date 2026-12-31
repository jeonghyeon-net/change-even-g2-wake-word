# Even G2 — ‘고래야’ 호출어 연구

Even Realities G2의 GX8002B 코덱에서 기존 Hey Even / Hi Even 대신 한국어 호출어 한 개를 검출하기 위한 **비공식 오프라인 실험**이다. 현재 mix45는 순정 NPU 명령과 CPU 코드를 유지하고 네 층의 모델 계수·출력 편향과 필수 CRC만 바꾼다.

**왼쪽에 수정한 고래야 코덱만 전송한 뒤 재시작해 `0.0.2.6 → 0.0.2.7` 적용과 메인 `2.5.1.12` 유지를 확인했다.** 착용 시험에서 수동으로 Even AI를 열면 음성을 인식했지만 ‘고래야’에는 반응하지 않았다. 이전 실패본도 같은 버전이므로 [실기 기록](DEVICE.md)의 해시로 구분한다.

합성음에서 ‘고래야’ 96/126, 기존 호출어 0/168. 별도 일상 문장에서는 오호출도 있었다. 사람의 음성 인식률이나 배터리 측정값이 아니다. 호출 번호 100을 재사용하는 것만으로 AI 제공자가 바뀌지는 않는다.

## 처음 읽는 순서

|궁금한 점|읽을 곳|
|---|---|
|어디까지 됐나? 왜 문자열이 아니라 모델인가? 음성이 어떻게 이벤트가 되나?|[연구 안내서: 구조·원리·실측 범위·재현](GUIDE.md)|
|‘고래야’로 무엇이 열리나? 공식 앱 없이 메뉴와 AI를 바꿀 수 있나?|[순정 UI와 대체 앱 조사·설계](COMPANION.md) — 공개 구현 대조 결과이며 자체 앱은 아직 없다.|
|어떤 방법을 시도하고 왜 버렸나? 이전 수치가 왜 다른가?|[시행착오와 선택 근거](HISTORY.md)|
|다른 호출어로 바꾸거나 오호출을 줄이려면?|[학습·평가 절차](TRAINING.md) — 이름만 바꾸는 기능은 없다.|
|새 순정 OTA가 나왔거나 모델 위치가 달라졌다면?|[버전 갱신과 호환성 판단](UPDATES.md)|
|ZIP 파일의 용도와 연결 확인 방법은?|[설치 전 점검](INSTALL.md) — `restore.py`는 기기 복구 도구가 아니다.|
|내 G2 펌웨어가 2.5.1.12인지, 케이스가 양쪽을 감지하는지?|[실기 확인 기록](DEVICE.md) — 초기 실패, 왼쪽 순정 복구와 수정본 적용, 케이스 1.2.57 상태.|
|다른 사람들의 G2 커스텀 펌웨어 실기 설치는 어디까지?|[커스텀 펌웨어 실기 사례 조사](FIELD_RESEARCH.md) — 성공·실패·미검증 사례 구분.|
|기기는 왜 벽돌이 나고, 우리 2.5.1.12에서 무엇이 가능한가?|[벽돌 분석](BRICK_ANALYSIS.md) — 공개 사례·코드 위험·복구 한계.|
|지금 설치해도 되나? 무엇을 먼저 확인하나?|[안전 준비 런북](SAFETY_RUNBOOK.md) — **현재 NO-GO**, 명시적 위험 수용 전까지 펌웨어 쓰기 금지.|
|기존 결과를 직접 대조하려면?|[통합 실험](ROUND63.md) · [초기 분석 정정](RESEARCH.md) · [버전별 원본 해시](firmware/index.json)|
|지난 설치본의 실기 결과를 오프라인에서 설명할 수 있나?|[66라운드](ROUND66.md) — 처음 듣는 목소리·음량 내성과 실제 한국어 낭독 오호출, 순정 구조 재학습 도구.|
|설치한 후보를 다른 컴퓨터에서 그대로 재현할 수 있나?|[작업 공간](workspace/README.md) — 0.0.2.8~0.0.3.3 제작·검증·설치 스크립트 전체, 모델·패치·로그, 공개 데이터 릴리스와 맥 준비 절차.|

아래 빌드는 **둘 중 목적에 맞는 하나**를 고른다. 둘 다 순정에서 출발하며 별도의 재학습이나 안경 연결이 필요 없다. `python -O`는 사용하지 않는다.

### 전체 OTA 준비 (실기 미검증)

[설치 전 점검](INSTALL.md) · [2.3.0.24 실험 키트](https://github.com/jeonghyeon-net/change-even-g2-wake-word/releases/tag/ota-lab-v1). 기기와 다른 버전의 패키지를 사용하지 않는다. 2.5.1.12용 키트를 로컬에서 빌드·검증했고, `0.0.2.7` 버전 증가 후보는 오른쪽과 왼쪽 렌즈에 각 1회 전송해 양쪽 모두 BLE 복귀와 `2.5.1.12`를 확인했다. 그러나 오른쪽은 코덱이 없는 팔(`0.0.0.0`)이었고, 왼쪽은 전송 후 코덱 버전이 `0.0.2.6`에서 `0.0.0.0`으로 바뀌어 적용 여부를 확인하지 못했다. 6개 전체 OTA가 부트로더까지 전송하고 2.5.1.12 사망 렌즈 복구 경로가 없으므로 **추가 설치는 여전히 NO-GO**다. 자세한 기록은 [실기 확인 기록](DEVICE.md)에 있다.

```sh
python3 verify_kit.py /path/to/G2-goraeya-2.5.1.12-vbump-lab 2.5.1.12 --ready
# 현재는 알려진 차단 사유가 있어 종료 코드 2 (NO-GO)
```

**기본 6-component `g2flash` OTA를 그대로 보내지 않는다.** [벽돌 분석](BRICK_ANALYSIS.md)과 [안전 런북](SAFETY_RUNBOOK.md)을 먼저 읽는다.

```sh
git clone https://github.com/jimrandomh/g2flash.git
git -C g2flash checkout --detach f37010b17ead24313626aab8882b4152d52bfd3c
python3 prepare_ota.py 2.3.0.24 g2flash/g2flash.py
# 2.5.1.12 오프라인 버전 증가 후보 (기존 ZIP은 유지, 실기 전송 금지)
python3 prepare_ota.py 2.5.1.12 g2flash/g2flash.py --dir lab-output --bump-codec-version
```

### mix45 실험 코덱 만들기

저장소 루트에서 Python 3.12 표준 라이브러리만으로 실행한다. 출력 디렉터리는 미리 만들고 기존 파일은 덮어쓰지 않는다.

```sh
mkdir -p lab-output
python3 build_mix45.py firmware/2.3.0.24.bin --dir lab-output
python3 -m unittest discover -s tests
```

입력은 순정 OTA 또는 코덱이다. 출력은 코덱 `LAB_ONLY_245834c8ab97.fwpk.test`(위 버전 기준)이며 OTA는 저장하지 않는다. 순정 모델이 바뀌었거나 이미 패치된 경우 거부한다. 22개 버전 외 호환은 보장하지 않는다.

[고정 합성음 평가](ROUND46.md)에서 고래야 96/126, 기존 호출어 0/168, 유사음 11/126. [별도 문장 평가](ROUND45.md)에서는 일상 오호출이 3/288이었다. [보정 주기](ROUND50.md)에 따라 결과가 달라진다. 아래 내용은 이전 실험 기록이다.

**[통합 검증 결과와 재현 방법](ROUND63.md)**: 순정과 시험본에서 동일한 점수로 보정, 후보 선택, 이벤트 FIFO, 알림 헤더와 페이로드를 비교했다. 사용자 명령 두 종류는 각각 0/42회 오호출이었다.

## 과거 실험과 개발 환경

아래 `stream27`은 비교용 과거 후보이며 현재 빌드에 넣지 않는다. 현행 모델만 재현할 때는 [안내서](GUIDE.md)의 최소 절차를 따른다.

### 연속 학습 시험본 stream27

기본 복원과 NPU·C-SKY 준비 후 `python stream27.py` → `python fit27.py`. 12개 합성 스트림 중 8개 학습, 4개 후보 선택. 특징 추출 전용 임시 명령은 최종 파일에 넣지 않았다. `patches/stream27.raw`를 portable 도구로 data/codec.bin에 적용한 파일의 SHA-256은 `a20bc1d1b969764f2a27a0fc6c40c29687993299b51e1e94404e1488ffd98997`. 편향·계수와 CRC만 256바이트 다르다. 배포본 22종은 교체와 복원만 검사했으며 아래 음성 시험은 2.3.0.24 기준이다.

고정 평가 스트림 7,434창씩: 무잡음 고래야 18/63, Even 0/84, 기타 4/126. 잡음 고래야 2/63, Even 0/84, 기타 0/126. 합성 음색 일부는 학습과 겹친다. 실제 사람 대상 정확도가 아니다.

## 실제 배포본 검증

[공식 CDN 원본 22개 및 SHA-256](firmware/index.json) · [버전별 파일](firmware/) · [검사 코드](releases26.py). 2.0.1.14~2.5.1.12에서 서로 다른 코덱 7종, 모델 시작 주소 6곳, 명령+가중치 129,964바이트는 전부 동일했다. 22개 모두 단일 계수 변경, CRC 검증, 원본 복원에 통과했다. 버전 출처: [openCFW](https://github.com/kalanihelekunihi/evenRealities-openCFW/tree/HEAD/g2/blobs/official), [even-g2-thai](https://github.com/rayriffy/even-g2-thai/tree/HEAD/docs/rebases). 모든 과거·미래 버전을 포괄하는 목록은 아니다.

첫 순정 구조 학습본(`train26.py` → `fit26.py`, 2.3.0.24)은 실패했다. 56개 합성 학습 구간, 1,776창에서 추출한 특징으로 학습했으나 학습 양성도 0/16이었다. 평가 시 7,434창씩 무잡음/잡음 각각 고래야 0/63, Even 0/84, 기타 오호출 1/126. 이전 CPU 후보와 다르다. 시험본은 설치하지 말 것.

## 다른 버전 검사

`python -m g2lab.portable 새파일.bin`으로 EVENOTA 또는 FWPK를 검사한다. 버전 번호나 절대 주소 대신 모델 서명 검색 후 명령과 가중치 전체의 해시를 확인한다. 같은 모델이 이동한 경우도 처리한다. `--head 분류층.raw --out 결과.test`는 같은 희소 배치의 766바이트 분류층을 적용하는 연구용 옵션이다. 모델이 달라졌거나 중복되면 중단한다. 구조 검사는 실기 호환성을 보장하지 않는다. 과거 차분 복원용 restore.py와 달리 이 도구는 펌웨어 파일 전체의 해시를 고정하지 않는다.

## 재현

Linux x86-64, Python 3.12 기준. 데이터 파일은 eSpeak 합성 음성 또는 그 출력이며 사람의 녹음은 없다. 검사에 `assert`를 사용하므로 `python -O`는 쓰지 않는다. 아래 명령은 저장소 루트에서 실행한다.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
mkdir -p data
# 저장소에 포함된 순정 사용. 다른 파일이 이미 있으면 덮어쓰지 않는다.
cp -n firmware/2.3.0.24.bin data/stock.bin
python restore.py
python -m unittest discover -s tests
python -c 'import verify21; verify21.test()'
```

`restore.py`는 원본 SHA-256 두 건과 무수정 재조립을 먼저 검증한 뒤 `patches/`의 zlib 압축 XOR 차분으로 네 개의 `.fwpk.test`를 로컬에 복원한다. 각 시험본 SHA-256과 FWPK CRC를 검사한다. 다른 버전에는 적용하지 않는다. OTA를 전송하지 않는다. 원본과 SDK 바이너리의 권리는 각 제공자에게 있다.

### NPU 시뮬레이터

기존 실험은 외부 의존성 경로가 고정되어 있다. 새 격리 환경에서 아래 경로가 비어 있는지 확인하고 사용한다. `gcc`, `g++`, `git` 필요. SDK 전체를 빌드할 필요는 없다.

```bash
git clone https://github.com/NationalChip/gxDNN.git /tmp/g2gxhost
git -C /tmp/g2gxhost checkout 0637b47c8fa0031f8f5651a903cd7d14716382fd
git clone https://github.com/NationalChip/lvp_kws.git /tmp/lvp_kws
git -C /tmp/lvp_kws checkout 8bf9ee5cb6eeb226011e61c15fa4981b83b93bd5
python stock23.py
python head24.py
python tap25.py
python basis25.py
```

`head24.py`의 선행 검사에는 구형 CTC 모델 크기 시험도 포함된다. 거기서 출력되는 `not runnable`은 중간 CTC 버전을 가리킨다. `tap25.py`는 실패한 직접 판독 대조군이다. `basis25.py`는 64회 측정을 사용한다. 가중치 변경 실험 전에 `python model_probe.py`로 원본 일치를 확인한다.

### C-SKY 및 과거 실험

[툴체인](https://github.com/Taixin-Semiconductor/XuanTie-CSKY-Toolchains/releases/download/untagged-714ed6e395fc96712ea8/csky-elfabiv2-tools-x86_64-minilibc-20250328.tar.gz) 다운로드 후 SHA-256을 검증한다.

```bash
echo 'ad5c8564ada7fbf77acb952448b03a394d7aafb56c945b2f8698d598076a69f9  csky-elfabiv2-tools-x86_64-minilibc-20250328.tar.gz' | sha256sum -c -
mkdir -p /tmp/csky-tc
tar xzf csky-elfabiv2-tools-x86_64-minilibc-20250328.tar.gz -C /tmp/csky-tc
python decision_probe.py
python compare18.py
python build22.py
```

추출 후 `/tmp/csky-tc/bin/csky-abiv2-elf-objdump` 위치를 확인한다. **SDK 원본 Makefile에는 버전 불일치 시 `killall make`가 있다.** 전체 SDK 빌드 실험은 별도 격리 환경에서 해당 줄 제거 후에만 진행한다. `sdk/`에 구형 CTC 설정과 패치를 보관했다. 초기 기록 [archive/BUILD.md](archive/BUILD.md), [archive/REPORT.md](archive/REPORT.md)는 아래 [연구 노트](RESEARCH.md)의 정정이 우선이다.

과거 RNN 캐시가 필요한 경우 `speech8/posteriors.npz`의 각 키를 `speech8/<키>.npy`로 풀고 `speech8/g2posterior_round7.npz`를 `/tmp/g2posterior_round7.npz`로 복사한다. 학습 스크립트는 같은 이름의 모델을 덮어쓸 수 있으므로 별도 작업 복사본에서 실행한다.

## 자료 안내

- [연구 노트와 성능 비교, 파일별 실행 범위](RESEARCH.md)
- [초기 차분 시험본 4개 SHA-256](patches/sha256.json) · [검증 도구](g2lab/) · [테스트](tests/)
- 자료 출처: [g2flash](https://github.com/jimrandomh/g2flash), [NationalChip SDK](https://github.com/NationalChip/lvp_kws), [Grus C-model](https://github.com/NationalChip/gxDNN), [Even Hub](https://github.com/even-realities), [커뮤니티 복구 도구와 제한](https://github.com/AM-Guru/evenRealities-webflasher). 케이스 복구 지원은 안경 본체의 복구 보장이 아니다.
