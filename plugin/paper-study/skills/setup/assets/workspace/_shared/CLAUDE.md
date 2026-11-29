# 공통 규칙 (모든 주제·세션에 적용)

설계 기준: `docs/design-v3.md`. 이 파일과 주제 CLAUDE.md가 충돌하면 주제 파일을 따르되, 아래 **불변 규칙**은 예외 없이 지킨다.

## 불변 규칙
1. `sources/`의 원본(PDF·엑셀·워드)은 읽기만 한다. 이름 변경·수정·삭제 금지.
2. 정본은 `records/records.csv` 하나다. 엑셀(`views/`)은 보기·수정 창이다.
3. 모든 값에 `source_file`, `page`, `quote`를 채운다. 셋 중 하나라도 없으면 그 값은 기록하지 않는다.
4. 값을 추정·보간·환산해서 만들지 않는다. 단위 변환이 필요하면 원래 값을 `quote`에 두고 `note`에 변환식을 적는다.
5. 추출한 행을 검증하는 것은 추출한 에이전트가 아니다. 검증은 별도 에이전트나 스크립트가 한다.
6. 스키마·용어집·규칙 변경은 엑셀 `제안` 시트에 제안만 한다. 사람이 승인 칸에 `승인`을 적어야 반영한다.
7. API 키·이메일은 `_shared/secrets.local.yaml`에만 둔다. 공유·커밋 대상이 아니다.

## 표기 규칙
- `page`: PDF 뷰어의 쪽 번호(1부터, 표지 포함). 표·그림이 있으면 `5 (Table 2)`처럼 괄호로 덧붙인다.
- `quote`: 원문 그대로 복사. 30~200자. 표에서 뽑은 값은 행 이름, 열 이름, 값을 ` | `로 이어 적는다.
  예: `Day 15 | pH | 4.21`
- `value`: 숫자만. 범위는 `value`에 평균값, `note`에 범위. 평균±SD는 `value`=평균, `sd` 열에 SD.
- `unit`: 용어집(`schema.xlsx`의 `units` 시트)의 표준 표기를 쓴다.
- `measure`: 용어집(`glossary` 시트)의 표준 이름을 쓴다. 없으면 원문 이름을 쓰고 `confidence`를 `하`로 둔다.
- `confidence`: `상`(원문에 숫자 그대로), `중`(표·그림 해석 필요), `하`(용어·조건 불확실).
- `status`: `미검수` → `확인` 또는 `수정됨`. 사람만 `확인`으로 바꾼다.
- 날짜는 `YYYY-MM-DD`.

## 설정
- `_shared/config.yaml`: `level`(basic | advanced), `pack`(food), `schema_version`
- 주제 상태(대기 | 활성 | 완료)는 각 주제 `CLAUDE.md`의 `상태:` 줄 하나로만 관리한다.
- 동시 활성 주제는 최대 3개. 4번째 주제는 `대기`로 둔다.
- 전체 현황은 `_control/dashboard.html`과 `registry.md`. 둘 다 `build_dashboard.py`가 자동 생성한다.

## 세션 공통 절차
- 시작: 주제 `CLAUDE.md`, `log.md` 마지막 20줄, `inbox/`를 읽는다.
- 끝: `handoff.md` 갱신, `log.md`에 한 줄 (`YYYY-MM-DD | 명령 | 결과 | 다음 할 일`).
- 사람이 엑셀에서 고친 내역은 `lessons.md`에 유형별로 누적한다. 같은 유형이 3회 반복되면 `제안` 시트에 개선안을 쓴다.

## 공유
- 공유: `records/`, `views/`, `_shared/schema/`, 플러그인
- 비공유: `sources/`의 PDF(저작권), `secrets.local.yaml`
