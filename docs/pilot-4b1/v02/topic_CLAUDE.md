# 주제: 김치 발효·숙성

공통 규칙은 `_shared/CLAUDE.md`를 따른다. 이 파일은 주제별 설정만 담는다.

> 파일럿 4b-1: Europe PMC 전문(CC BY)을 PDF로 변환한 실제 논문 10편.

- topic_id: t01
- 상태: 활성
- 연구 질문: 원료·전처리·발효 조건(온도, 기간, 염도, 첨가물, 스타터)이 김치(배추김치, 깍두기 등 한국식 김치)의 pH, 적정산도, 젖산균 수, 염도, 환원당, 유기산 변화에 주는 영향
- keywords_ko: [김치, 배추김치, 발효, 숙성, 저장 온도, 염도, 젖산균]
- keywords_en: [kimchi, fermentation, ripening, storage temperature, salinity, lactic acid bacteria]
- 검색 기간: 2010 ~ 2026
- 제외 조건: 김치가 아닌 시료(다른 나라 발효채소, 어육·육류, 배양액만 다룬 연구), 첨가물 효과만 다룬 연구
- 사용 프리셋: [발효]  (측정 항목: pH, 적정산도, 젖산균 수, 유기산 함량, 환원당, 염도)
- 주제 전용 측정 항목: []
- 동의어 (국문↔영문): 숙성=ripening, 젖산균=LAB
- 신뢰 기준 (저널, 연도, 시료 수): 동료 심사 논문
- 사용 스키마 버전: v0.2

## 파일
- `sources/` 원본 (읽기 전용) · `inbox/` 사용자가 넣은 PDF
- `records/records.csv` 정본 · `records/check_report.csv` 인용 대조 결과
- `views/t01.xlsx` 사용자 엑셀

## 세션 규칙
- 시작: 이 파일, `log.md` 마지막 20줄, `inbox/` 확인
- 끝: `handoff.md` 갱신, `log.md`에 한 줄 요약
- 사람의 수정은 `lessons.md`에 유형별로 기록. 같은 유형이 3번 반복되면 `제안` 시트에 규칙 승격을 제안한다.
