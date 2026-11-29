---
name: collect
description: 주제의 논문을 모아 엑셀 논문목록에 정리한다. inbox에 넣은 PDF나 DOI 목록을 등록하고, 중복을 DOI로 걸러낸다. "논문 모아줘", "논문 등록", "PDF 넣었어"라고 하면 이 스킬을 쓴다.
---

# collect: 논문 모으기

> **현재 버전: 수동 등록 모드.** 데이터베이스 자동 검색(OpenAlex, Crossref, PubMed)과 무료 PDF 자동 저장(Unpaywall)은 공식 API 사양을 확인한 뒤 추가한다(설계 문서 `docs/verified-specs.md`). 사양을 확인하지 않은 API를 추측해서 호출하지 않는다.

## 시작
1. `_shared/CLAUDE.md`, 주제 `CLAUDE.md`, `log.md` 마지막 20줄을 읽는다.
2. 활성 주제가 여러 개면 어느 주제인지 묻는다.

## 등록할 것 받기
사용자에게 둘 중 편한 방법을 안내한다.
- **PDF**: 주제 폴더의 `inbox/`에 넣는다.
- **목록**: DOI나 논문 제목을 채팅에 붙여 넣거나, 목록 엑셀을 `inbox/`에 넣는다.

키워드가 있으면 검색어를 만들어 준다. 사용자가 Google Scholar, RISS, ScienceON에서 직접 검색할 수 있도록 국문·영문 검색식을 보여 준다.
예: `(kimchi OR "fermented cabbage") AND (pH OR "lactic acid bacteria") AND storage`

## inbox PDF 처리
PDF마다:
1. 첫 1~2쪽에서 제목, 저자, 연도, 저널, DOI를 읽는다.
2. 파일 내용은 바꾸지 않는다. 파일을 `inbox/`에서 `sources/`로 **이동**한다. 이름이 이미 있으면 이동하지 말고 사용자에게 알린다.
3. 읽은 서지 정보가 불확실하면 `메모` 열에 "서지 확인 필요"라고 적는다. 지어내지 않는다.
4. 텍스트를 읽을 수 없는 PDF(스캔본)는 `메모`에 "스캔본, OCR 필요"라고 적는다.

## 중복 제거
- DOI를 소문자로 바꾸고 `https://doi.org/` 접두를 뗀 뒤 비교한다.
- DOI가 없으면 제목(소문자, 기호·공백 제거)과 연도로 비교한다.
- 중복이면 새로 추가하지 않고, 기존 행의 `found_by`에 출처를 덧붙인다.

## 엑셀 `논문목록` 시트 기록
열: `no, doi, title, year, journal, authors, found_by, PDF 상태, file, 포함, 메모`
- `found_by`: `inbox`, `사용자 목록`
- `PDF 상태`: PDF가 `sources/`에 있으면 `자동 저장` 대신 `inbox 확인`, 목록만 있고 PDF가 없으면 `inbox 필요`
- `포함`: 비워 둔다. 사용자가 고른다. 제목·초록이 연구 질문과 명백히 무관해 보이면 `메모`에 "관련성 낮음?"이라고만 적는다.

엑셀을 저장하기 전에 사용자가 그 파일을 열어 두었으면 닫아 달라고 한다.

## 마무리
- 대시보드 갱신: `python3 _shared/scripts/build_dashboard.py` (`_control/dashboard.html`을 열면 전체 상태가 보인다. Python을 못 쓰면 건너뛴다)
- `log.md`: `YYYY-MM-DD | collect | 신규 N편, 중복 M편, PDF 필요 K편 | 다음: 포함 여부 표시 후 extract`
- `handoff.md` 갱신, 엑셀 `안내` 시트의 단계 갱신
- 사용자 안내: "엑셀 `논문목록`에서 '포함' 열을 골라 주세요. PDF가 필요한 논문은 `inbox/`에 넣어 주세요. 끝나면 `/paper-study:extract`."
