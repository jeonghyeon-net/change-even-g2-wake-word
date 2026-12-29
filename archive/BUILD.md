# G2 코덱 펌웨어 재빌드 실험 로그

> 과거 실험 기록. 전체 SDK 빌드는 순정이 아니다. SDK Makefile의 `killall make`를 실행하지 말 것. 최신 분석은 상위 README 참고.

날짜: 2026-12-29 KST
대상: Even Realities G2 코덱 칩 GX8002B (C-SKY CK804EF)

## 결론

**같은 SDK로 G2 보드용 펌웨어가 실제로 빌드된다.** 산출물은 정상적인 C-SKY ELF/BIN이며,
빌드된 바이너리 안의 키워드 테이블 구조가 G2 순정 펌웨어와 동일하다.

## 1. SDK

- `https://github.com/NationalChip/lvp_kws` (MIT)
- clone: `git clone --depth 1 https://github.com/NationalChip/lvp_kws /tmp/lvp_kws` (223MB)

## 2. 툴체인

공식 배포(`http://yun.nationalchip.com:10000/l/HFjTus`)는 JS 기반 파일공유 서비스라
자동 다운로드가 어렵다. 대신 공개 미러 사용:

- `https://github.com/Taixin-Semiconductor/XuanTie-CSKY-Toolchains`
- 받은 파일: `csky-elfabiv2-tools-x86_64-minilibc-20250328.tar.gz` (80.7MB)
- SHA-256 `ad5c8564ada7fbf77acb952448b03a394d7aafb56c945b2f8698d598076a69f9` (SHA256SUMS와 일치)

```bash
mkdir -p /tmp/csky-tc
tar xzf csky-elfabiv2-tools-x86_64-minilibc-20250328.tar.gz -C /tmp/csky-tc
export PATH=/tmp/csky-tc/bin:$PATH
csky-abiv2-elf-gcc --version   # 6.3.0 (V3.10.33 B20250328)
```

Makefile이 요구하는 배너는 `V3.10.15 Minilibc abiv2 B20190929`라 문자열이 다르다. 동작은 동일.

## 3. 빌드

```bash
cd /tmp/lvp_kws
cp configs/github_grus_gx8002b_dev_erji_english.config .config
make defconfig          # 메뉴 없이 oldconfig로 적용
make clean
make -j8
```

### 걸림돌 2개와 우회

1. **`Makefile:499`의 `@killall make`**
   컴파일러 배너 문자열이 다르면 `_ERR_FLAG="Version error!"`가 되고,
   `%.d` 규칙에서 **make가 스스로를 SIGTERM으로 죽인다** (exit 143).
   → 해당 행을 `@true`로 치환.

2. **`zip` 미설치**
   `lvp/vui/Makefile:52`가 `zip -q -j lib/vui.zip ...`를 호출한다.
   → 파이썬 `zipfile` 기반 셰임을 `/tmp/shim/zip`에 두고 PATH 앞에 추가.

## 4. 결과

```
output/mcu.elf        228,976 B
output/mcu_main.bin   161,208 B
output/mcu_nor.bin    173,496 B   ← 플래시 대상
```

보드 문자열 `grus_gx8002b_dev_1v` / `[LVP]Copyright (C) 2001-2020 NationalChip Co., Ltd` /
`[LVP]Board Model: [%s]`가 그대로 나온다 → **G2 순정 codec.bin의 배너와 동일**.
즉 이븐 코덱 펌웨어는 이 SDK + 이 보드 설정으로 빌드된 것이 확실하다.

## 5. 키워드 테이블 = `LVP_KWS_PARAM` (88바이트) — 실증 완료

`include/lvp_param.h`:

```c
typedef struct {
    char  kws_words[40];   // +0x00
    short labels[16];      // +0x28
    int   label_length;    // +0x48
    int   threshold;       // +0x4c
    int   kws_value;       // +0x50
    int   major;           // +0x54
} LVP_KWS_PARAM;           // 88 bytes
```

빌드된 `mcu_nor.bin`에서 파싱한 값이 소스(`kws_list.h`)와 **정확히 일치**:

| kws_words | labels | len | threshold | value |
|---|---|---|---|---|
| `alexa` | (4,22,12,21,30,4) | 6 | 976 | 100 |
| `hey siri` | (17,7,30,18,29,19) | 6 | 930 | 101 |
| `ok google` | (26,21,14,16,35,16,4,22) | 8 | 847 | 102 |

### G2 순정값 재해석 (이전 분석 정정)

| | labels | len | threshold | value |
|---|---|---|---|---|
| `hey_even` | (54,54) | 2 | 567 | 100 |
| `hi_even` | (54,54) | 2 | 460 | 101 |

- 이전에 `data_offset`이라고 부른 460/567은 **임계값**이었다.
- 순정 fw+0x8780은 output[i]를 읽고 +0x8794에서 임계값을 읽는다. +0x8866/+0x886a에서 i와 레코드 위치를 각각 1과 88씩 증가시킨다. 즉 두 점수는 별개이며 이 MAX 판정에 labels 54는 쓰이지 않는다.
- 별도 실험 `ctc-lab-only.pl8IWV/`: SDK 8bf9ee5 영어 v0.2.0, CTC 42출력, go-reh-ya / go-deh-ya 추정 발음열이 0xe4f4, 0xe54c에 포함됨. 233848 B 개발보드용으로 G2 플래시 금지. 976은 기존 임계값이며 미보정. 녹음 테스트 미실시.

## 6. 남은 관문

### (a) 이븐 전용 UART 계층

SDK의 앱 레이어(`app/voice_controller_v2/vc_message.c`)가 아는 명령은
`voice event`, `mic status`, `gsensor status`, `version` 뿐.

G2 순정 펌웨어에만 있는 문자열:

- `switch wakeup cmd`, `receive  switch wakeup model cmd`
- `set pga gain`, `start Dmic cmd`, `i2s set state`
- `do_serialdown`, `boot from first/second firmware`, `Crc Error %d`

→ 이븐이 SDK 위에 자체 프로토콜 앱을 얹었다. 반대편(Apollo) 코드에는
`[codec.host]SwitchWakeupMode`, `[codec.dfu]...`가 있으므로 규약은 Apollo 바이너리에서 뜯을 수 있다.

### (b) "고래야"를 아는 모델

- 이번 빌드의 모델: `lvp/vui/kws/models/alexa/v0.3.4` (`ctc_model.o` 136KB, 최종 bin에 내장)
- v0.3.4는 `CONFIG_KWS_MODEL_OUTPUT_LENGTH=13` (float 13개, MAX 판정, 발음 조합 불가). 아래 학습 경로는 별도 대안이다.
- 커스텀 문구는 `tools/kws_model_auto_deploy`로 배포하지만, 입력은 **이미 학습된 모델**
  (`model_grus.h` + `keyword.txt` + `report.xlsx`).
- 학습은 BunKws 자동화 학습 플랫폼에서 수행 (자체 서버 구축 문서 공개)
  → 자체 녹음 데이터 필요.

## 7. 재현 명령 요약

```bash
export PATH=/tmp/shim:/tmp/csky-tc/bin:$PATH
cd /tmp/lvp_kws && make -j8
strings -a output/mcu_nor.bin | grep -E "grus|hey siri"
```
