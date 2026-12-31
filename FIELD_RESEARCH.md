# G2 커스텀 펌웨어 실기 설치 사례 조사

조사 기준일: 2026-12-30 ~ 2026-12-31 (KST). 공개 접근 가능한 GitHub 소스·이슈·문서·릴리스·웹 검색 결과를 정리했다. 실기 사례는 **G2 안경 본체에 커스텀 펌웨어/부트로더를 설치·사용·복구한 기록**을 기준으로 분류했고, 휴대폰 앱 패치·에뮬레이터·외부 하드웨어·G1 프로젝트는 제외했다.

## 요약

- **이 저장소의 ‘고래야’ OTA를 실물 안경에 설치해 호출어가 바뀌었다는 공개 기록은 찾지 못했다.** 이 저장소의 비공개 실기 기록에서는 오른쪽과 왼쪽 렌즈에 각 1회 전송해 양쪽 BLE·`2.5.1.12` 복귀는 확인했으나, 오른쪽은 코덱이 없는 팔이었고 왼쪽은 전송 후 코덱 버전이 `0.0.0.0`으로 읽혀 코덱 적용과 호출어 변경이 확인되지 않았다.
- 다른 G2 커스텀 펌웨어에는 **실기 설치·일상 사용 사례가 여러 개** 있다. 대표적으로 `g2flash`/`Faceclaw` 계열, `SybilSight`의 이전 reviewed CFW, `g2-thai`의 2.5.1.12 오른쪽 전송, `damage-wm` 작성자의 양쪽 렌즈 일상 사용이 확인된다.
- 다만 **2.5.1.12 양쪽 안경에 대한 검증된 커스텀 펌웨어 설치 경로는 아직 확인되지 않았다.**
  - `Faceclaw`는 stock 2.4.1.4까지를 validated로 두고, 2.5.1.12는 `newer-stock-unvalidated`로 분류한다.
  - `SybilSight`의 현재 230.87은 `hardwareValidated: false`다.
  - `g2-thai`만 2.5.1.12 오른쪽 렌즈의 전송/FINISH 성공을 기록했지만, 렌더링·양쪽 설치는 pending이고 direct BLE가 아닌 Case-USB 경로다.
- **복구의 한계**: Case-USB는 살아 있는(running) 안경 렌즈의 재설치/복구에는 쓰이지만, 메인 앱이 죽은 렌즈를 되살리는 도구가 아니다. `g2-bootloader-patch`는 부트로더 수준 경로를 시도했으나 실제 왼쪽 렌즈 무응답(브릭) 보고가 있고, `evenRealities-openCFW`는 **stock bootloader를 그대로 둔 main-only 커스텀 이미지**로 개발용 양쪽 렌즈가 부팅 불가가 된 기록을 남겼다.
- `g2flash`의 wakeword 기능은 기존 “hey Even”을 가로채 휴대폰 쪽 STT/AI 파이프라인으로 보내는 것이며, 호출 문구 자체를 ‘고래야’로 바꾸는 것이 아니다.

## A. 실기 설치·사용이 확인된 사례

|프로젝트|실기에서 확인된 내용|증거|
|---|---|---|
|`g2flash` / `Faceclaw` 계열|양쪽 렌즈 설치, macOS/Android 사례, 2.2.9.22→2.2.6.10 다운그레이드, 실제 일상 사용|아래 상세|
|`SybilSight-webflasher`의 이전 reviewed CFW (2.2.6.10 기반)|오른쪽 렌즈 Case-USB 설치·FINISH·YHM 복원, 왼쪽은 공식 Stock 상태로 종료|README 실험 기록|
|`rayriffy/even-g2-thai`|2.5.1.12 오른쪽 렌즈 전송/FINISH 성공, 이전 2.5.0.14 A1은 안경 트라이얼 기록|`docs/rebases/2.5.1.12.md`, `2.5.0.14.md`|
|`expectbugs/damage-wm` + `damage-cfw`|작성자가 양쪽 렌즈에 설치, 2026-08-30 first light, 다음 날부터 daily use|README Status|
|이 저장소의 ‘고래야’ OTA|**실기 설치 공개 보고 없음**|저장소 README· 릴리스|

