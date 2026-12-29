# 순정 펌웨어가 바뀌었을 때

[연구 안내](GUIDE.md) · [기기 연결 전 점검](INSTALL.md) · [순정 목록](firmware/index.json)

**기존 ZIP을 새 버전에 올리지 않는다.** 새 순정본에서 다시 시작한다. 모델이 같으면 학습 결과를 재사용할 수 있지만, 코덱 CPU·본체·업데이트 동작까지 같다는 뜻은 아니다. 공식 업데이트 후 패치가 남는지, 다시 적용되는지도 자동으로 판단하지 않는다.

## 1. 어디서 시작할까?

|상황|판단과 다음 행동|
|---|---|
|목록에 있고 전체 SHA-256도 같다|등록된 순정본으로 4절의 키트 생성. 기기 버전은 별도 확인한다.|
|표시 버전만 같고 해시가 다르다|중단. 재배포·다른 기종·손상 여부부터 조사한다. 버전 하나에 여러 해시를 등록할 수 없다.|
|새 버전, 순정 코덱 전체 해시는 기존과 같다|모델은 동일하다. 본체 쪽 이벤트 처리, 구성품 목록과 설치 정책은 별도로 비교한다.|
|코덱이 달라졌지만 모델 검사가 통과한다|주소 이동만일 수도 있고 CPU 코드가 바뀌었을 수도 있다. 2~4절을 거쳐 새 코덱 배치를 평가한다.|
|CRC 오류, 코덱 누락·중복, 모델 불일치|중단. 출처와 파일 형식을 재확인한다. 구조가 바뀌었다면 새 분석·검증이 필요하다.|
|이미 수정된 이미지 또는 FWPK만 있다|원본 전체 OTA를 확보한다. 차분을 중첩하지 않는다. FWPK 단독 검사는 가능해도 전체 키트의 근거는 아니다.|

## 2. 원본을 보존하고 읽기 전용으로 검사

저장소 루트, Python 3.12, `-O` 및 `PYTHONOPTIMIZE` 없이 실행한다. 아래 예시는 기존 표본으로 연습한다. 신규 조사에서는 `src`를 별도 보관한 순정 전체 파일로 바꾼다.

```sh
src=firmware/2.3.0.24.bin
python3 -m g2lab.portable "$src"
python3 - "$src" <<'PY'
import sys
from pathlib import Path
from hashlib import sha256
from g2lab import portable as p
from build_mix45 import build
raw = Path(sys.argv[1]).read_bytes()
assert raw.startswith(b'EVENOTA\0') and p.process(raw, p.process(raw)) == raw
codec = p.evenota.extract(raw, p.KEY)
c, weights = p.locate(codec)
assert build(raw) == build(codec)
print('sha256', sha256(raw).hexdigest(), 'codec', sha256(codec).hexdigest())
print('fwpk', hex(c.version), 'anchor', weights - p.CMD)
PY
```

기준 예시: `fwpk 0x203 anchor 63492` (`0xf804`)이며 코덱 해시는 `b06dfef7…`로 시작한다. 명령 위치는 **FWPK 안의 type 2 섹션 시작 기준**이다. 전체 파일 기준 위치와 혼용하지 않는다.

[탐색기](g2lab/portable.py)는 명령 서명이 정확히 한 곳인지, 명령 9,164 B와 가중치 120,800 B의 합계 129,964 B 해시가 맞는지 확인한다. 주소만 같거나 버전 숫자가 더 크다고 통과하지 않는다. `--head`는 766 B 연구용 분류층 전용이며 12,080 B `mix45.raw`를 받지 않는다. 모델이 다르면 해시 상수만 교체하지 말고 입력·상태·출력, 계수 배치와 희소 마스크, 양자화, 디코더를 다시 분석한다.

## 3. 신규 표본을 수동 등록하는 유지보수 절차

