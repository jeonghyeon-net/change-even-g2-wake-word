# G2 벽돌 분석 — 공개 사례, 코드 위험, 2.5.1.12 환경의 한계

기준일: 2026-12-31 (KST). 공개 GitHub 이슈·문서·소스와 저장소의 오프라인 분석을 구분해 정리했다. 이 문서는 설치 허가가 아니며, 실기 펌웨어 쓰기는 [안전 런북](SAFETY_RUNBOOK.md)의 명시적 위험 수용 전까지 하지 않는다.

## 결론

1. **검증된 `Faceclaw`/`Glassly` 계열이나 순정 OTA만으로 영구 벽돌이 났다는 일반 사용자 보고는 확인하지 못했다.** 반대로 “보고가 없다”가 안전을 뜻하지는 않는다.
2. 복구되지 않은 대표 사례는 세 갈래다.
   - **`evenRealities-openCFW` 개발용 페어**: **stock bootloader를 그대로 둔 main-only 커스텀 이미지**를 양쪽 렌즈에 전송한 뒤 둘 다 앱이 부팅하지 못했다. 전송은 6/6·0 resend로 깨끗했고, 밀봉된 temple이라 SWD도 불가능해 복구되지 않았다.
   - **`g2-bootloader-patch` 이슈 #1·#2**: 패치한 bootloader + 커스텀/시험 이미지 뒤 왼쪽 렌즈가 응답하지 않게 됐다. 두 번째 사례는 NOR/littlefs 지연 패치 이후에도 발생했다.
   - **`SybilSight-webflasher` 원래 페어**: 중단된 업데이트 뒤 오른쪽 렌즈가 BLE/case 질의에 조용해졌고, 23가지 복구 시도에도 firmware byte 전송 단계에 이르지 못했다.
   기기가 무응답이 된 사실은 공개되어 있지만, **정확한 원인은 사례별로 아직 확정되지 않았다.**
3. 코드 수준에서 확인되는 대표 위험은 네 가지다.
   - 메인 앱 프리앰블의 목적지·길이를 부트로더가 경계 검사 없이 받아들이는 **MRAM 범위 초과** 위험
   - 6개 구성 요소 OTA가 **부트로더까지 다시 쓰는** 위험과, 그 복사 중 전원이 끊길 때의 **복구 불가** 위험
   - 메인 앱이 죽으면 BLE/Case-USB OTA를 받을 앱이 없어 **stock 도구로 되살릴 수 없는** 구조
   - OTA flag(`0x55555555`)가 설정되기 전에는 bootloader가 매 부팅마다 손상된 앱으로 넘어가며, boot count 기반 자동 롤백이 없다는 점
4. 현재 보유 기기(양쪽 **2.5.1.12**, 케이스 **1.2.57**)에는 **검증된 사망 렌즈 복구 경로가 없다.** 케이스 USB는 살아 있는 렌즈의 메인 앱 재설치까지만 검증되어 있다. 2.5.1.12 자체의 벽돌 보고는 확인되지 않았지만, “2.5.1.12에서 안전하다”는 뜻은 아니다.
5. 이 저장소의 2.5.1.12 LAB 키트는 기존 산출물과 버전 증가 오프라인 후보 모두 **설치 불가(NO-GO)** 상태다.
   - 6개 전체 OTA라 부트로더·메인 앱도 전송 대상이다.
   - 기존 LAB은 코덱 패키지 버전이 순정과 같은 `0.0.2.6`이라 Apollo의 버전 검사에서 **코덱 DFU가 건너뛰어질 수 있다**.
   - 버전 증가 후보는 `0.0.2.7`로 헤더·배너·CRC를 일관되게 맞췄지만, 6개 전체 OTA가 부트로더를 포함하고 실기 DFU 검증이 없다.
   - 이 이미지의 2.5.1.12 실기 부팅·코덱 적용·복구는 검증되지 않았다.

## 1. 부팅 사슬과 복구 가능성

```text
Apollo ROM
  → Apollo SBL (Secure Boot Loader)
  → Even bootloader
  → 메인 애플리케이션
```

