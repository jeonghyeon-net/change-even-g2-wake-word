# G2 웨이크워드 교체 — 로컬 검증 보고서

> 초기 가설 보관용. 모델 위치, 레코드 구조와 복구 가능성에 관한 결론은 폐기했다. 실기 작업 지침이 아니다. 최신 결과는 상위 README 참고.

작성 2026-12-29. 실기 없음. 모든 수치는 `data/` 이미지에서 직접 뽑았고
`python3 -m unittest discover -s tests` (34건)로 고정했습니다.

---

## 1. 결론

| 질문 | 판정 | 근거 |
|---|---|---|
| 코덱 이미지를 패치해서 다시 플래시 가능한 형태로 만들 수 있나 | **가능 (검증 완료)** | FWPK 재패킹 바이트 동일, EVENOTA CRC32C 재계산, Apollo 검증 통과 |
| 패치본이 "업그레이드 필요"로 인식되게 할 수 있나 | **가능 (검증 완료)** | 버전 헤더+배너 동시 bump 시 `upgrade would be triggered: True` |
| `hey_even` **이름**을 `go_re_ya`로 바꿀 수 있나 | **기계적으로 가능** | 88바이트 레코드 이름 필드, 길이 보존 |
| 이름만 바꿔서 실제로 "고래야"가 동작하나 | **불가 판정** | 문구의 음향 사전이 이 이미지에 없음 (§4) |
| 실기에서 안전한가 | **미검증** | 부트로더 보험 없이는 브릭 복구 경로 없음 |

> 요약: **컨테이너/전달 계층은 끝까지 검증했다. 남은 벽은 이미지 밖에 있다.**
> 웨이크워드 문구는 코드가 아니라 **별도 플래시 리소스**에 있고, 그 리소스는
> `codec.bin`에도 `s200_firmware_ota.bin`에도 들어 있지 않다.

---

## 2. 확정된 포맷 (재현 가능)

### EVENOTA (플래시 대상 컨테이너)

```
+0x00  "EVENOTA\0"
+0x08  u32 컴포넌트 수
+0x40  TOC[6] × 16B: eid, offset, size, crc32c
각 컴포넌트: 128B 서브헤더(ps @sub+8, 이름 @sub+48, crc32c @sub+12) + ps 바이트 페이로드
```

`crc32c` = **Castagnoli 0x1EDC6F41, MSB-first, init 0, xorout 0**. stock 실측:

| # | 이름 | ps | crc32c |
|---|---|---|---|
| 0 | `firmware/codec.bin` | 326,092 | `bdcfeeac` |
| 1 | `firmware/ble_em9305.bin` | 211,948 | `c074baf7` |
| 2 | `firmware/touch.bin` | 34,720 | `903ca49a` |
| 3 | `firmware/box.bin` | 55,784 | `7d443be0` |
| 4 | `ota/s200_bootloader.bin` | 149,755 | `04b60910` |
| 5 | `ota/s200_firmware_ota.bin` | 3,758,720 | `2a32c6c0` |

main-app(`s200_firmware_ota.bin`)은 페이로드 안에 자체 32바이트 프리앰블을 갖고,
`preamble[0x14]`=로드 주소 `0x00438000`, `preamble[0]&0xFFFFFF`=프로그램 길이(=ps),
`preamble[4]` = `zlib.crc32(payload[8:])`. **부트로더는 이 값을 검사하지 않으므로**
틀리면 엉뚱한 주소에 쓰거나 OTA 플래그(`0x007FE000`)를 덮어써 복구 불가 상태가 된다.

### FWPK (코덱 패키지)

```
+0x00 "FWPK"   +0x04 u32 버전   +0x08 u32 섹션 수
+0x10 엔트리[n] × 16B: type, size, offset, crc32(zlib/IEEE)
type 1 = boot firmware, type 2 = fw firmware
```

stock: `0x00000203` = `0.0.2.3`, boot `38,236 B`, fw `287,808 B`, 합계가 파일을 정확히 채움.
**CRC는 IEEE/zlib** (CRC32C 아님 — 두 계층이 다른 알고리즘을 쓴다).

### 키워드 레코드

`fw + 0xf704`, 88바이트 × 2:

| 오프셋 | 내용 | `hey_even` | `hi_even` |
|---|---|---|---|
| +0x00 | char[32] 이름 | `hey_even` | `hi_even` |
| +0x28 | u16 ×2 | 54, 54 | 54, 54 |
| +0x48 | u32 count | 2 | 2 |
| +0x4c | u32 data_offset | 567 (`0x237`) | 460 (`0x1cc`) |
| +0x50 | u32 id | 100 | 101 |
| +0x54 | u32 enabled | 1 | 1 |

---

## 3. 로컬에서 증명한 것

1. **컨테이너 무손실**: `Container.parse(raw).build() == raw`.
2. **CRC 사슬 재계산**: 페이로드 1바이트만 바꿔도 저장 CRC가 stale이 되고,
   `validate()`가 `status 7 CHECK_FAIL`급 실패를 플래시 전에 잡아낸다.
3. **버전 게이트**: 같은 버전이면 코덱이 DFU를 건너뛴다
   (`Codec version is same as package version, no upgrade needed`).
   → 패치만 하고 bump를 빼면 **아무 일도 일어나지 않는다**(조용한 실패).
   반대로 헤더만 올리고 이미지 내 배너 문자열(`0.0.2.3`)을 놔두면 매 부팅
   재플래시 루프 위험 → `version.set_version()`이 둘을 함께 바꾼다.