1. G2용인지 확인하고 제조사 배포 URL, 버전 근거, 취득일, 크기, 독립적으로 확인 가능한 원본 해시와 출처를 조사 기록에 남긴다. 직접 계산한 해시와 CRC만으로 제조사 배포 사실을 입증할 수 없다. 계정 토큰·기기 식별자는 공개하지 않는다.
2. 예전 URL 단서는 [openCFW](https://github.com/kalanihelekunihi/evenRealities-openCFW/tree/HEAD/g2/blobs/official)와 [even-g2-thai](https://github.com/rayriffy/even-g2-thai/tree/HEAD/docs/rebases)에서 찾았다. [releases26.py](releases26.py)는 고정 목록 대상이고 `data/` 캐시를 우선 사용한다. `data/results.json`은 조사 결과이지 자동 등록 파일이 아니다.
3. 별도 작업 브랜치에서 `firmware/<버전>.bin`으로 **순정만** 보존한다. 같은 이름을 덮어쓰지 않는다. `.bin`은 Git 기본 제외 대상이다. 공유 권한을 확인하기 전에는 강제 추가하지 않는다.
4. [index.json](firmware/index.json)에 아래 한 객체를 버전 중복 없이 추가한다. 숫자 단위로 버전을 비교하고 기존 배열 순서를 보존한다. `known`은 구조 검사 결과이지 설치 승인 표시가 아니다.

|필드|기록할 값|
|---|---|
|`version`, `url`|전체 G2 버전 문자열, 해당 순정 OTA의 공개 원본 URL|
|`sha256`, `codec`|2절에서 출력한 OTA 전체 및 추출 FWPK 각각의 소문자 SHA-256 전체 문자열|
|`fwpk`, `anchor`|FWPK 버전의 `0x` 문자열, 명령 위치의 십진 정수(따옴표 없음)|
|`known`|기존 순정 모델 확인과 무손실 복원·교체 검증에 성공했을 때만 `true`|

**주의:** [키트 빌더](prepare_ota.py)는 버전을 키로 사전을 만들므로 중복 시 마지막 항목이 앞 항목을 가린다. 원본 대조에 쓰는 것은 `sha256`이며 `known: false`는 차단 장치가 아니다. 실패한 표본은 목록 밖에 둔다.

## 4. 회귀 검사와 키트 생성

현재 기준 22개 배포본, 코덱 7종, 모델 주소 6곳이다. 등록 시 [테스트](tests/test_mix45.py), [바이트 감사](check31.py), [NPU](releases46.py), [디코더](decoder47.py), [타이밍](timing51.py)의 고정 개수·출력 문구와 배치별 가정을 검토한다. [초기 버전 검사](early48.py)는 앞 5개를 선택한다. 개수 검사를 삭제하지 말고 해시별 분류와 새 배치의 검증 근거를 먼저 남긴다.

아래 `restore.py`는 새 버전이 아니라 **기존 대조군**을 준비한다. 새 작업 폴더라면 먼저 `mkdir -p data`와 `cp -n firmware/2.3.0.24.bin data/stock.bin`을 실행한다.

```sh
python3 restore.py
python3 -m unittest discover -s tests
python3 -c 'from check31 import audit; audit("mix45", "245834c8ab9768d44a1fcc73509756c10b72e3b6ac245b0001bbb6069031976f", early=True)'
```

[재현 환경](README.md)을 갖추고 `python3 releases46.py`, `python3 decoder47.py`, `python3 timing51.py`로 새 배치가 실제로 시험되었는지 확인한다. [통합 시험](ROUND63.md)은 2.3.0.24의 대조군이다. 이 시험만 재실행해서 신규 버전의 알림 경로까지 검증했다고 표시하지 않는다.

[INSTALL.md](INSTALL.md)의 고정 커밋으로 `g2flash/`를 준비한다. 아래 `v`는 검증을 마친 등록 버전으로 바꾼다. 출력 ZIP이 이미 있으면 새 디렉터리를 사용한다.

```sh
v=2.3.0.24
out=$(mktemp -d)
python3 prepare_ota.py "$v" g2flash/g2flash.py --dir "$out" &&
python3 -m zipfile -e "$out/G2-goraeya-$v-lab.zip" "$out/check" &&
python3 "$out/check/preflight.py" "$v"
```

플래셔 파일 해시가 다르거나 패키지 검사가 실패하면 중단한다. 순정과 변경본에서 구성품 이름이 같고 `firmware/codec.bin`만 달라야 한다. 순정 코덱을 다시 넣어 전체 OTA가 바이트 단위로 복원돼야 한다. 이 검사는 파일 대상이며 `restore.py` 역시 기기로 복구하는 명령이 아니다.

## 5. 실물 검증 기록표 — 아직 통과하지 않은 항목

- [ ] **쓰기 전:** 양쪽 기종·버전, 순정 부팅·호출·배터리 기준치, 제조사 지원과 실패 시 복구 수단 확인. 확인되지 않으면 [읽기 전용 점검](INSTALL.md)에서 멈춘다. `preflight.py`는 기기 버전을 읽지 않는다.
- [ ] **적용 증거:** BLE 전송 응답, 재부팅, 실제 코덱 업데이트 완료를 구분한다. 모델만 바꾸므로 버전이 같아 교체를 건너뛸 수 있다. [Apollo 검사 모델](g2lab/apollo_pkg.py)은 로그 기반 추정이지 UART DFU 검증이 아니다.
- [ ] **음성:** 동일 조건의 순정 대조군과 실제 화자별로 ‘고래야’ 단독 → 듣기 표시 → 질문을 기록한다. 기존 두 호출어·유사음·일상 문장을 분리하고 누락, 지연, 중복, 장시간 대화의 시간당 오호출을 측정한다.
- [ ] **회귀:** 좌우 재연결, 절전·복귀, 충전, 화면·터치·마이크·기타 순정 기능, 같은 시간·환경의 전력 차이를 확인한다. 호출 이벤트 성공과 별도 AI 연결은 구별한다.
- [ ] **복구:** 같은 순정 패키지로 실제 동작까지 돌아오는지 별도 증거를 남긴다. `STOCK`은 개인 기기 백업이 아니다. 전체 OTA 전송에는 부트로더와 본체도 포함되며, 부팅 불능 시 BLE 재설치·케이스 복구·자동 롤백이 가능하다고 가정하지 않는다.