- Apollo SBL은 칩에 설정된 옵션에 따라 UART 디버그/펌웨어 갱신 접근과 OEM 검증을 결정한다. 공개 분석에 따르면 Even은 pogo 핀의 UART2를 사용자 복구용으로 열어 두지 않았다.
- Even bootloader는 NOR 파일시스템에 저장된 **대기 중인 업데이트**를 MRAM에 복사한다. 하지만 사용자 입력을 받아 새 이미지를 받는 기능은 없다.
- **메인 애플리케이션**이 BLE/UART2로 새 펌웨어를 받고, bootloader가 그것을 복사한다. 따라서 메인 앱이 실행되지 않으면 stock BLE·Case-USB 경로로는 새 이미지를 넣을 수 없다.
- Case-USB WebFlasher는 **살아 있는(running) 렌즈**에 case를 USB-to-UART 브리지로 연결해 메인 앱을 다시 쓰는 경로다. 프로젝트 스스로 “dead-temple recovery가 아니다”라고 명시한다.
- `g2-bootloader-patch`는 bootloader에 UART2 RAM 로더를 추가해 이 구조를 우회하려는 시도다. 다만 **부트로더 자체를 쓰는 행위**가 가장 위험하고, 대상은 stock **2.3.2.14** bootloader다. 전체 애플리케이션 교체는 하드웨어 검증되지 않았다.

## 2. 공개 무응답·벽돌 사례

|구분|사례|확인된 사실|원인 판정|
|---|---|---|---|
|가장 구체적인 무응답 사례|`g2-bootloader-patch` 이슈 #1 (2026-11-10)|패치 부트로더 사용 후 왼쪽 렌즈가 case reset 뒤 HELO에 응답하지 않음. 오른쪽은 정상, 왼쪽 배터리 3.6V, 재전원도 실패.|유지관리자가 littlefs `/boot_count`/NOR 손상과 fault-handler spin 가능성을 제기. **가설이며 원인 확정 아님.** 이후 보호 패치 언급.|
|가장 구체적인 무응답 사례|`g2-bootloader-patch` 이슈 #2 (2026-12-05)|또 다른 왼쪽 렌즈가 HELO에 응답하지 않음. 오른쪽은 같은 케이스/릴레이에서 정상.|원인 미확정. **NOR/littlefs 초기화를 UART2 복구 프로브 뒤로 미룬 빌드에서도 발생**해 `/boot_count` 가설만으로 설명되지 않음.|
|stock bootloader에서도 발생한 app-dead 벽돌|`evenRealities-openCFW` 개발용 페어 (2026-10-31·11-01)|stock 2.2.6.10에서 main-only 커스텀 이미지를 양쪽에 BLE 전송. 6/6·0 resend로 끝났지만 둘 다 advertising·case 응답·battery telemetry가 사라짐. 왼쪽은 stock 상태였고 오른쪽 먼저, 다음 날 왼쪽도 동일.|**원인 미확정.** stock bootloader는 남아 있었으나 메인 앱이 죽어 OTA를 받을 주체가 없었고, 밀봉된 temple이라 SWD 불가. 복구되지 않음.|
|중단된 업데이트 뒤 무응답|`SybilSight-webflasher` 원래 페어 (감사 2026-10-14)|오른쪽 렌즈가 stock version/status 질의와 BLE advertising에 조용해짐. 왼쪽은 응답. 설치된 bootloader/version은 중단된 업데이트 뒤라 미확정.|23가지 복구 시도에도 유효한 SBL STATUS/펌웨어 바이트 전송 실패. **복구되지 않음, 원인 미확정.**|
|초기 개발자 사례|공개 개발자 언급|Case-USB WebFlasher 공개 이전, 직접 만든 커스텀 펌웨어로 벽돌된 사례가 있었다는 언급.|복구 결과와 원인은 공개 정보만으로 확정하지 못함.|
|신품 불량 가능 사례|`evenRealities-webflasher` 이슈 #1 (2026-11-24)|새로 받은 왼쪽 렌즈가 처음부터 BLE/디스플레이/터치에 모두 무응답. 케이스는 감지하지만 배터리/전압 정보가 없음.|플래시 이력 없는 초기 불량 가능성이 높음. **커스텀 펌웨어 벽돌로 단정하지 않는다.**|
|일시적 렌즈 정지|`g2flash` 이슈 #12 (2026-12-26)|Faceclaw revision 46 패치 셋 + 로컬 수정 앱에서 중첩 애니메이션 중 오른쪽 렌즈가 5/5 응답 정지. 오너가 펌웨어 스택 오버플로로 확인.|revision 47에서 수정했으나 당시 에뮬레이터 검증만 됨. 영구 벽돌과 구분.|
|저장소 소스·정적 분석|WebFlasher 문서, SybilSight/blackwall 분석|`ota/s200_bootloader.bin`은 staged 뒤 MRAM `0x00410000`에 복사된다. 공유 `0x55` ACK가 복사 **이전에** 성공처럼 보일 수 있어, 복사 중 전원 손실/실패가 유일한 Even bootloader를 파괴할 수 있다.|**실제 벽돌 사례로 관측된 것은 아니지만 소스·문서 근거가 있는 메커니즘.** bootloader 재작성 위험의 핵심.|
|순정 업데이트 관련 사용자 보고|웹 조사 사례|업데이트 후 “벽돌됐다”고 표현한 사례가 있었으나 재페어링·초기화·해제로 회복된 경우와, 서비스가 필요했던 광학/디스플레이 문제가 있었음.|순정 OTA 자체의 영구 벽돌로 확정된 사례는 아님.|

