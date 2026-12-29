# g2-codec-lab

Even Realities G2(GX8002B 코덱) 펌웨어를 **하드웨어 없이** 검증하는 랩.
초기 도구 기록. 필드 해석과 모델 위치는 상위 README의 정정이 우선합니다. 이름 변경은 인식을 바꾸지 않습니다.

```bash
python3 -m unittest discover -s tests      # 34 tests
```

## 왜 이 랩이 필요한가

G2 웨이크워드를 `hey_even`에서 다른 문구로 바꾸려면 ① 코덱 이미지를 패치하고
② 그 이미지가 **이븐 앱/Apollo의 검증을 통과**하게 만들어 ③ 안경에 실제로
전달(EVENOTA)해야 합니다. ③이 실패하면 검증 실패가 아니라 **깜빡이 없는 안경**이
됩니다. 그래서 순서대로 로컬에서 증명합니다.

| 단계 | 파일 | 검증 방식 |
|---|---|---|
| FWPK 컨테이너 파싱/재패킹 | `g2lab/fwpk.py` | 바이트 동일 라운드트립, CRC32 재계산 |
| 키워드 레코드 | `g2lab/kws.py` | 88바이트 스트라이드, 자동 테이블 탐색 |
| 버전 게이트 | `g2lab/version.py` | 헤더↔배너 일관성, 업그레이드 판정 |
| Apollo 측 검증 에뮬레이션 | `g2lab/apollo_pkg.py` | 로그 순서/CRC/섹션 검사 재현 |
| EVENOTA 전달 컨테이너 | `g2lab/evenota.py` | 컴포넌트 CRC32C, main-app 프리앰블 |
| 포렌식 스캔 | `g2lab/scan.py` | 압축률 프로파일, 오프셋 후보 탐색 |

## CLI

```bash
# 코덱 단독
python3 -m g2lab.cli info    data/codec.bin
python3 -m g2lab.cli rename  data/codec.bin --out /tmp/p.bin hey_even=go_re_ya
python3 -m g2lab.cli version data/codec.bin --bump --out /tmp/b.bin

# 전체 EVENOTA 이미지(플래시 대상)까지 한 번에
python3 -m g2lab.cli stock --stock data/stock.bin \
        --bump-version hey_even=go_re_ya --out /tmp/stock.patched.bin
```

마지막 명령이 **실제 플래시 후보 산출물**입니다. 코덱 패치 → Apollo 검증 통과 →
EVENOTA 컴포넌트 CRC32C 재계산까지 자동으로 하고, 크기는 그대로(`+0`)입니다.

## data/

| 파일 | 크기 | 출처 |
|---|---|---|
| `codec.bin` | 326,092 B | `stock.bin`의 `firmware/codec.bin` 컴포넌트 |
| `stock.bin` | 4,537,963 B | `https://cdn.evenreal.co/firmware/1dbdf37b...b1.bin`, g2flash `BASE_SHA256` 일치 |

`sha256(stock.bin) = 187ccf2bcc5c17a212106e8a376745511e8289c4232b634a7ea94b9bf25a0979`

## 주의

- 실기 검증은 **아직 아무것도 안 했습니다.** 이 랩이 보증하는 건 "패치본이
  이븐 쪽 검증 로직을 통과한다"까지입니다.
- 패치는 **길이 보존**만 됩니다. 문구를 늘리면 FWPK 섹션 크기/오프셋/CRC를
  전부 다시 써야 하고, 그 경우 EVENOTA 컴포넌트 크기도 바뀌어 `replace_component`가
  거부합니다(의도된 안전장치).
- 이 랩은 whale 저장소와 무관한 별도 디렉터리이며 git 저장소가 아닙니다.