### A1. `g2flash` / `Faceclaw`

- **`g2flash` `docs/keyboard.md` — 2026-09-24 첫 물리 설치**: 이미지 SHA-256 `4c7bf9a552df1a42f26b3378425c7c2121ca4058fed7283ec863c3f8d2cd13fe`를 양쪽 렌즈에 설치. 각 렌즈 6개 OTA 구성요소가 status 8(`UPDATING`)까지 진행, zero block resends, transfer error 없음, 왼쪽 305초/오른쪽 309초. 양쪽 재연결·인증 성공. 오른쪽 설정 응답에서 양쪽 base **2.3.0.24**, custom revision **`GLASSLYCFW/39`** 확인. 단, 왼쪽 직접 설정 조회는 설치 전후 모두 타임아웃이라 왼쪽 custom revision은 독립 확인되지 않았고, keyboard pairing·key delivery는 실기 미검증이라고 문서가 한계를 명시한다. <https://github.com/jimrandomh/g2flash/blob/main/docs/keyboard.md>
- **`g2flash` 이슈 #3**: 실기 2.2.7.14에서 macOS로 양쪽 렌즈를 동시에 플래시한 4회 실행이 실패 없이 끝났다. main-component-only 전송도 허용됐고, 6개 전체 플래시 약 17분이 최적화 후 약 5분으로 줄었다. <https://github.com/jimrandomh/g2flash/issues/3>
- **`g2flash` 이슈 #10**: Ubuntu 24.04에서 bootloader OTA ACK 타임아웃·BlueZ `WriteValue ... doesn't exist` 실패가 있었고, 보고자는 이후 macOS에서 성공했다고 코멘트했다. <https://github.com/jimrandomh/g2flash/issues/10>
- **`g2flash` 이슈 #13**: 사용자가 약 한 달간 커스텀 펌웨어를 사용하며 기능을 만들어 왔다고 보고했다. 브릭 우려 때문에 새 펌웨어는 올리지 않았다는 언급도 있다. <https://github.com/jimrandomh/g2flash/issues/13>
- **`Faceclaw` 이슈 #6**: 사용자가 stock 2.2.9.22 기기에 2.2.6.10 기반 CFW를 플래시해 깨끗하게 다운그레이드했다고 확인. 오너는 2.3.2 계열이 MRAM을 거의 소진해 2.3.0 이후로의 리베이스는 계획하지 않는다고 언급했다. <https://github.com/jimrandomh/faceclaw/issues/6>
- **`Faceclaw` 이슈 #56**: stock 2.4.0.24에서의 다운그레이드가 안전하다고 오너가 답했고, 0.8.6에서 경고가 완화됐다. `app/g2/firmware-compat.ts`는 `VALIDATED_STOCK_VERSION = [2, 4, 1, 4]`다. 즉 **실기 검증 범위는 2.4.1.4까지**이고 2.5.1.12는 `newer-stock-unvalidated`다. <https://github.com/jimrandomh/faceclaw/issues/56> · <https://github.com/jimrandomh/faceclaw/blob/main/app/g2/firmware-compat.ts>
- **`Faceclaw` 이슈 #75**: 사용자가 Faceclaw 0.9.1 + firmware revision 41 + Twiddler 4 Bluetooth chording keyboard 조합을 실제로 keyboard bridge에 사용하며 pairing/bond-table `noSpace` 문제를 보고했다. <https://github.com/jimrandomh/faceclaw/issues/75>
- **`Faceclaw` 이슈 #42·#44**: 실기에서 texture memory 부족으로 smaller resolution/재부팅 우회가 있었고(0.8.3에서 수정), fast mode가 휴대폰 연결 우선순위를 덮어써 A2DP 오디오를 굶기는 현상이 보고됐다. <https://github.com/jimrandomh/faceclaw/issues/42> · <https://github.com/jimrandomh/faceclaw/issues/44>
- Faceclaw 릴리스 API 기준 17개 릴리스 자산 다운로드 합계는 621회(조사 시점)였지만, 다운로드는 설치 횟수가 아니다.
- `g2flash` README는 보증 무효·brick 위험을 명시하면서, **OTA 업데이터 호환성은 테스트됐고** 공식 Even 앱의 더 새로운 stock OTA가 CFW를 제거하고 stock으로 되돌린다고 설명한다. 반면 공식 앱과 CFW 조합의 일반 사용은 “in practice, this isn't tested”라고 적혀 있다. <https://github.com/jimrandomh/g2flash>

