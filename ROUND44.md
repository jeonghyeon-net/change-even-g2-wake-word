# 일상 명령 중심 미세조정 daily44

ROUND40 환경에서 cal43의 네 층을 초기화에 사용(출력 편향은 다시 선정). 이번 미세조정에서 오래야·거래야·그래야·노래야를 빼고 조명 등 일상 발화를 늘렸다. 대표 SHA-256 71c9322826b2a9e1b330d72d2bae49a192425a5c7af95ee5deb282b85d6ab8a0.

```sh
export OPENBLAS_NUM_THREADS=1
python -c 'import solo37,train34 as t;from check31 import Path,apply;solo37.main(True,True,True);t.main("/tmp/g2daily44_",apply(t.stock.read_bytes(),Path("patches/cal43.raw").read_bytes(),True,True))'
# 저장 파일명은 재합성 결과에 맞게 변경. daily44.py는 기존 패치와 다르면 거부한다.
python daily44.py LAB_ONLY_71c9322826b2.fwpk.test
python -c 'import pause37;pause37.main(("cal43","daily44"))'
```

동일 합성음(무잡음 PCM SHA-256 3d88f986bb8a245016a488fcefd4a8f7425be977c3f08ecbace9e0c6e887c82b)에 잡음 조건까지 합산. 이전 실행과 PCM이 다르며, 문구는 ROUND43에서 이미 평가했다.

|모델|고래야|일상|유사음|고래로 시작하는 문장|기존 호출어|
|---|---:|---:|---:|---:|---:|
|cal43|73/96|10/192|9/72|2/24|0/96|
|daily44|69/96|0/192|14/72|0/24|0/96|

일상 최대 점수보다 높은 대상은 17→71/96 (사후 순위일 뿐 실제 검출 아님). 200/400/5000ms 대기 후 검출은 각 36개 중 27/32/36→26/24/29. 같은 조건에서 불 좀 꺼 줘 0/5/4→0/0/0 (학습 문구). frozen20 검출 106/126, 기타 23건 중 유사음 21건, 고래 관련 문장 2건. questions29 검출 24/32, 오호출 5건 중 밖에 비 와 2건. 22종 정적 패치 및 복원 통과. 동일 점수 부분 알림 경로 일치. 실기 성능 미검증, 대기 후 검출 감소로 최종 선정 보류.