### 해석

- 공개 자료에서 **표준 6-component `g2flash`가 영구 벽돌을 일으켰다는 보고**는 확인하지 못했다. 그러나 설치 수가 적고 모든 실패가 공개되는 것도 아니다.
- 반면 **main-only 커스텀 이미지도 메인 앱을 부팅 불가로 만들 수 있다**는 개발용 페어 사례가 있다. “메인 앱만 바꾸면 안전하다”거나 “bootloader가 남아 있으면 복구된다”는 가정은 틀렸다.
- 이슈 #1·#2는 부트로더 자체를 교체·실험한 사례이므로, **우리 2.5.1.12 기기에 그대로 적용할 수 있는 근거가 아니다.**
- 공식 지원 문서에서 공개적으로 확인되는 것은 재시작 제스처, 공장 초기화, 재페어링, 연결 안정화, 지원 문의 수준이다. **사망 렌즈용 공개 DFU/복구 절차는 확인되지 않는다.**
- 보증은 무단 개조·제3자 소프트웨어를 제외한다. 공개 조사에서는 점검 비용(예: USD 80) 언급이 있었고, 커스텀 펌웨어 벽돌에 대한 실제 보증 판정 공개 사례는 확인하지 못했다. 비용·보증 결과를 보장할 수 없다.

## 3. 코드에서 확인되는 위험

### 3.1 메인 앱 MRAM 범위 초과

`g2flash` 소스에서 확인한 상수다.

```text
APP_LOAD_ADDR = 0x00438000
APP_PREAMBLE  = 0x20
OTA_FLAG_ADDR = 0x007FE000
APP_MAX_END   = 0x007F8000
MRAM_END      = 0x00800000
```

- bootloader는 메인 앱 이미지 프리앰블의 **목적지 주소와 길이**를 받아 MRAM에 쓴다. 이 경계를 bootloader가 충분히 검사하지 않는다는 것이 `g2flash` 분석의 핵심 위험이다.
- 앱 끝이 `0x7FE000`을 넘으면 OTA 플래그·NV 영역을 침범할 수 있고, `0x800000`에 이르면 bootloader만 남는 **SWD 복구 전용 상태**가 될 수 있다.
- `g2flash`는 검증 단계에서 `APP_MAX_END = 0x7F8000`을 강제한다. 그러나 이는 **도구의 사전 검사**이지 bootloader 자체의 보호가 아니다.
- 현재 2.5.1.12 LAB의 메인 앱은 순정과 바이트 동일하다. 프로그램 끝은 `0x007E27F4`이며 OTA 플래그까지 **112,652 B**, `g2flash` 안전선까지 **88,076 B** 여유가 있다. 따라서 **이 LAB 자체의 크기 초과 위험은 아니다.**
- 이 항목은 공개 벽돌 사례의 원인으로 확정된 것이 아니라 **코드 수준 위험**이다.

