# 주제: 김치 발효·숙성

공통 규칙은 `_shared/CLAUDE.md`를 따른다. 이 파일은 주제별 설정만 담는다.

> 연습용 예제 주제다. 논문은 가상이며, 추출값에 검수 연습용 실수가 일부러 들어 있다.

- topic_id: t01
- 상태: 활성
- 연구 질문: 저장 온도와 염도가 김치 숙성 중 pH, 적정산도, 젖산균 수 변화에 주는 영향
- keywords_ko: [김치, 배추김치, 발효, 숙성, 저장 온도, 염도, 젖산균]
- keywords_en: [kimchi, fermentation, ripening, storage temperature, salinity, lactic acid bacteria]
- 검색 기간: 2010 ~ 2026
- 제외 조건: 김치 이외 발효 채소, 첨가물 효과만 다룬 연구
- 사용 프리셋: [발효]
- 주제 전용 측정 항목: []
- 동의어 (국문↔영문): 숙성=ripening, 젖산균=LAB
- 신뢰 기준 (저널, 연도, 시료 수): 동료 심사 논문
- 사용 스키마 버전: v0.1

## 파일
- `sources/` 원본 (읽기 전용) · `inbox/` 사용자가 넣은 PDF
- `records/records.csv` 정본 · `records/check_report.csv` 인용 대조 결과
- `views/t01.xlsx` 사용자 엑셀

## 세션 규칙
- 시작: 이 파일, `log.md` 마지막 20줄, `inbox/` 확인
- 끝: `handoff.md` 갱신, `log.md`에 한 줄 요약
- 사람의 수정은 `lessons.md`에 유형별로 기록. 같은 유형이 3번 반복되면 `제안` 시트에 규칙 승격을 제안한다.
