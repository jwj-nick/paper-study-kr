---
name: extract
description: 포함으로 고른 논문 PDF에서 측정값을 원문 인용·쪽 번호와 함께 뽑아 엑셀 추출값 시트에 넣는다. 처음에는 샘플 3편으로 시험 추출을 하고, 시험이 통과하면 전체를 추출한다. "값 뽑아줘", "추출"을 요청하면 이 스킬을 쓴다.
---

# extract: 값 추출

## 시작
1. `_shared/CLAUDE.md`(불변 규칙, 표기 규칙), 주제 `CLAUDE.md`, `log.md` 마지막 20줄, `lessons.md`를 읽는다.
2. `lessons.md`의 규칙은 이번 추출에 반드시 적용한다. 지난번에 사람이 고친 실수를 반복하지 않기 위해서다.

## 시험 추출 먼저
`log.md`에 `extraction-trial | 통과` 기록이 없으면 `extraction-trial` 스킬을 실행하고 끝낸다.
사용자가 "시험 없이 바로"를 원하면 한 번 권하고, 그래도 원하면 진행하되 `log.md`에 "시험 생략"을 남긴다.

## 대상
엑셀 `논문목록`에서 `포함`이고, `records/records.csv`에 아직 그 `source_file`의 행이 없는 논문.
한 번에 최대 10편. 더 있으면 다음 실행으로 넘긴다고 알린다.

## 논문 한 편 추출 절차
1. PDF를 쪽 단위로 읽는다. 쪽 번호는 PDF 뷰어 기준(1부터, 표지 포함)이다.
2. 방법(Materials and Methods)에서 시료, 조건, 분석법을 먼저 파악한다.
3. 결과의 표 → 본문 → 그림 순서로 주제 `CLAUDE.md`의 측정 항목 값을 찾는다.
4. 값마다 한 행을 만든다. 조건 조합(예: 4°C·15일)이 다르면 다른 행이다.
5. 각 행에 `source_file`, `page`, `quote`를 반드시 채운다. 셋 중 하나라도 채울 수 없으면 그 값은 넣지 않는다.
6. 그림에서 눈으로 읽은 값은 `confidence: 하`, `note: 그림에서 읽음`. `quote`에는 그림 번호와 캡션 일부를 적는다.
7. 단위나 이름이 glossary와 다르면 표준 이름으로 쓰고, 원문 표기는 `quote`에 남는다.
8. 확실하지 않으면 추측하지 말고 `confidence: 하`로 두고 `note`에 이유를 적는다.

## 기록
- `records/records.csv`에 행을 추가한다. `record_id`는 `tNN-0001`부터 이어서, `kind: 문헌`, `status: 미검수`.
- 추출이 끝나면 작업 폴더 루트에서 실행한다:
  ```
  python3 _shared/scripts/quote_check.py topics/tNN-이름
  python3 _shared/scripts/sync_records.py to-excel topics/tNN-이름
  ```
  Python을 실행할 수 없는 환경이면, 같은 일을 직접 한다. (각 행의 인용이 그 쪽에 있는지 다시 확인해 `records/check_report.csv`를 쓰고, 엑셀 `추출값` 시트를 records.csv 내용으로 다시 채운다.)
- 엑셀 저장 전, 사용자가 엑셀을 열어 두었으면 닫아 달라고 한다.

## 하지 말 것
- 자기가 추출한 값을 스스로 "확인"으로 바꾸지 않는다. `status`는 사람만 바꾼다.
- 원문에 없는 값을 계산해서 만들지 않는다. (예: 평균을 직접 계산, 단위 환산 값만 기록)
- PDF를 수정하거나 이름을 바꾸지 않는다.

## 마무리
- 대시보드 갱신: `python3 _shared/scripts/build_dashboard.py` (`_control/dashboard.html`을 열면 전체 상태가 보인다. Python을 못 쓰면 건너뛴다)
- `log.md`: `YYYY-MM-DD | extract | N편 M행, 인용 불일치 K행 | 다음: 엑셀 검수 후 check`
- `handoff.md` 갱신
- 사용자 안내: "엑셀 `추출값`에서 빨간 행과 노란 행만 확인해 주세요. 틀린 칸은 그 자리에서 고치면 됩니다. 끝나면 **새 대화에서** `/paper-study:check`를 실행해 주세요." (검증은 추출한 대화와 분리한다)