### A2. `SybilSight-webflasher`의 이전 reviewed CFW

현재 프로젝트의 최신 CFW는 **230.87**(stock 2.3.0.24 기반, `hardwareValidated: false`)이지만, README에는 **2.2.6.10 / hardware 5**로 보고된 기기에서의 Case-USB 실기 기록이 상세히 남아 있다.

- 실험 1~5는 `failed_or_uncertain`; attempt 4는 97,000/3,539,474 bytes 수락 후 무응답, attempt 5는 payload 0이었다.
- **attempt 6, 오른쪽 렌즈**: preflight 2.2.6.10/hw5, 3,539,474 bytes를 3,540 records·zero retries로 모두 수락, `0x55` FINISH ACK, postflight 2.2.6.10/hw5, YHM 10개 register byte-for-byte 복원, Case 1.2.57 복귀. 같은 버전을 보고하므로 해시 출처(hash provenance)가 설치 증거로 요구된다.
- attempt 7 왼쪽: setup status 3으로 전송 전 fail-closed. attempt 8 왼쪽: 2,733,000 bytes 수락 후 `0x54` DATA status 1 거부. attempt 9 왼쪽: 3,539,474 bytes/3,540 records/zero retries/FINISH ACK/postflight 2.2.6.10/hw5/YHM 복원.
- 이후 통합 Chromium 테스트에서는 오른쪽에만 변경된 Apollo main(16,117 byte 차이)을 전송해 **오른쪽 hash-proven reviewed CFW, 왼쪽 공식 Stock** 상태로 끝났다. 왼쪽은 record 2,800에서 reject 후 retry 무응답이었고, 이후 left-only 재시도는 setup status 3으로 fail-closed였다.
- 2026-07-25 롤백 사고에서는 오른쪽에 공식 Stock Case-USB restore를 완료(3,524 records/3,523,396 byte, 2.2.6.10/hw5, YHM 복원)했고, 왼쪽은 중간 실패했다.
- 실패한 OTA 뒤 `GLS_L=0/GLS_R=1` 상태에서는 reset probe·YHM 복원·DEB0 liveness로 양쪽 display를 복구한 사례가 있지만, 이는 **펌웨어 byte 전송이 없는 리셋/생존 복구**이지 이미지 설치 증거가 아니다.
- 결론: **실기 설치 증거는 이전 2.2.6.10 기반 CFW의 오른쪽 렌즈 사례**이고, 현재 230.87은 실기 검증 전이다. <https://github.com/AM-Guru/SybilSight-webflasher>

### A3. `rayriffy/even-g2-thai`

