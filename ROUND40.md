# 네 층 공동 학습: deep40 미채택

ROUND37 환경과 questions29 캐시 사용. solo37에서 시작해 hard38 방식에 42→64층을 추가했다. 입력 뒤의 1은 호스트 학습 시 편향을 적용하기 위한 값이며 과거 패딩에서는 0이다. 기존 희소 마스크와 편향은 42→64층에서 그대로 유지. deep40.raw는 time34 형식 뒤에 W+0x2e7c의 2613바이트를 붙인 12080바이트다.

```sh
export OPENBLAS_NUM_THREADS=1
python -c 'import solo37;solo37.main(True)'
python -c 'from check31 import apply,Path;import train34 as t;t.main("/tmp/g2early40_",apply(t.stock.read_bytes(),Path("patches/solo37.raw").read_bytes(),True))'
python -c 'import pause37;pause37.main(("hard38","deep40"))'
python -c 'import check31;check31.audit("deep40","d15dd4e726e1c984756314cc6fb7fbbcf8e0496b709f944c6ceeae6d09a2bf6c",early=True)'
```

검증 최고 78/120. 저장본 대표 코덱 변경 11769바이트(CRC 포함). 22개 OTA 재삽입 및 원본 복원 통과. 음성 평가는 대표 코덱에서만 실행.

| 합성 음성 | 고래야 hard38 → deep40 | 기타 오호출 | Even 오호출 |
|---|---:|---:|---:|
| 200ms | 25 → 27 /36 | 4 → 7 /48 | 0 → 0 /48 |
| 400ms | 29 → 29 /36 | 12 → 12 /48 | 0 → 0 /48 |
| 5초 | 30 → 30 /36 | 15 → 15 /48 | 0 → 0 /48 |
| frozen20 | 90 → 94 /126 | 37 → 41 /252 | 0 → 0 /168 |
| questions29 | 24 → 25 /32 | 4 → 5 /72 | 0 → 0 /16 |

대기 시간 비교는 두 모델에 동일한 새 합성음을 사용해 이전 실행과 숫자가 다를 수 있다. 무음 중 호출·중복 없음. 동일 점수에 대한 순정과 시험본의 부분 알림 모사 일치. 유사 발음 오호출 개선을 입증하지 못했다. 실제 착용 성능이나 전력 측정이 아니다.