### 3.2 부트로더 재작성과 전원 손실

- `g2flash`는 6개 구성 요소를 모두 스트리밍한다. `firmware/codec.bin`만 바뀌어도 `ota/s200_bootloader.bin`과 `ota/s200_firmware_ota.bin`이 전송 목록에 포함된다. 기본 `g2flash`에는 구성 요소 선택 옵션이 없다.
- WebFlasher 문서는 `0x55` 응답이 먼저 성공처럼 보여도, bootloader가 나중에 staged image를 복사하는 중 전원이 끊기면 **유일한 Even bootloader를 잃을 수 있다**고 경고한다.
- bootloader가 정상적으로 교체되더라도 부팅 실패 시 복구 수단이 없으므로, “부트로더가 순정과 같다”는 사실이 재작성 위험을 없애지 않는다.
- `g2-bootloader-patch`는 이 위험을 없애는 도구가 아니라, **부트로더를 한 번 더 교체해** UART2 RAM 로더를 얻는 도구다. 부트로더 쓰기 자체가 “MAY IRREPARABLY BRICK YOUR GLASSES”라고 명시되어 있다.

### 3.3 메인 앱이 죽으면 stock 경로가 닫힌다

- OTA를 받는 주체가 메인 앱이다. 메인 앱이 부팅하지 못하면 BLE OTA도 Case-USB 브리지도 새 이미지를 받을 주체가 없다.
- G2 Apollo510B는 단일 in-place 애플리케이션으로 알려져 있으며, 공개 분석에서 A/B 슬롯이나 last-known-good 롤백은 발견되지 않았다.
- 따라서 “전송 중 오류”보다 “메인 앱이 부팅 불가 상태가 되는 것”이 훨씬 치명적이다. `g2flash` README도 “if you make the glasses crash on boot, they won’t be able to accept an OTA update”라고 경고한다.
- bootloader는 pending-OTA flag(`0x007FE000`)가 `0x55555555`일 때만 staged 이미지를 설치한다. 앱이 이미지 수신을 끝내기 전에 멈추면 flag가 설정되지 않고, bootloader는 부팅 횟수 증가만 할 뿐 자동 롤백하지 않는다. `evenRealities-openCFW`의 양쪽 렌즈 사례가 이 상태에 해당한다.

### 3.4 같은 코덱 버전은 조용히 건너뛰어질 수 있다

- Apollo 메인 앱의 코덱 DFU 로그 문자열을 모델링한 `g2lab.apollo_pkg.decide_upgrade()`는 패키지 버전과 현재 코덱 버전이 같으면 다음과 같이 판정한다.
  - `Codec version is same as package version, no upgrade needed`
- 현재 LAB 코덱과 순정 코덱은 **둘 다 `0.0.2.6`**이다. FWPK 헤더와 두 개의 배너 문자열도 각각 일치한다.
- 따라서 LAB의 6개 OTA를 전송해도 `/firmware/codec.bin`만 갱신되고 실제 코덱은 기존 것을 계속 실행할 가능성이 높다. **전송 성공은 적용 성공이 아니다.**
- 이는 벽돌은 아니지만 **조용한 실패**다. `INSTALL.md`와 `verify_kit.py`가 이 상태를 NO-GO 사유로 표시한다.
- 버전을 올려 DFU를 유도하려면 FWPK 헤더와 payload 내 배너를 **함께** 바꿔야 한다. 헤더만 올리면 코덱이 계속 옛 버전을 보고해 매 부팅 재플래시 루프 위험이 생긴다. 오프라인 후보는 `0.0.2.7`로 헤더·두 배너·CRC를 일관되게 맞춰 별도 이름으로 만들었지만, 실기 DFU 성공은 여전히 검증되지 않았고 실기 전송은 하지 않는다.

