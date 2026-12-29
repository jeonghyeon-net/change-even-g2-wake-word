# 순정 출력층 실험 28 — 연속 발화 간격

기본 환경 설치, `python restore.py`, `export OPENBLAS_NUM_THREADS=1` 후 별도 프로세스로 실행한다.

```sh
python stream27.py
python dual28.py
python -c 'import stream27,fit27,dual28;stream27.verify();stream27.generate(True);fit27.evaluate=dual28.evaluate;fit27.main(True)'
```

같은 frozen20 합성 입력, 조건별 7,434창, 제조사 C-model + 순정 판정 일부 모사. 수치는 무잡음 / 잡음 순이다.

| 분류층 | 고래야 (각 63) | Even (각 84) | 기타 (각 126) |
|---|---|---|---|
| stream27 | 18 / 2 | 0 / 0 | 4 / 0 |
| dual28 | 5 / 0 | 1 / 0 | 1 / 0 |
| short28 | 20 / 9 | 0 / 0 | 7 / 1 |

순정 출력 두 개를 각 조건에 할당한 dual28은 Hi Even을 검출해 기각했다. short28은 음성 양쪽 여백을 잘라 문장 사이에 약 200 ms를 두었다. 오호출은 시간 질문 5건, 날씨 질문 2건, 오래야 1건이다. 무음 길이가 달라지면서 난수 소비량과 합성 속도 조합도 달라지므로 단일 원인으로 단정할 수 없다. 2.3.0.24 코덱 대비 편향·계수와 CRC에서만 258바이트 변경. 실기용 아님.

- dual28 SHA-256 `f180ac463114ae44135e00341fbbebe3ec966f441319be485976d05a4b2b36ed`
- short28 SHA-256 `f743e09e17ffdc9a1156ccb7ecd1fec2b7bfd31b075450aeb1ace3c24f7a0d5e`