- 실기 플래시는 `g2flash.py` direct BLE가 아니라 vendored **AM-Guru WebFlasher Case-USB** 경로를 사용한다. USB-C 데이터 케이블, 양쪽 temple 거치, 한쪽씩 테스트하는 절차가 문서에 적혀 있다. <https://github.com/rayriffy/even-g2-thai/blob/main/docs/flashing.md>
- `docs/rebases/2.5.1.12.md`: 2026-12-22 초기 시도에서 오른쪽이 `0x54/status 1` DATA reject 3회(3,148,000 bytes/80.2%, 904,000/23.0%, 1,496,000/38.1%), FINISH 미도달, 왼쪽 미시작. Case/YHM 복원·양쪽 reset 성공, 양쪽 version 2.5.1.12 응답.
- 이후 06:15 및 08:34 UTC audit에서 **동일 3,925,024-byte Thai main의 오른쪽 전송 성공**: 3,926 DATA records 완료, FINISH 수락, postflight 통과, Case 복원. 왼쪽은 두 세션 모두 full byte 수락 후 `0x55/status 1` FINISH 거부(별도 07:29 left-only도 FINISH 거부).
- 문서 표현: “Successful right transfer is verified; actual rendering and bilateral installation remain pending.” 즉 **2.5.1.12 오른쪽 전송/FINISH는 실기 검증**, 렌더링·양쪽 설치는 미검증이다. <https://github.com/rayriffy/even-g2-thai/blob/main/docs/rebases/2.5.1.12.md>
- 이전 `2.5.0.14 A1` 이미지는 maintainer의 on-glasses trial 기록이 있다. 다만 `docs/rebases/2.5.0.14.md`/`docs/thai-performance-device.md`는 combined build의 물리 타이밍·롤백이 아직 미측정이라고 적는다. <https://github.com/rayriffy/even-g2-thai/blob/main/docs/rebases/2.5.0.14.md> · <https://github.com/rayriffy/even-g2-thai/blob/main/docs/thai-performance-device.md>

### A4. `expectbugs/damage-wm` + `expectbugs/damage-cfw`

`damage-wm` README의 Status(2026-12-21)는 자체 커스텀 펌웨어(`damage-cfw`, GPL-3.0, 별도 저장소)를 **양쪽 렌즈에 설치**했고, **2026-08-30 first light, 2026-08-31부터 daily use** 중이라고 명시한다. 9개 윈도우, 자체 firmware fork 기반 direct framebuffer/partial refresh/LE 2M/motion programs 등을 사용한다. 작성자 본인 기기 1대의 장기 사용 사례이며, 공개 배포를 통한 타인 설치 사례는 확인하지 못했다. <https://github.com/expectbugs/damage-wm> · <https://github.com/expectbugs/damage-cfw>

## B. 실패·복구·위험 사례