### 3.5 좌우 비대칭과 전송 실패

- `g2-thai` 2.5.1.12 Case-USB 기록: 오른쪽은 동일 메인 이미지 전송/FINISH 성공, 왼쪽은 바이트 수락 후 `0x55/status 1` FINISH 거부가 반복됨. 원인은 미확정이고 기기 자체는 2.5.1.12로 응답했다.
- `SybilSight`의 이전 실기 기록에서도 왼쪽 렌즈 실패·재시도 거부가 반복됐다.
- 이는 “왼쪽이 원래 불량”이라는 뜻이 아니며, 좌우에 동일한 성공을 가정할 수 없다는 뜻이다. 전송 실패 자체가 영구 벽돌은 아니지만, 실패 후 재시도·복구 절차가 검증되어 있지 않다.

### 3.6 80블록 한도는 모델 상수이고 실기 게이트가 아니다

- `fwpk.CHIP_FLASH_LIMIT`는 `80 × 4096 = 327,680` B이고, `apollo_pkg.load_package()`는 섹션 CRC 검사를 통과한 뒤 **패키지 전체 길이(`len(raw)`)가 이 값을 넘으면** `[codec.dfu]flash image size err !`로 `ok=False`를 돌려준다. 버전 비교(`decide_upgrade`)보다 **먼저** 끝난다.
- 그러나 이 상수는 펌웨어 역어셈블로 확인한 값이 아니라 **주석의 서술(“described as an 80-block codec component”)에서 추론한 값**이다. 같은 리터럴을 모델링한 곳은 `g2lab/apollo_pkg.py` 하나뿐이고, 실기 비교 상수를 교차검증한 자료는 없다. 더구나 `fwpk.py`가 같은 docstring에서 인용한 Apollo 로그는 이미지를 **섹션 단위**로 읽는다(`[codec.dfu]Found Boot firmware: size=%d …`, `Found FW firmware: …`). 전체 길이로 재는 이 검사는 비교 대상이 틀린 모델링이다.
- 등록 22종을 다시 재 보면 한도를 넘는 **섹션은 하나도 없다.** `boot`는 전 버전 38,236 B 고정, `fw`는 최대 291,600 B(`2.5.0.14`·`2.5.1.12`)다. 전체 길이로 초과하는 것은 4종(`2.4.0.24` 329,092 / `2.4.1.4` 329,348 / `2.5.0.14`·`2.5.1.12` 329,884)뿐인데, 앞의 셋은 필드에서 정상 동작이 확인된 공식 릴리스다. 따라서 이전 판의 “순정 재전송과 패치본 전송이 똑같이 막힌다”는 서술은 **철회한다.**
- 실제 게이트는 버전이다. `decide_upgrade(package, current)`는 두 값이 같을 때만 `False`이므로 `decide_upgrade(0x206, 0) == True`다. 기기가 `0.0.2.6`이 아니라 `0.0.0.0`을 보고하는 한 **순정 `2.5.1.12`도 DFU를 시도한다.** 같은 버전(`0x206`, `0x206`)일 때만 건너뛴다.
- 반대로 `prepare_ota.py --bump-codec-version`으로 만든 `0.0.2.7`본은 코덱 패키지 안에 **불일치를 만든다.** 순정 릴리스 4종 모두 FWPK 헤더 버전과 `fw` 페이로드 `+0x8`의 u32가 일치하는데(`0x203`/`0x204`/`0x206`/`0x206`), `version.set_version()`은 배너 문자열과 헤더 u32·섹션 CRC만 다시 만들고 이 필드는 두지 않는다. 그래서 범프본은 헤더 `0x207`·페이로드 `0x206`이고, 순정과 다른 바이트는 7개(`0x4`, `0x2c–0x2f`, `0x12dfa`, `0x45616`)다. `version.check_consistency()`는 이 필드를 검사하지 않아 `mismatched=[]`로 통과시킨다.
- 코덱이 그 필드를 스스로 검사하는지는 확정하지 못했다. 확정된 것은 `0.0.2.6` → `0.0.0.0` 전환이 **순정과 7 B 다른 이미지 전송 직후**에 일어났다는 사실뿐이므로, DFU 실패·조회 실패·미적용 중 어느 것도 아직 배제하지 못한다.
- [`verify_kit.py`](verify_kit.py)는 `decide_upgrade`만 쓰고 `load_package`를 호출하지 않는다. 따라서 2.5.1.12 키트의 오프라인 검증은 **버전 게이트만** 보고 이 크기 검사는 하지 않았다.

