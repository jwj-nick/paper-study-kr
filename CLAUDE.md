# paper-study-kr: 식품 연구자용 문헌·실험 연구 시스템

문헌 연구자와 실험 연구자가 함께 쓰는 Claude Code 기반 연구 시스템. 엑셀·워드 중심, 개인용이며 동료 공유 가능.
설계 근거는 `docs/`의 설계 v1, v2 문서를 먼저 읽는다 (없으면 아래 원칙만 따른다).

## 원칙
- 폴더 = 앱, 세션 = 실행, 파일 = 기억. 채팅창은 오케스트레이터, Code 세션은 주제별 작업자.
- 4계층: sources(원본, 읽기 전용) → agent(추출·검증) → records(단일 정본, 모든 값에 출처 파일·쪽수) → views(엑셀·워드·HTML).
- 추출 세션과 검증 세션은 반드시 분리한다.
- 에이전트는 스키마·규칙 변경을 제안만 하고, 사람이 승인한다.
- 동시 활성 주제는 최대 3개 (병목은 사람의 검수).
- 원본 PDF·엑셀·워드는 수정하지 않는다.

## 구조
- `_shared/`: 공통 CLAUDE.md, `schema/schema.xlsx`, `skills/`, `library/`
- `_control/`: `registry.md`, `dashboard.html`, `weekly/`
- `topics/tNN-<주제>/`: CLAUDE.md, sources/, inbox/, records/, views/, log.md, handoff.md, insights.md, lessons.md
- 새 주제는 `topics/_template/`를 복사해서 만든다.

## 세션 역할과 이름
- 역할: collect, extract, verify, analyze, lab. 이름: `<주제ID>-<역할>-<연도-주차>`.
- 상태: 대기 / 실행 중 / 검수 필요 / 완료 / 막힘. 세션 시작은 `CLAUDE.md`, `log.md` 마지막 20줄, `inbox/`를 읽고, 끝날 때 `handoff.md`를 갱신한다.

## 논문 수집
- 서지: OpenAlex(무료 키 필요), Crossref, PubMed, ScienceON(국내). DOI 기준 중복 제거.
- 무료 PDF 확인은 Unpaywall. 무료 PDF는 `sources/`에 자동 저장, 나머지는 사용자가 `inbox/`에 저장.
- 확인되지 않은 API 사양은 구현 전에 공식 문서로 검증한다.

## 작업 방식
- 큰 작업은 계획을 먼저 보여주고 승인 후 한 단계씩 진행한다.
- 한국어로 소통하고, 전문용어는 연구자가 쓰는 표현을 따른다.
