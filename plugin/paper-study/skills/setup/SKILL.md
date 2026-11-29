---
name: setup
description: 연구 작업 폴더와 새 주제를 만든다. 처음 쓸 때, 또는 새 연구 주제를 시작할 때 사용한다. "시작", "새 주제", "설정"을 요청하면 이 스킬을 쓴다.
---

# setup: 작업 폴더와 주제 만들기

사용자는 AI와 엑셀에 익숙하지 않은 식품 연구자일 수 있다. 한국어로, 짧게, 한 번에 하나씩 묻는다.

## 1. 작업 폴더 확인
현재 폴더에 `_shared/config.yaml`이 있는지 본다.

- **없으면** 새 작업 폴더를 만든다.
  1. 사용자에게 "이 폴더를 연구 작업 폴더로 만들까요?"라고 한 번 묻는다.
  2. 이 스킬 폴더의 `assets/workspace/` 안의 모든 파일을 현재 폴더로 복사한다. 이미 있는 파일은 덮어쓰지 않는다.
  3. `_shared/secrets.example.yaml`을 `_shared/secrets.local.yaml`로 복사한다.
  4. "연습용 예제 주제(김치, 가상 논문 2편)를 넣을까요? 검수와 학습 과정을 먼저 체험할 수 있습니다."라고 묻는다.
     원하면 `assets/examples/t01-kimchi/`를 `topics/t01-kimchi/`로 복사한다. 예제는 활성 주제 1개로 센다.
     예제를 넣었으면 사용자 주제는 t02부터 시작하고, 연습이 끝나면 예제 `CLAUDE.md`의 상태를 `완료`로 바꾸자고 안내한다.
- **있으면** `_shared/CLAUDE.md`와 `_shared/config.yaml`을 읽고 2번으로 간다.

## 2. 연락처·키 (처음 한 번만)
`_shared/secrets.local.yaml`의 `contact_email`이 비어 있으면 묻는다.
"논문 데이터베이스가 요청자 확인용으로 이메일을 요구합니다. 연락받을 이메일을 알려 주세요. 이 파일은 공유되지 않습니다."
API 키(OpenAlex 등)는 지금 묻지 않는다. 자동 수집을 처음 쓸 때 collect가 묻는다.

## 3. 활성 주제 수 확인
`topics/*/CLAUDE.md` 중 `상태: 활성`인 주제가 이미 3개면, 새 주제는 `대기` 상태로만 만든다고 알리고, 어느 주제를 끝내거나 멈출지 묻는다.
이유를 한 줄로 설명한다: "검수는 사람이 하므로 동시에 3개가 넘으면 품질이 떨어집니다."

## 4. 주제 만들기
1. 주제 이름을 묻는다. 예: "김치 발효·숙성"
2. 다음 번호를 정한다. `topics/` 안의 `tNN-*` 중 가장 큰 번호 + 1.
3. 짧은 영문 폴더 이름을 제안한다. 예: `t01-kimchi`. 사용자가 원하면 바꾼다.
4. `topics/_template/`를 `topics/tNN-이름/`으로 복사한다.
5. `views/template.xlsx`를 `views/tNN.xlsx`로 이름을 바꾼다.
6. 주제 `CLAUDE.md`의 `topic_id`, 주제명, `상태: 활성`을 채운다.

## 5. 스키마 인터뷰
`schema-interview` 스킬을 실행한다. 인터뷰가 연구 질문, 키워드, 측정 항목, 프리셋을 채운다.

## 6. 마무리
- 대시보드 갱신: `python3 _shared/scripts/build_dashboard.py` (`_control/dashboard.html`을 열면 전체 상태가 보인다. Python을 못 쓰면 건너뛴다)
- 주제 `log.md`에 한 줄: `YYYY-MM-DD | setup | 주제 생성, 인터뷰 완료 | 다음: collect`
- `handoff.md`에 현재 상태와 다음 할 일을 적는다.
- 엑셀 `안내` 시트의 "현재 단계"를 `수집 전`, "다음 할 일"을 `/paper-study:collect`로 바꾼다.
- 사용자에게 다음 할 일을 한 줄로 알린다: "이제 `/paper-study:collect`로 논문을 모읍니다."

## 하지 말 것
- 기존 파일을 덮어쓰지 않는다.
- `sources/`의 파일을 건드리지 않는다.
- 사용자에게 폴더 구조나 내부 용어(records, views, 계층)를 설명하지 않는다. 물으면 그때 설명한다.