- **`g2flash` 이슈 #12 (2026-12-26)**: 로컬에서 수정한 앱과 Faceclaw **revision 46 patch set**을 사용한 실기에서 오른쪽 렌즈가 중첩 애니메이션 중 응답을 멈추는 현상이 5/5 보고됐다. 오너는 firmware stack overflow로 확인하고 revision 47(`4bfd9f0`)에서 수정했지만, 당시 수정본은 CPU 에뮬레이터에서만 검증됐다고 밝혔다. stock Faceclaw에서 재현된 사례는 아니라는 점이 중요하다. <https://github.com/jimrandomh/g2flash/issues/12>
- **`Faceclaw` 이슈 #1**: Pixel 9 Pro/Android 17에서 flash 중 한쪽만 연결되는 문제, 공식 앱과 BLE 연결 경합, `expected 5 components, found 6` 오류가 보고·수정됐다. <https://github.com/jimrandomh/faceclaw/issues/1>
- **`SybilSight` 실패 기록**: 위 A2의 attempt 1~5, 7, 8, 왼쪽 FINISH 거부, Chromium 테스트 왼쪽 실패, 2026-07-25 왼쪽 롤백 실패 등. postflight 버전이 stock/CFW 모두 같아 해시 출처 없이는 설치 성공을 증명할 수 없다는 점도 명시된다.
- **`evenRealities-openCFW` 개발용 양쪽 렌즈 벽돌 (2026-10-31·11-01)**: stock 2.2.6.10으로 내린 hardware 5 개발용 페어에 main-only 커스텀 이미지(`opencfw-main-1031.evenota`, 이후 RAM 수정본)를 BLE로 설치했다. 양쪽 모두 6/6 구성 요소·0 resend로 전송은 깨끗하게 끝났지만 재부팅 뒤 advertising·case 응답·battery telemetry가 모두 사라졌다. stock bootloader는 남아 있었으나 app-dead 상태에서 BLE/Case-USB로 이미지를 넣을 수 없었고, 밀봉된 temple이라 SWD도 불가능해 **복구되지 않았다**. 원인은 미확정이며, RAM 초기화·GPIO15/EM9305·littlefs 이력 등이 가설로 남아 있다. 프로젝트 문서는 “Do not flash the primary pair”라고 경고한다. <https://github.com/kalanihelekunihi/evenRealities-openCFW/blob/main/g2/docs/hardware-test-plan.md> · <https://github.com/kalanihelekunihi/evenRealities-openCFW/blob/main/g2/docs/reference/boot-hang-diagnosis.md>
- **`g2-bootloader-patch` (drdaeman)**: stock **2.3.2.14** bootloader와 Case 1.2.57을 대상으로 UART2 RAM loader/Case-USB 브리지를 추가하는 프로젝트. 작성자는 자기 하드웨어에서 테스트했다고 하나 “완전한 application 교체는 하드웨어 미검증”이며 brick 위험을 경고한다.
  - 이슈 #1(2026-11-10): 패치 부트로더 `1d22097`(2.3.2.14 기반, CRC `63cd8dda`) 사용 후 왼쪽 렌즈가 case reset 뒤 HELO 무응답. 오른쪽은 정상, 왼쪽 배터리 3.6V, 재전원도 실패. 오너가 “sorry about the bricked temple”이라며 littlefs `/boot_count`/NOR 문제 가능성과 보호 패치를 언급했다. 커밋 `42e27e9`가 NOR/littlefs 초기화를 UART2 복구 프로브 뒤로 미뤘다.
  - 이슈 #2(2026-12-05): 또 다른 왼쪽 렌즈 HELO 무응답. **NOR/littlefs 지연 패치가 들어간 최신 빌드에서도 발생**해 `/boot_count` 가설만으로 설명되지 않는다. 오너는 원인을 특정하지 못했고 UART/전원 프로브가 필요하다고 밝혔다. 케이스가 UART 모드일 때 전원을 전환하므로 through-case 복구가 어려운 점도 논의됐다. <https://github.com/drdaeman/g2-bootloader-patch/issues/1> · <https://github.com/drdaeman/g2-bootloader-patch/issues/2>
- **`SybilSight-webflasher` 원래 페어의 오른쪽 렌즈 무응답**: 중단된 업데이트 이후 오른쪽 렌즈가 stock version/status 질의와 BLE advertising에 모두 조용해졌다. 왼쪽은 응답했다. 프로젝트는 23가지 복구 메커니즘(running-app OTA receiver `0x52..0x55`, case reset 뒤 Ambiq SBL HELLO, YHM hold, SRAM relay 등)을 시험했으나 **firmware byte 전송에 이르지 못했고 복구되지 않았다.** 실패 당시 설치된 bootloader/version 원인은 미확정이다. <https://github.com/AM-Guru/SybilSight-webflasher/blob/main/docs/g2-wired-recovery-goal.md>
- **`g2flash` 이슈 #12 후속**: 이슈 #12의 오른쪽 렌즈 응답 정지는 watchdog reset/reconnect로 **일시 회복**됐고, 오너는 Faceclaw rev46의 중첩 display-list 스택 오버플로가 원인이었다고 확인했다. rev47 수정은 CPU 에뮬레이터에서만 검증됐다. 영구 벽돌 사례가 아니다. <https://github.com/jimrandomh/g2flash/issues/12>
- **`Commute773/g2-kit-unofficial` `dev_config` 사고**: 초기 역공학 중 `sid=0x80` 아래 알 수 없는 developer field를 쓴 뒤 페어가 “non-terminally bricked”됐고, **power-cycle + re-pair**로 회복됐다. 영구 벽돌은 아니지만 stock 필드 밖 쓰기가 위험하다는 사례다. <https://github.com/Commute773/g2-kit-unofficial/blob/main/ble/docs/gotchas.md>
- **`AM-Guru/evenRealities-webflasher` 이슈 #1**: 새로 산 미개봉 G2의 왼쪽 렌즈가 처음부터 BLE/디스플레이/터치가 모두 무응답이고 케이스는 감지하지만 배터리/전압 정보가 없다는 보고. 여러 리셋·USB 복구도 실패했고 댓글은 없었다. 하드웨어 불량 가능성도 있는 사례이므로 커스텀 펌웨어 브릭으로 단정할 수 없다. <https://github.com/AM-Guru/evenRealities-webflasher/issues/1>
- **Case-USB 복구의 구조적 한계**: WebFlasher는 **dead-temple recovery가 아님**을 명시한다. stock case에는 무응답 temple의 Apollo firmware를 쓰는 USB 명령이 없고, G2 Apollo510B는 single in-place application으로 A/B rollback/last-known-good slot이 발견되지 않았다. bootloader를 쓰는 도중 전원이 끊기면 정상 응답처럼 보여도 유일한 Even bootloader를 잃을 수 있다. running-temple용 volatile Case-USB bridge는 하드웨어 검증됐지만, 케이스 write/bank activation 경로는 연구 기반/실험적이며 해당 저장소가 희생 하드웨어로 물리 검증했다고 주장하지 않는다. <https://github.com/AM-Guru/evenRealities-webflasher>

