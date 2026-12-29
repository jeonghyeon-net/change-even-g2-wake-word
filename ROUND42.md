# 연속 음성 문맥 및 발화 뒤 오답 학습

ROUND40 환경에서 `python context42.py`. deep40 고정 평가의 시간 질문 5건과 날씨 요청 1건을 앞 문맥 최대 4초와 함께 재생하면 6건 모두 같은 시점에 발생한다. 질문 부분을 배경으로 대체하면 0건, 앞 문맥을 배경으로 대체하면 1건. 입력 끝 기준 발화 시작 후 465~625ms. 특정 음절이 원인이라고 단정할 수 없다.

```sh
export OPENBLAS_NUM_THREADS=1
python -c 'import solo37,train34 as t;from check31 import Path,apply;solo37.main(True,True);t.main("/tmp/g2tail42_",apply(t.stock.read_bytes(),Path("patches/solo37.raw").read_bytes(),True))'
python -c 'import pause37;pause37.main(("deep40","tail42"))'
python -c 'import check31;check31.audit("tail42","ae0ff0e2063f894df0da7263b5cd9d3f54f9d14949df1be8afe4989fd869d3b6",early=True)'
```

비대상 구간을 발화 끝 뒤까지 포함하고 문장 6종 추가. 평가와 문구가 겹치므로 독립 평가가 아니다. tail42는 frozen20 33/126, questions29 7/32, 두 시험 모두 오호출 0. 대기 200/400/5000ms 각 36개 중 13/19/15 검출(동일 합성음 deep40 27/28/29). 400ms에서 ‘불 좀 꺼 줘’ 한 번 오호출. 검출 손실로 기각. 22종 정적 적용 및 복원 통과. 기존 호출어는 비대상이며 호스트 AI 연결은 검증하지 않았다.