## 4. 우리 2.5.1.12 기기의 복구 능력표

|경로|메인 앱 생존 시|메인 앱 사망 시|코덱 기록|2.5.1.12 실기 근거|
|---|---|---|---|---|
|공식 앱의 순정 OTA|가능성 있음(앱이 부팅·업데이트를 수락할 때)|불가|공식 배포본에 포함된 경우에만, 현재 LAB 아님|2.5.1.12 순정 배포본은 존재. 동일 버전 재설치 가능성은 미검증|
|Case-USB WebFlasher Restore|가능(살아 있는 렌즈)|불가|불가(Apollo 메인만 기록)|`g2-thai` 고정 2.5.1.12 순정 자산으로 오프라인 검증 가능. 전면 실기 복구 보장 아님|
|Case-USB WebFlasher로 LAB 전송|불가(도구가 코덱·부트로더 컴포넌트 거부)|불가|불가|없음. 메인-only 경로|
|BLE `g2flash` 6-component OTA|실행 가능하나 미검증|불가|가능하나 같은 버전은 생략 가능|2.5.1.12에서 ‘고래야’ LAB 설치 보고 없음|
|`g2-bootloader-patch` UART2 RAM 로더|부트로더가 패치되어 있어야 함|패치 부트로더가 살아 있을 때만 진단 가능|해당 없음|대상은 bootloader 2.3.2.14. **2.5.1.12 적용 근거 없음**, 브릭 보고 있음|
|SWD/JTAG|해당 없음|기기에 따라 가능성|복구 경로 아님|공개 사용자 절차 없음. 케이스를 열어야 하며 보증 문제|

### 복구 불가 영역

- Apollo MRAM의 현재 설치 이미지·부트로더·키·보정값 전체를 사용자가 읽어서 보관하는 공개 경로는 확인되지 않았다.
- Case-USB WebFlasher의 결합 백업은 **읽기 전용이 아니다.** STM32 ROM 로더에 들어가기 위해 케이스를 리셋하며, 케이스 플래시 512 KiB와 옵션 바이트, 안경의 신원 스냅샷, 고정된 공식 복구 이미지를 저장한다. **설치된 Apollo MRAM/부트로더/키/보정의 전체 덤프가 아니다.** 명시적 위험 수용 없이 이 백업부터 실행하지 않는다.
- 따라서 현재 상태에서 “벽돌 시 완전 복구”를 보장하는 방법은 없다.

## 5. 이 저장소의 2.5.1.12 LAB 산출물

### 5.1 기존 LAB (코덱 버전 동일)

|항목|2.5.1.12 LAB|판단|
|---|---|---|
|순정 출발본|SHA-256 `1d839251…ba5ce`, `firmware/index.json` 고정|통과|
|LAB SHA-256|`bbdecb9a…785b07`|기록용|
|구성 요소|6개, 변경은 `firmware/codec.bin`만|코덱 외 차이 없음|
|부트로더·메인 앱|순정과 바이트 동일|차이는 없지만 **전송 목록에는 포함**|
|코덱 패키지 버전|순정과 같은 `0.0.2.6`|**DFU 생략 가능 → NO-GO**|
|메인 앱 MRAM 여유|OTA 플래그까지 112,652 B, 안전선까지 88,076 B|크기 위험 없음|
|2.5.1.12 실기 검증|없음|NO-GO|
|검증 명령|`python3 verify_kit.py <키트> 2.5.1.12 --ready`|현재 종료 코드 2|