4. **전달 경로 왕복**: stock EVENOTA → 코덱 패치(rename + bump) → 재조립 →
   `evenota.validate()` 통과, 크기 `+0`, 다른 컴포넌트 CRC 불변, 재추출 시 패치본과 일치.
5. **Apollo 검증 에뮬레이션**: 매직/CRC/섹션 누락/버전 비교를 로그 순서대로 재현.
   통과하면 실제 코덱 핸드셰이크(`GET`→`boot>`→`ready`→`wfb`→`~fin~`)까지 갈
   이미지라는 뜻이고, 실패하면 UART를 열기 전에 막힌다.

---

## 4. 부정 결과 (중요 — 여기서 막혔다)

1. **문구 텍스트가 데이터로 존재하지 않는다.** `codec.bin` 전 구간에서 키워드류
   문자열은 `hey_even`, `hi_even`, `wake up hey even`, `wake up hi even` **4개뿐**.
   `pinyin`/`ARPABET`/`phoneme`/`lexicon`/`grapheme`/`syllable` 전부 0건.
2. **`data_offset`(460/567)이 이 이미지의 어떤 주소 공간도 가리키지 않는다.**
   - 4바이트 정렬 베이스 전수 탐색 → 8건 히트했으나 전부 `02 03 03 03 04 04…`
     형태의 **단조 증가 룩업 테이블**에 걸린 오탐(같은 구간이 4바이트씩 밀린 것).
   - `fw[460..]`, `fw[567..]`, `boot[460..]`, `boot[567..]` 직접 덤프 → 전부 Thumb
     코드/계수 데이터. 음소 ID 배열 아님.
   - 이미지 전체에서 460/567을 u32/u16으로 참조하는 곳은 **레코드 자기 필드뿐**
     (`fw+0xf750`, `fw+0xf7a8`). 인덱스로 쓰는 테이블이 없다.
3. **절대 주소 xref 추적 불가.** sec1 로드 베이스 `0x10200000`은 확정했지만
   `0x1020F6F4` 등 키워드 테이블과 `activation_kws` 문자열에 대한 참조가
   0건 → 코드가 베이스 레지스터 + 오프셋으로 접근한다. 정적 추적으로는 더 못 간다.
4. **"큰 모델 블롭" 가설은 약해졌다.** 4KB 블록 기준 비압축 구간은 6개(각 4KB)뿐이었지만,
   256B 단위로 재면 fw 288KB 중 **184KB가 고엔트로피**다. 즉 이미지 절반 이상이
   계수/테이블 덩어리이고, 음향 모델을 깔끔히 분리할 수 없다.
5. **codec.bin은 TFLite가 아니다.** `TFL3` 없음 → RV101의 RKWS처럼 모델 컨테이너를
   뜯어 문구를 바꾸는 접근이 그대로 재사용되지 않는다.

런타임 근거와 일치한다: 코덱 로그에 `[LVP_KWS]Init Flash Failed` /
`[LVP_KWS]Read Flash Failed`가 있고, 키워드는 `(이름, 임계값)`으로 런타임 등록된다
(`Kws:%s[%d],th:%d`, `threshold_offset`, `activation_kws` 배열).
**문구 리소스는 플래시의 다른 영역에서 읽힌다.** 그리고 그 영역은 이 OTA 이미지에
포함돼 있지 않다.

---

## 5. 그래서 남은 선택지

| 경로 | 내용 | 위험/비용 |
|---|---|---|
| A. 이름만 바꿔 실기 테스트 | `hey_even`→`go_re_ya`, DFU 정상 동작 여부·검출 거동 관찰 | 브릭 위험 낮음(코덱만 교체, stock 되돌리기 가능). **검출은 안 될 가능성이 높다** |
| B. 런타임 UART 스니핑 | Apollo↔코덱 UART에서 `switch wakeup cmd` / 리소스 로드 트래픽 캡처 | 실기 필요, 하드웨어 개조 |
| C. EFS로 `/firmware/codec.bin` 직접 교체 | littlefs(MX25U25643G) 경로 확보 시 pogo 없이 왕복 | EFS 쓰기 절차 미확인 |
| D. 문구 포기, **감지 계층**만 교체 | 폰에서 KWS(포그라운드 서비스) + CFW의 wake takeover | 문구는 "Hey Even" 유지 — 목표와 불일치 |

**권장 순서**: A로 코덱 DFU 자체가 살아있는지 확인(가장 싸고 되돌리기 쉬움) →
B로 리소스 위치 확보 → 그때 문구 교체 재판정. A가 되면 C도 열린다.

---

## 6. 실기 투입 전 체크리스트

- [ ] WebFlasher로 케이스 512KiB 플래시 **백업**
- [ ] 부트로더 패치(2.3.2.14 + 케이스 1.2.57) 먼저 적용 → pogo UART2 복구 왕복 테스트
- [ ] stock `codec.bin` 원본을 폰에 보관(되돌리기용)
- [ ] 패치본은 `python3 -m g2lab.cli stock` 산출물만 사용(수동 바이너리 편집 금지)
- [ ] 첫 시도는 **rename 없이 bump만** 해서 DFU 자체가 정상인지 확인

> 순서를 지키는 이유: 부트로더를 나중에 심으려 해도, 브릭 후에는 부트로더를
> 갱신할 경로가 없다. (`g2-bootloader-patch` README: *"if the application is
> defunct for any reason, it's not possible to recover it with a firmware update"*)