## C. 문서·저장소 주장만 있고 실기 미검증인 항목

- **`SybilSight` 230.87**: stock 2.3.0.24 기반, `hardwareValidated: false`. 오프라인 검사는 통과했지만 실기 검증 전.
- **`g2-thai` 2.5.1.12 렌더링·양쪽 설치**: 오른쪽 전송/FINISH만 확인, 렌더링과 양쪽 설치 pending.
- **`Faceclaw`의 2.5.1.12 지원**: `newer-stock-unvalidated`. 공개 검증은 2.4.1.4까지.
- **`g2flash` 이슈 #9**(2.4.0.24 리베이스 요청), **PR #4**(2.2.10.10 리베이스)는 실기 검증 결과가 확인되지 않았다.
- **`evenRealities-openCFW`**: G2 `s200_v2.2.6.10` 기준 역공학/재구성 프로젝트. README는 pseudocode coverage/source completeness/byte equality가 아직 완료되지 않았고 G2/R1용 완전한 firmware replacement가 없다고 명시한다. 공개 릴리스는 확인되지 않았지만, 개발용 페어에 main-only 이미지를 시험하는 과정에서 **양쪽 렌즈가 복구 불가 상태가 된 실기 기록은 있다** (위 B). <https://github.com/kalanihelekunihi/evenRealities-openCFW>
- **`jimrandomh/g2fast`**: 저장소가 비어 있다. 코드·릴리스·실기 근거 없음. <https://github.com/jimrandomh/g2fast>
- **이 저장소의 ‘고래야’ 실험 OTA**: 오프라인 빌드·해시 검증 후 오른쪽과 왼쪽 렌즈에 각 1회 전송해 양쪽 BLE·`2.5.1.12` 복귀까지 확인했지만, 오른쪽은 코덱이 없는 팔이었고 왼쪽은 전송 후 코덱 버전이 `0.0.0.0`으로 읽혔다. 코덱 적용·호출어 변경·복구는 검증되지 않았다. 공개 설치 성공 보고도 찾지 못했다. <https://github.com/jeonghyeon-net/change-even-g2-wake-word>

## D. 커스텀 펌웨어 사례로 분류하지 않은 것