### 5.2 버전 증가 오프라인 후보 (실기 미검증)

|항목|2.5.1.12 LAB vbump|판단|
|---|---|---|
|순정 출발본|SHA-256 `1d839251…ba5ce`, `firmware/index.json` 고정|통과|
|LAB SHA-256|`8f5bb167…a6015`|기록용|
|구성 요소|6개, 변경은 `firmware/codec.bin`만|코덱 외 차이 없음|
|부트로더·메인 앱|순정과 바이트 동일|차이는 없지만 **전송 목록에는 포함**|
|코덱 패키지 버전|`0.0.2.6 → 0.0.2.7`, 헤더·두 배너 일치|오프라인 버전 게이트 통과, 실기 DFU 미검증|
|메인 앱 MRAM 여유|OTA 플래그까지 112,652 B, 안전선까지 88,076 B|크기 위험 없음|
|2.5.1.12 실기 검증|없음|NO-GO|
|검증 명령|`python3 verify_kit.py <vbump 키트> 2.5.1.12 --ready`|차단 사유 3개, 종료 코드 2|

전체 절차와 중단 기준은 [안전 런북](SAFETY_RUNBOOK.md)에 있다.

## 6. 남은 질문

- **코덱-only EVENOTA가 stock에 수락되는가?** `g2flash` 이슈 #3은 2.2.7.14에서 **메인-only** 컨테이너가 수락된 사례만 보여 준다. 코덱-only 수락·재부팅·버전 확인 의미는 실기 검증되지 않았다.
- **버전을 올린 LAB 코덱(`0.0.2.7`)이 2.5.1.12 Apollo에서 실제 DFU를 완료하는가?** 오프라인 후보와 모델은 “시도할 것”까지만 보여 주며 실기 성공은 검증되지 않았다.
- **2.5.1.12 bootloader 대상 UART2 RAM 로더 복구 경로가 가능한가?** 공개 근거는 2.3.2.14뿐이고, 부트로더 교체 자체가 고위험이다.
- **사망 렌즈를 되살리는 공개 절차가 있는가?** 현재 확인된 바 없다. stock bootloader가 남은 main-only brick(openCFW)조차 복구되지 않았다.

## 7. 자료

- [g2flash](https://github.com/jimrandomh/g2flash) · [이슈 #3](https://github.com/jimrandomh/g2flash/issues/3) · [이슈 #12](https://github.com/jimrandomh/g2flash/issues/12)
- [Faceclaw](https://github.com/jimrandomh/faceclaw) · [이슈 #56](https://github.com/jimrandomh/faceclaw/issues/56)
- [g2-bootloader-patch README](https://github.com/drdaeman/g2-bootloader-patch) · [이슈 #1](https://github.com/drdaeman/g2-bootloader-patch/issues/1) · [이슈 #2](https://github.com/drdaeman/g2-bootloader-patch/issues/2)
- [evenRealities-openCFW 실기 시험 계획](https://github.com/kalanihelekunihi/evenRealities-openCFW/blob/main/g2/docs/hardware-test-plan.md) · [boot-hang 진단](https://github.com/kalanihelekunihi/evenRealities-openCFW/blob/main/g2/docs/reference/boot-hang-diagnosis.md)
- [evenRealities-webflasher](https://github.com/AM-Guru/evenRealities-webflasher) · [이슈 #1](https://github.com/AM-Guru/evenRealities-webflasher/issues/1)
- [even-g2-thai 2.5.1.12 리베이스](https://github.com/rayriffy/even-g2-thai/blob/main/docs/rebases/2.5.1.12.md)
- [SybilSight-webflasher](https://github.com/AM-Guru/SybilSight-webflasher) · [유선 복구 목표와 23가지 시도](https://github.com/AM-Guru/SybilSight-webflasher/blob/main/docs/g2-wired-recovery-goal.md)
- 이 저장소의 [실기 확인 기록](DEVICE.md) · [실기 사례 조사](FIELD_RESEARCH.md) · [설치 전 점검](INSTALL.md)
