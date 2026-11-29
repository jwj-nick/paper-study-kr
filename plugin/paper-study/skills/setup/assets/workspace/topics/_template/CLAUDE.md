# 주제: <주제명>

공통 규칙은 `_shared/CLAUDE.md`를 따른다. 이 파일은 주제별 설정만 담는다.

- topic_id: tNN
- 상태: 대기 | 활성 | 완료   (활성은 전체 최대 3개)
- 연구 질문:
- keywords_ko: []
- keywords_en: []
- 검색 기간: YYYY ~ YYYY
- 제외 조건:
- 사용 프리셋: []   (발효, 미생물 안전, 화학분석, 기능성, 가공·저장, 관능 중 선택)
- 주제 전용 측정 항목: []   (프리셋에 없는 것. 3회 이상 쓰이면 glossary 등록을 제안)
- 동의어 (국문↔영문):
- 신뢰 기준 (저널, 연도, 시료 수):
- 사용 스키마 버전: v0.2

## 파일
- `sources/` 원본 (읽기 전용) · `inbox/` 사용자가 넣은 PDF
- `records/records.csv` 정본 · `records/check_report.csv` 인용 대조 결과
- `views/tNN.xlsx` 사용자 엑셀 (template.xlsx 복사본)

## 세션 규칙
- 시작: 이 파일, `log.md` 마지막 20줄, `inbox/` 확인
- 끝: `handoff.md` 갱신, `log.md`에 한 줄 요약
- 사람의 수정은 `lessons.md`에 유형별로 기록. 같은 유형이 3번 반복되면 `제안` 시트에 규칙 승격을 제안한다.
