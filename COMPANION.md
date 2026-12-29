# ‘고래야’ 이후: 순정 G2와 자체 스마트폰 앱

**결정:** 안경에서 바꾸는 것은 GX8002B 호출어 모델과 필수 체크섬뿐이다. Apollo 메인 코드·UI 리소스·부트로더·BLE·터치·전원 관리는 순정으로 둔다. 앱에서 불가능한 기능은 보류한다. 이는 변경 바이트에 관한 원칙이다. [기존 설치 키트](INSTALL.md)는 코덱만 전송하는 설치기가 아니라 전체 OTA다.

**목표:** ‘고래야’ → Listening 표시를 기다림 → 질문 또는 명령 → 딥식쟝(Whale)이나 자체 앱이 처리 → 안경에 결과 표시. 폰의 상시 녹음, Hey Even 선행 호출, 공식 앱과 Even AI 서버에 의존하지 않는다. 기본 AI 화면과 통신 형식은 재사용할 수 있다. 자체 Android 앱과 Whale 연결은 아직 구현하지 않았다.

## 무엇을 확인했나

|근거|범위와 한계|
|---|---|
|[코덱 통합 실험](ROUND63.md)|합성음부터 내부 알림까지 부분 에뮬레이션. ID 100은 코덱 내부 값이다. `0x030c`와 `64 00`이 BLE로 그대로 전달된다는 뜻이 아니다.|
|순정 Apollo 두 버전|메뉴, Listening, 제어 및 이벤트 인코딩 관련 문자열이 있다. 실행 순서나 특정 패킷의 전송 성공은 증명하지 않는다.|
|[공식 Android 앱](https://play.google.com/store/apps/details?id=com.even.sg)|패키지 `com.even.sg`. APK를 확보하지 못해 직접 디컴파일하지 않았다. 아래의 앱 내부 구조는 제3자의 Flutter/Dart 분석과 공개 구현을 대조한 결과다.|
|[공개 프로토콜][protocol] 및 [대체 호스트][hub]|같은 개발자의 두 프로젝트다. 개발자는 순정 안경에서 메뉴 전송, 호출 수락과 마이크 수신을 확인했다고 보고한다. 별개의 독립 실증 두 건이 아니며 이 프로젝트에서 재현한 실기 결과도 아니다.|

### 로컬 재현

저장소 루트에서 `python3 check_companion.py` 실행. [검사 코드](check_companion.py)는 네트워크나 BLE에 연결하지 않는다. `ota/s200_firmware_ota.bin` 추출본 시작 기준 첫 문자열 위치이며 OTA 절대 위치나 코드 주소가 아니다.

|문자열|2.3.0.24|2.5.1.12|
|---|---:|---:|
|`ID_MENU_EVEN_AI`|`0x293cf0`|`0x2876e4`|
|`Even AI wake up, showing listening text`|`0x327b54`|`0x3307d0`|
|`APP_PbNotifyEncodeEvenAICtrl`|`0x35ff18`|`0x37031c`|
|`APP_PbNotifyEncodeEvenAIEvent`|`0x360018`|`0x3703dc`|

[공개 테스트 표본][samples] 두 개의 고정 형식도 대조한다. `080110141a020801`은 CTRL WAKE_UP, `080110421a020802`는 CTRL ENTER로 해석된다. 각각 command=1, magic=20/66, status=1/2다. BLE 전체 프레임이 아니며 이 두 표본을 검사하는 것만으로 통신 호환성이 입증되지는 않는다.

## 음성 호출을 받는 쪽은 누구인가

[프로토콜 설명][ai]과 [세션 처리 코드][turn]에 따른 대체 호스트 동작이다. 공식 앱 내부 동작 전체를 복원한 것은 아니다.

1. 안경에서 호출어를 감지하거나 기본 AI 메뉴를 선택하면 안경이 `WAKE_UP`을 보낸다. AI 서비스 ID는 `0x07`이다. 제어 알림과 쓰기 특성의 UUID 끝자리는 각각 `5402`, `5401`이다.
2. 호스트는 수 초 내에 `ENTER`로 수락하고 약 2초마다 `HEARTBEAT`를 보낸다. 그렇지 않으면 세션이 종료될 수 있다.
3. 호스트가 `6402` 알림으로 LC3 음성을 받아 PCM으로 디코딩한다. 공개 구현은 실기에서 발화 종료 메시지를 관측하지 못해 자체 무음 감지와 제한 시간을 사용한다. 펌웨어에 VAD 문자열이 있다고 해서 해당 알림에 의존하지 않는다.
4. 호스트가 음성을 텍스트로 바꾸고 `ASK`로 질문, `ANALYSE`로 처리 중 상태, `REPLY`로 답변을 보낸다. 공개 구현 기준 답변은 UTF-8 경계를 지켜 최대 512바이트씩 약 150ms 간격으로 나눈다. 한글 512자를 의미하지 않는다.
5. `STREAM_COMPLETE`와 `EXIT`로 완료·종료를 처리한다. 중도 취소나 연결 해제 시 녹음, 응답 전송과 세션 유지 작업도 멈춰야 한다.

따라서 **호출어 모델은 언제 깨울지, 스마트폰은 무엇을 실행할지** 결정하는 설계가 가능하다. 모델만 설치하고 공식 앱을 계속 쓰면 Whale로 자동 전환되지 않는다. 스마트폰 없이 실행되는 독립 AI도 아니다.

## 순정 홈·메뉴와 커스텀 디자인의 경계

|요청|방법 또는 제약|
|---|---|
|기본 앱 숨김·복구·정렬|[메뉴 서비스][menu] `0x03`으로 전체 목록을 다시 보낸다. 목록에서 빼는 것이지 펌웨어에서 삭제하는 것이 아니다. 5~10개는 앱 측 제한이며 펌웨어의 절대 제한인지는 모른다.|
|기본 앱 이름·아이콘 변경|기본 항목은 `itemType=0`과 ID만 보낸다. 이름과 아이콘은 안경에서 결정한다. `Even AI` 표기를 `딥식쟝`으로 바꾸는 순정 명령은 확인되지 않았다.|
|홈 위젯|[대시보드 설정][dashboard]에서 위젯·상태 항목 순서를 지정하고 내용을 공급한다. 임의의 글꼴, 좌표, 메뉴 애니메이션을 지정하는 것과 다르다.|
|별도 앱 화면|[공식 Even Hub](https://hub.evenrealities.com/docs/get-started/overview)의 앱 로직은 폰에서 실행된다. 공개 SDK 기준 576×288, 녹색 16단계다. 자체 앱 화면과 시스템 전체 테마는 구분한다.|
|커스텀 메뉴 항목과 런처|`itemType=1`에 이름·아이콘 번호 필드가 있다. [공개 런타임][runtime]은 플러그인 메뉴 등록 및 안경에서의 실행(cmd 17)을 실기 미검증으로 명시한다. 화면이 켜질 때 기본 홈을 대체할 수 있다고 가정하지 않는다.|

공개 구현의 기본 항목 ID: Dashboard 1, Notifications 4, Translate 5, Teleprompt 6, Even AI 7, Navigate 8, Conversate 11, Terminal 48, Silent mode 266. 펌웨어별 노출 여부는 다를 수 있다. AI 메뉴를 숨겨도 음성 호출이 유지되는지는 따로 시험한다.

## 커스텀 앱과 말로 연계하기 — 제안, 미구현

사용자가 ‘고래야’ 후 ‘삼성전자 일주일 차트 보여줘’라고 하면 폰에서 다음과 같은 구조로 요청을 만든다. 아래는 자체 앱 내부 예시이지 G2의 BLE 형식이 아니다.

```json
{"app":"stock","action":"show_chart","args":{"symbol":"005930","period":"1W"}}
```

- 앱이 지원 동작·인자·권한을 등록한다. 정확한 단축 명령은 로컬에서 처리하고 복합 요청은 Whale이 등록된 도구 중에서 고른다. [공개 단축 명령][shortcut]은 정규화 중 한글을 버리므로 그대로 재사용할 수 없다.
- **기능 실행과 안경 화면 전환은 분리한다.** 먼저 주가를 조회해 기본 AI 답변으로 표시한다. 차트 화면 전환은 [호스트 실행 API][launch]와 실제 안경의 포커스 전환을 각각 검증한 뒤 활성화한다. 화면 전환에 실패해도 이미 실행한 동작을 반복하지 않는다.
- 오호출에 대비해 메시지 전송·삭제 등은 명시적 확인을 거친다. 임의 셸 명령 대신 허용된 동작과 검증된 인자만 실행한다. 음성·대화는 기본적으로 저장하지 않고 외부 전송 전 처리 위치를 명시한다.

## 대안과 실기 확인 순서

[Faceclaw](https://github.com/jimrandomh/faceclaw)는 별도 펌웨어로 런처와 호출 처리를 바꾸므로 제외한다. [Enterprise SDK](https://github.com/even-realities/enterprise_sdk)는 호환 서비스와 기기별 라이선스가 필요하다. [Add Agent 사례](https://github.com/fuschini/eveng2-agent-poc)는 공식 앱을 유지하는 대안이므로 독립 앱의 근거로 쓰지 않는다.

1. **순정 상태에서 먼저** 공식 앱 없이 양쪽 연결·재연결, 메뉴 저장/복원, 대시보드 갱신을 시험한다. 원래 메뉴를 기록해 둔다.
2. AI 메뉴를 수동으로 열어 `WAKE_UP` 수신, 수락, 테스트 음성 디코딩, 고정 답변 표시, 취소·종료를 각각 기록한다. 이 단계는 모델을 설치할 필요가 없다.
3. 한국어 STT와 Whale을 연결한다. 단축 명령, 도구 호출, 텍스트 응답, 앱 화면 전환을 별도 항목으로 평가한다.
4. [설치·복구 한계](INSTALL.md)를 해결한 뒤에만 ‘고래야’ 경로를 검증한다. 2.5.1.12에는 특정 백그라운드 앱 실행 중 음성 호출을 무시한다는 로그가 있다. 홈·앱 실행 중·절전·BLE 단절·재연결·폰 잠금 상태를 나눠 시험한다.
5. 순정 대비 대기 전류, 세션 종료 후 마이크 중단, 오호출, 지연, 배터리 시간을 측정한다. 코드가 동일하더라도 세션 유지나 오호출로 전력 소모가 달라질 수 있다.

[protocol]: https://github.com/ithinkthisiscool/even-g2-protocol/tree/f352806135c1a892eb10ca4d616f9fa0c186fc83
[hub]: https://github.com/ithinkthisiscool/open-g2-hub/tree/ffda9d6cbbd534d8ad0169c4876145171efb66e9
[samples]: https://github.com/ithinkthisiscool/even-g2-protocol/blob/f352806135c1a892eb10ca4d616f9fa0c186fc83/tests/test_g2_offline.py#L35-L46
[ai]: https://github.com/ithinkthisiscool/even-g2-protocol/blob/f352806135c1a892eb10ca4d616f9fa0c186fc83/apps/even_ai.py#L1-L25
[menu]: https://github.com/ithinkthisiscool/even-g2-protocol/blob/f352806135c1a892eb10ca4d616f9fa0c186fc83/apps/menu.py
[dashboard]: https://github.com/ithinkthisiscool/even-g2-protocol/blob/f352806135c1a892eb10ca4d616f9fa0c186fc83/widgets/dashboard.py#L254-L270
[turn]: https://github.com/ithinkthisiscool/open-g2-hub/blob/ffda9d6cbbd534d8ad0169c4876145171efb66e9/hub/routes/even_ai.py#L185-L303
[runtime]: https://github.com/ithinkthisiscool/open-g2-hub/blob/ffda9d6cbbd534d8ad0169c4876145171efb66e9/hub/evenhub_runtime.py#L35-L39
[shortcut]: https://github.com/ithinkthisiscool/open-g2-hub/blob/ffda9d6cbbd534d8ad0169c4876145171efb66e9/hub/voice_shortcuts.py#L53-L90
[launch]: https://github.com/ithinkthisiscool/open-g2-hub/blob/ffda9d6cbbd534d8ad0169c4876145171efb66e9/hub/routes/evenhub.py#L379-L395
