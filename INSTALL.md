# G2 고래야 — 설치 전 점검 (실험용)

왼쪽 순정 복구 후 **수정본의 코덱만** 전송하고 재시작해 `0.0.2.7`을 확인했다. 아래 초기 실패본과 같은 버전이므로 [실기 기록](DEVICE.md)의 해시로 구분한다. 착용 시험에서 ‘고래야’에 반응하지 않았고 부팅 불능 시 복구는 미검증이다. 이 ZIP은 안경에 보내는 파일이 아니다. 압축을 풀면 LAB은 변경한 전체 OTA, STOCK은 같은 버전의 순정 배포본이다. STOCK은 기기 백업이나 복구 보장이 아니다. 다른 버전으로 내리지 말 것. 이 시험본은 AI 연결을 변경하지 않는다.

> **현재 2.5.1.12 추가 설치는 NO-GO다.** 기존 키트는 코덱 패키지 버전이 순정과 같은 `0.0.2.6`이라 Apollo의 버전 검사가 DFU를 건너뛸 수 있다. 별도 오프라인 후보는 버전을 `0.0.2.7`로 올려 이 문제를 없앴고 오른쪽과 왼쪽 렌즈에 각 1회 전송해 양쪽 모두 BLE·`2.5.1.12`로 복귀했다. 그러나 오른쪽은 코덱이 없는 팔이었고, 왼쪽은 전송 후 코덱 버전이 `0.0.0.0`으로 읽혀 코덱 `0.0.2.7` 적용과 ‘고래야’ 동작을 확인하지 못했다. 기본 6-component OTA가 부트로더까지 다시 쓰고 2.5.1.12 메인 앱 사망 시 stock 복구 경로도 없다. 배경은 [벽돌 분석](BRICK_ANALYSIS.md), 절차와 중단 기준은 [안전 런북](SAFETY_RUNBOOK.md)에 있다. **추가 전송·리셋은 명시적 위험 수용 전에는 하지 않는다.**

## 안경 없이 파일 검사

ZIP에서 압축을 푼 폴더에서 실행한다. 아래 2.3.0.24는 예시이며 다른 키트라면 해당 버전을 넣는다. Python 3.12 기준이다.

```sh
python3 preflight.py 2.3.0.24
```

저장소의 `verify_kit.py`는 키트의 구성 요소·해시·코덱 버전·MRAM 여유를 더 엄격하게 검사한다.

```sh
python3 verify_kit.py /path/to/G2-goraeya-2.5.1.12-vbump-lab 2.5.1.12
python3 verify_kit.py /path/to/G2-goraeya-2.5.1.12-vbump-lab 2.5.1.12 --ready
```

`--ready`는 차단 사유가 하나라도 있으면 종료 코드 2로 끝난다. 2026-12-31 기준 2.5.1.12 버전 증가 후보도 다음 때문에 NO-GO다.

- 6개 OTA에 부트로더 포함, 기본 `g2flash`에는 구성 요소 선택 기능 없음
- 2.5.1.12 사망 렌즈 복구 미검증
- LAB의 2.5.1.12 실기 코덱 적용·호출어 동작 미검증(양쪽 BLE·`2.5.1.12` 복귀는 확인)

기존 `G2-goraeya-2.5.1.12-lab` 키트는 여기에 **코덱 패키지 버전이 순정과 같음(`0.0.2.6`) → DFU 생략 가능** 사유가 하나 더 있다. 버전 증가 후보는 FWPK 헤더와 payload의 두 버전 배너를 함께 `0.0.2.7`로 올리고 CRC를 다시 계산했으며, 기기를 건드리지 않고 오프라인에서만 생성·검증했다.

```sh
# 오프라인 후보를 새 이름으로 생성한다. 기존 ZIP은 덮어쓰지 않는다.
python3 prepare_ota.py 2.5.1.12 /path/to/g2flash.py --dir /path/to/output --bump-codec-version
```

이 명령은 `...-lab-vbump.zip`을 만들 뿐이며 안경·케이스에 연결하지 않는다. 버전을 올렸다는 이유만으로 설치하지 않고, [안전 런북](SAFETY_RUNBOOK.md)의 G0~G4와 명시적 위험 수용을 다시 통과해야 한다.

