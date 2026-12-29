# Even G2 — ‘고래야’ 호출어 연구

Even Realities G2의 GX8002B 코덱에서 기존 Hey Even / Hi Even 대신 한국어 호출어 한 개를 검출하기 위한 **비공식 오프라인 실험**이다. 현재 mix45는 순정 NPU 명령과 CPU 코드를 유지하고 네 층의 모델 계수·출력 편향과 필수 CRC만 바꾼다.

**설치용 펌웨어가 아니다.** 순정 구조에서 합성 ‘고래야’ 일부를 검출했지만 오호출과 잡음 성능이 미흡하다. 과거 CPU 실험의 인식률을 순정 NPU 성능으로 해석하면 안 된다. 실물 부팅, 복구, 음성 품질, 배터리, 마이크 DSP, UART 전송과 본체 동작은 미검증이다. 호출 번호 100을 재사용하는 것만으로 AI 제공자가 바뀌지는 않는다.

### 전체 OTA 준비 (실기 미검증)

[설치 전 점검](INSTALL.md) · [2.3.0.24 실험 키트](https://github.com/jeonghyeon-net/change-even-g2-wake-word/releases/tag/ota-lab-v1). 기기와 다른 버전의 패키지를 사용하지 않는다. 새 키트를 생성하려면 고정한 g2flash 소스와 정확한 순정 버전을 지정한다. 기존 ZIP은 덮어쓰지 않는다.

```sh
git clone https://github.com/jimrandomh/g2flash.git
git -C g2flash checkout --detach f37010b17ead24313626aab8882b4152d52bfd3c
python3 prepare_ota.py 2.3.0.24 g2flash/g2flash.py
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
# 2.3.0.24 원본을 이미 보유했다면 data/stock.bin에 놓고 다운로드 생략
curl -fL https://cdn.evenreal.co/firmware/1dbdf37b03a1169c384945e94d671371.bin -o data/stock.bin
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
- [시험본 전체 SHA-256](patches/sha256.json) · [검증 도구](g2lab/) · [테스트](tests/)
- 자료 출처: [g2flash](https://github.com/jimrandomh/g2flash), [NationalChip SDK](https://github.com/NationalChip/lvp_kws), [Grus C-model](https://github.com/NationalChip/gxDNN), [Even Hub](https://github.com/even-realities), [커뮤니티 복구 도구와 제한](https://github.com/AM-Guru/evenRealities-webflasher). 케이스 복구 지원은 안경 본체의 복구 보장이 아니다.
