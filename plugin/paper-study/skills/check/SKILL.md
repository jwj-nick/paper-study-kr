---
name: check
description: 사람이 엑셀에서 고친 내용을 정본에 반영하고, 추출값을 원문과 대조 검증하고, 반복되는 수정에서 개선안을 만든다. 엑셀 검수를 마친 뒤 새 대화에서 실행한다. "검수 끝", "확인해줘", "check"를 요청하면 이 스킬을 쓴다.
---

# check: 반영 · 검증 · 학습

**이 스킬은 추출한 대화와 다른 대화에서 실행한다.** 같은 대화에서 extract 직후라면, 사용자에게 새 대화에서 다시 실행해 달라고 안내하고 멈춘다. 추출한 쪽이 자기 결과를 검증하지 않게 하기 위해서다.

## 시작
`_shared/CLAUDE.md`, 주제 `CLAUDE.md`, `log.md` 마지막 20줄, `lessons.md`를 읽는다.
엑셀이 열려 있으면 저장하고 닫아 달라고 한다.

## 1. 사람의 수정 반영
```
python3 _shared/scripts/sync_records.py from-excel topics/tNN-이름
```
- 고친 칸은 `records/edits.csv`에 쌓이고 `records.csv`에 반영된다.
- "삭제 요청" 행은 사용자에게 목록으로 보여 주고, 정말 지울지 하나씩 확인한 뒤에만 `records.csv`에서 지운다.
- Python을 실행할 수 없으면 같은 일을 직접 한다: 엑셀 `추출값`·`실험` 시트와 `records.csv`를 `record_id`로 맞춰 바뀐 칸을 `edits.csv`에 적고 정본을 고친다.

## 2. 원문 인용 대조
```
python3 _shared/scripts/quote_check.py topics/tNN-이름
```
결과는 `records/check_report.csv`. 판정: 일치, 일치(유사), 불일치(쪽 다름, 인용 없음, 인용 속 숫자가 원문에 없음, 값이 인용에 없음), 오류(파일 없음, 텍스트 없음).

## 3. 독립 재추출 (표본)
`status`가 `미검수`인 문헌 행에서 무작위로 10%(최소 3행, 최대 20행)를 고른다.
가능하면 **서브에이전트**에게 맡긴다. 서브에이전트에게는 `source_file`, `page`, `sample`, `condition`, `measure`만 주고 **값과 인용은 주지 않는다.** 원문에서 값을 다시 찾게 한다.
서브에이전트를 쓸 수 없는 환경이면, 직접 원문을 다시 읽되 기존 값을 보기 전에 먼저 값을 적는다.
- 값이 다르면 `check_report.csv`에 그 `record_id`의 줄을 덧붙인다: `불일치: 재추출 값 다름`, detail에 재추출 값.
  (같은 `record_id`가 여러 줄이면 엑셀에는 마지막 줄이 표시된다. 이미 불일치인 행은 덧붙이지 않는다.)

## 4. 수정에서 배우기
`edits.csv`에서 이번에 새로 생긴 수정 중 `by`가 `사람(엑셀)`인 줄만 유형별로 나눈다.

| 유형 태그 | 판단 기준 (before → after) |
|---|---|
| `[단위]` | unit이 바뀜 |
| `[용어]` | measure나 sample 이름만 바뀜 |
| `[조건]` | condition이 바뀜 |
| `[값 오독]` | value가 바뀌고 quote는 그대로 |
| `[쪽]` | page가 바뀜 |
| `[누락]` | 사람이 새 행을 추가 |
| `[불필요]` | 사람이 행 삭제를 확인 |

`lessons.md`에 날짜별로 유형, 규칙 한 줄, 건수, 예시 record_id를 적는다 (형식은 extraction-trial 5절).

**조건 키 통일 (사람 수정이 없어도 매번):** `records.csv`의 `condition`에서 `schema.xlsx` `conditions` 시트에 없는 키를 모은다. 같은 뜻으로 보이는 키가 섞여 있으면(예: `발효일`, `저장일` ↔ `기간_일`) `제안` 시트에 "조건 키 통일" 제안을 쓴다. 강제로 바꾸지 않는다.
같은 유형·같은 내용의 수정이 **누적 3건 이상**이면 `schema-evolve` 스킬로 개선안을 만든다.
엑셀 `제안` 시트에 사람이 `승인`한 줄이 있으면 `schema-evolve`로 반영한다.

## 5. 시험 추출 판정
이번 수정에 `trial-N` 행이 있으면 `extraction-trial` 4절의 판정을 실행한다.

## 6. 엑셀 갱신과 보고
```
python3 _shared/scripts/sync_records.py to-excel topics/tNN-이름
```
사용자에게 5줄 이내로 보고한다.
- 반영한 수정 N칸, 새 행 M개
- 인용 대조: 일치 A, 불일치 B (빨간 행), 재추출 불일치 C
- 이번에 배운 규칙 (있으면 1~2개)
- 새 제안 (있으면 "엑셀 `제안` 시트에서 승인해 주세요")
- 다음 할 일

## 마무리
- 대시보드 갱신: `python3 _shared/scripts/build_dashboard.py` (`_control/dashboard.html`을 열면 전체 상태가 보인다. Python을 못 쓰면 건너뛴다)
- `log.md`: `YYYY-MM-DD | check | 수정 N, 불일치 B, 제안 P | 다음: ...`
- `handoff.md` 갱신

## 하지 말 것
- `status`를 `확인`으로 바꾸지 않는다. 사람만 바꾼다.
- 불일치 행을 스스로 고치지 않는다. 원문에서 찾은 근거를 `note`에 덧붙여 사람이 판단하게 한다.