## 안경이 있을 때 연결 확인 (펌웨어 쓰기 없음)

공식 앱에서 양쪽 펌웨어 버전을 먼저 확인한다. 양쪽 모두 키트와 동일한지 확인할 수 없으면 중단한다. 휴대폰 블루투스를 끄고 안경을 켠다. 아래는 macOS/Linux 기준이며 스캔에 나온 실제 주소 또는 UUID를 왼쪽부터 입력한다. 주변 다른 안경의 주소를 섞지 않는다.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install bleak
python preflight.py 2.3.0.24 --scan
python preflight.py 2.3.0.24 --check 'LEFT_ADDRESS' 'RIGHT_ADDRESS'
```

점검기는 파일 해시, 광고 이름의 좌우 표시, BLE 서비스와 특성 UUID를 확인한다. 기기 버전, 동일한 안경 한 쌍인지, 쓰기 권한, 코덱 교체 가능 여부는 판정하지 않는다. 주소를 공개하지 않는다.

## 읽기 전용 버전·케이스 상태 확인 (선택)

`preflight.py`는 기기 버전을 읽지 않으므로, 저장소 루트의 별도 도구로 확인한다. 둘 다 **펌웨어 쓰기, OTA 전송, 안경 리셋을 하지 않는다.** 자세한 실측 결과와 한계는 [실기 확인 기록](DEVICE.md)에 있다.

```sh
# BLE 버전 읽기: 기본으로 오른쪽/마스터 안경을 고른다. 주소는 출력하지 않는다.
python -m pip install bleak
python read_device_version.py --scan-only
python read_device_version.py

# 케이스 USB 콘솔의 버전(DEA0)·거치/전원 상태(DEA3) 읽기
python -m pip install pyserial
python read_case_status.py --port /dev/cu.usbserial-XXXX
```

`read_device_version.py`는 연결 핸드셰이크와 설정 상태 요청만 보낸다. `read_case_status.py`는 `DEA0`/`DEA3`만 읽고 `DEB0`이나 쓰기 명령을 보내지 않으며, 콘솔을 열 때 케이스만 재시작될 수 있다. 키트 ZIP에는 이 두 도구가 포함되지 않는다.

## 전송 도구 준비

```sh
git clone https://github.com/jimrandomh/g2flash.git
git -C g2flash checkout --detach f37010b17ead24313626aab8882b4152d52bfd3c
python g2flash/g2flash.py --help
```

`build_cfw.sh`는 다른 프로젝트의 펌웨어를 생성하므로 사용하지 않는다. 별도 파일을 만들 필요 없이 ZIP의 LAB 파일이 `-f`용 전체 EVENOTA이다. 연결만 확인하려면 아래 예시에서 주소를 바꾼다. **마지막 옵션을 빼면 실제 전체 펌웨어 전송 모드**다. 기본값은 양쪽이며 부트로더와 메인 앱도 전송 대상이다. 점검 시에도 도구가 보증 관련 확인을 요구할 수 있다. 이 예시는 **연결 확인 전용**이며, 실제 전송은 [안전 런북](SAFETY_RUNBOOK.md)의 게이트와 명시적 위험 수용을 통과한 뒤에만 별도로 검토한다.

```sh
python g2flash/g2flash.py -c 'g2://local?left=LEFT_ADDRESS&right=RIGHT_ADDRESS' -f LAB-goraeya-2.3.0.24.bin --stop-before heartbeat
```

**현재 권장 중단점은 연결 확인까지다.** 기존 키트는 코덱 버전이 순정과 같아 실제 교체를 건너뛸 수 있고, 버전 증가 후보도 실기 DFU 성공은 검증되지 않았다. 정상 전송 응답만으로 적용을 판단하지 않는다. 실물 복구 경로가 확인되기 전에는 실제 쓰기를 권하지 않는다. 커스텀 업데이트는 보증 상실과 부팅 불능 위험이 있다. **main-only 이미지도 메인 앱을 부팅 불가로 만들 수 있다**는 공개 사례가 있으므로, “부트로더를 안 건드리면 안전하다”고 가정하지 않는다.