- **`cokeeffekt/even-g2-patched`**: Even 휴대폰 앱 NOP 패치 + Frida gadget. `com.even.sg v2.2.2 (build 112)`/Pixel 7a/Android 16에서 시험된 앱 패치이며 G2 안경 펌웨어가 아니다.
- **에뮬레이터/프로토콜 도구**: `hmmhmmhm/blackwall`, `ithinkthisiscool/g2emu`, `b-d-io/b-d`, `kenh0u/even-g2-rs`. 실기 안경 펌웨어 설치 사례가 아니다.
- **`cadengithubb/hardwareone`**: ESP32로 G2 렌즈 UI를 구동하는 별도 하드웨어. G2 내부 펌웨어가 아니다.
- **G1 프로젝트**(`even_realities_decomp`, `Even G1 Firmware`, `G1 Extended`): 대상 기기가 G1이다.
- **`expectbugs/G2CC`**: custom windowed OS/direct-BLE Android 클라이언트·PC compositor. 커스텀 펌웨어가 필수인지 확인되지 않아 펌웨어 설치 사례로 세지 않았다.
- `g2flash`의 wakeword takeover는 기존 “hey Even”을 가로채 phone-side STT/AI 파이프라인으로 보내는 기능이다. **호출 문구 자체를 바꾸는 ‘고래야’ 모델 교체와 다르다.**

## E. 현재 보유 기기(2.5.1.12)에 대한 시사점

|경로|2.5.1.12에서의 상태|판단|
|---|---|---|
|이 저장소의 2.5.1.12 실험 키트|오프라인 빌드·해시 OK, 공개 실기 설치 보고 없음|플래시 근거 없음|
|`g2flash` / `Faceclaw`|base 2.3.0.24, 검증된 stock 범위 2.4.1.4까지|2.5.1.12는 미검증 다운그레이드|
|`SybilSight`|최신 230.87 `hardwareValidated: false`, 실기 성공은 2.2.6.10 기반 이전 CFW|플래시 근거 없음|
|`g2-thai`|2.5.1.12 오른쪽 전송/FINISH 성공, 렌더링·양쪽 pending|Case-USB·한쪽 전송까지만 검증|
|`g2-bootloader-patch`|대상은 2.3.2.14 부트로더, 실기 브릭 보고 존재|2.5.1.12에 적용할 근거 없음|
|`evenRealities-openCFW`|2.2.6.10 기반 dev 페어에 main-only 시험 이미지 설치 후 양쪽 app-dead|복구 불가 사례. 2.5.1.12에 적용할 근거 없음|

현재 공개 소스 기준으로 2.5.1.12 양쪽 안경에 끝까지 검증된 커스텀 펌웨어 설치 경로는 없다. 실기 확인은 [`DEVICE.md`](DEVICE.md)처럼 **읽기 전용 버전·케이스 상태 확인**에 머무르고, 플래시는 명시적 위험 수용과 복구 경로 확인 없이는 하지 않는다.

## F. 조사 한계와 확인 방법

- GitHub의 README·이슈·PR·문서·매니페스트·릴리스 API를 직접 조회했다. 저장소 순위/별 수는 조사 시점의 값이며 실기 검증의 증거가 아니다.
- Reddit은 직접 접근이 로그인 리다이렉트·HTTP 403/429 등으로 막혔고, `r.jina.ai` 경유도 403 “Blocked”였다. Redlib 인스턴스는 429/503/410/403을 반환했다. `pullpush.io`/arctic-shift 시도도 유의미한 결과가 없었다.
- Hacker News Algolia에서 “Even Realities G2 can now run custom firmware too” 코멘트를 찾았으나 설치 상세는 없었다. <https://news.ycombinator.com/item?id=50441479>
- YouTube/일반 웹 검색에서는 커스텀 펌웨어 설치 후기보다 일반 제품 리뷰·업데이트 기사가 주로 나왔다. 한국 커뮤니티/Discord 등 비공개·로그인 기반 채널은 포괄적으로 확인하지 못했다.
- `g2flash`/`Faceclaw`/`g2-thai` 이슈 키워드 검색에서는 완전 브릭 보고를 찾지 못했지만, 이는 없다는 증명이 아니다. 부트로더 패치와 무응답 렌즈 사례는 위에 별도로 기록했다.
- 혼동 주의: 위 `g2flash` 이슈 #12(오른쪽 렌즈 애니메이션 중 응답 정지)와 `Faceclaw` 이슈 #12(R1 ring battery indicator)는 서로 다른 이슈다.
