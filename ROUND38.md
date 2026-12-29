# 고득점 오답 재학습: hard38 미채택

ROUND37 학습 캐시와 환경에서 실행:

```sh
export OPENBLAS_NUM_THREADS=1
python -c 'from check31 import apply,Path;import train34 as t;t.main("/tmp/g2solo37_",apply(t.stock.read_bytes(),Path("patches/solo37.raw").read_bytes(),True))'
python -c 'import pause37;pause37.main(("solo37","hard38"))'
```

solo37에서 시작해 매 10회 학습마다 학습용 비대상 창의 상위 256개를 다시 고르고 나머지 중 768개를 무작위 추출했다. 6개 학습률 중 검증 구간 최고 71/120. 대표 코덱 SHA-256 `135fd7dd2c14b9a7501b1278b968e82fdffcf206d6248c233976f890615a9717`. 패치는 time34 형식.

| 동일 합성 발화 | 고래야 solo37 → hard38 | 기타 오호출 | Even 오호출 |
|---|---:|---:|---:|
| 200ms | 26 → 25 /36 | 4 → 4 /48 | 0 → 0 /48 |
| 400ms | 24 → 28 /36 | 9 → 11 /48 | 0 → 0 /48 |
| 5초 | 22 → 29 /36 | 8 → 16 /48 | 0 → 0 /48 |
| frozen20 두 조건 | 75 → 90 /126 | 36 → 37 /252 | 0 → 0 /168 |

대기 시간별 음성은 이번 실행에서 새로 합성했다. 두 모델 모두 무음 중 호출과 중복 없음. questions29에서는 hard38 고래야 24/32, 기타 4/72, Even 0/16. 검출은 늘었지만 5초 조건에서 기타 오호출도 두 배로 늘었다. 기존 평가 자료를 반복 사용한 로컬 모사이며 독립 실사용 검증은 아니다.
