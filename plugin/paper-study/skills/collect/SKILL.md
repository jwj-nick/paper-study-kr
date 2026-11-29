---
name: collect
description: 주제의 논문을 모아 엑셀 논문목록에 정리한다. OpenAlex·Crossref·PubMed에서 자동 검색하고 DOI로 중복을 걸러내며, 포함으로 고른 논문의 무료 PDF를 저장한다. inbox에 넣은 PDF나 DOI 목록도 등록한다. "논문 모아줘", "검색", "PDF 받아줘", "PDF 넣었어"라고 하면 이 스킬을 쓴다.
---

# collect: 논문 모으기

API 사양과 사용 한도는 `docs/verified-specs.md` 2절 기준이다 (2026-11-29 공식 문서와 실호출로 확인).

## 시작
1. `_shared/CLAUDE.md`, 주제 `CLAUDE.md`(키워드, 검색 기간, 제외 조건), `log.md` 마지막 20줄을 읽는다.
2. 활성 주제가 여러 개면 어느 주제인지 묻는다.
3. 사용자가 원하는 것을 판단한다: **검색** / **PDF 받기** / **inbox 등록**. 애매하면 묻는다.

## A. 자동 검색
1. 주제 `CLAUDE.md`의 `keywords_en`으로 영문 검색어 1~2개, `keywords_ko`로 국문 검색어 1개를 만든다.
   검색어는 핵심 단어 3~5개. OpenAlex는 제목·초록·본문을 검색하며 `AND`, `OR`, `NOT`(대문자)을 쓸 수 있다.
   예: `kimchi AND (storage OR ripening) AND (pH OR "lactic acid bacteria")`
2. 검색어를 보여 주고 "이 검색어로 찾을까요?"라고 **한 번** 묻는다.
3. 검색어마다 실행한다 (작업 폴더 루트에서):
   ```
   python3 _shared/scripts/collect.py search topics/tNN-이름 --query "검색어" --from 시작연도 --to 끝연도
   ```
   - 기본 소스: `openalex,crossref`. 미생물·건강 기능성처럼 의학 쪽 주제면 `--sources openalex,crossref,pubmed`.
   - 기본 최대: 소스당 100건(Crossref·PubMed는 50). 결과가 너무 많으면 검색어를 좁히자고 제안한다.
4. 스크립트가 하는 일: 검색 → DOI(없으면 제목+연도)로 중복 제거 → 무료 PDF 주소 확인(OpenAlex, 이메일이 있으면 Unpaywall 보완) → `records/papers.csv`와 엑셀 `논문목록` 갱신. 사람이 이미 고른 `포함`·`메모`는 유지된다.
5. **관련성 표시 (선택 도움)**: 새로 들어온 논문의 제목과 `abstract`를 읽고 `메모`에 `관련 높음: 이유` 또는 `관련 낮음?: 이유`를 한 줄로 적는다. `포함` 열은 사람이 고르므로 **채우지 않는다.**
6. 사용자 안내:
   "논문목록에 새 논문 N편을 넣었습니다 (무료 PDF M편). '포함' 열에서 포함/제외/보류를 골라 주세요. 메모에 관련성 의견을 적어 두었습니다. 다 고르면 'PDF 받아줘'라고 말씀해 주세요."

### 국내 논문
OpenAlex는 DOI가 있는 국내 학술지도 상당수 포함한다. 국문 검색어로 한 번 검색한다.
ScienceON·KCI·RISS는 자동 검색하지 않는다 (API 사양 미확인). 국문 검색식을 만들어 주고, 사용자가 직접 찾은 논문은 C절로 등록한다.

## B. 무료 PDF 받기
`포함`으로 고른 논문 중 무료 PDF 주소가 있는 것을 `sources/`에 저장한다.
```
python3 _shared/scripts/collect.py download topics/tNN-이름
```
- 저장에 실패한 논문은 `PDF 상태`가 `inbox 필요`가 되고 `메모`에 이유가 남는다. 출판사와 PubMed Central은 프로그램의 다운로드를 막는 경우가 많다. **차단을 우회하지 않는다.**
- 실패한 논문은 엑셀 `oa_url` 칸의 링크를 누르면 브라우저에서 받을 수 있다고 안내하고, 받은 PDF를 `inbox/`에 넣어 달라고 한다.
- 유료 논문은 소속 기관 구독으로 받아서 `inbox/`에 넣어 달라고 한다.

## C. inbox 등록 (PDF, DOI 목록)
PDF마다:
1. 첫 1~2쪽에서 제목, 저자, 연도, 저널, DOI를 읽는다. 불확실하면 `메모`에 "서지 확인 필요". 지어내지 않는다.
2. 파일 내용은 바꾸지 않는다. `inbox/`에서 `sources/`로 **이동**한다. 같은 이름이 있으면 이동하지 말고 알린다.
3. 논문목록에 이미 있는 논문(DOI 또는 제목)이면 그 행의 `file`을 채우고 `PDF 상태`를 `inbox 확인`으로 바꾼다. 없으면 새 행을 추가한다 (`found_by: inbox`).
4. 텍스트를 읽을 수 없는 PDF(스캔본)는 `메모`에 "스캔본, OCR 필요".
DOI 목록을 받으면 엑셀 맨 아래에 `doi`와 `found_by: 사용자 목록`만 적고 아래 명령으로 정리한다.
엑셀을 고친 뒤에는 항상 동기화한다:
```
python3 _shared/scripts/collect.py sync topics/tNN-이름
```

## OpenAlex 키 (필요할 때만)
키 없이도 하루 검색 약 100회까지 쓸 수 있어 보통은 필요 없다. 스크립트가 `daily_budget` 초과(429)를 알리거나 대량 검색이 필요할 때만:
1. "OpenAlex 무료 키를 받으면 한도가 10배가 됩니다. 키를 받으려면 이메일 주소를 OpenAlex에 보내야 합니다. 보내도 될까요?"라고 묻고 **동의를 받는다.** 이메일을 지어내지 않는다.
2. 동의하면 `POST https://api.openalex.org/api-keys`에 `{"email": "...", "agent": "Claude"}`를 보낸다.
3. 받은 키를 `_shared/secrets.local.yaml`의 `openalex_api_key`에 저장하고, "받은 메일의 링크를 누르면 키가 활성화됩니다"라고 안내한다. 활성화 전에는 키 없이 계속 쓴다.

## Python을 쓸 수 없는 환경
자동 검색과 다운로드는 하지 않는다. C절(수동 등록)만 하고, 사용자가 Google Scholar·RISS·ScienceON에서 쓸 검색식을 국문·영문으로 만들어 준다.

## 마무리
- 대시보드 갱신: `python3 _shared/scripts/build_dashboard.py` (`_control/dashboard.html`을 열면 전체 상태가 보인다. Python을 못 쓰면 건너뛴다)
- `log.md`: `YYYY-MM-DD | collect | 검색 "검색어" 신규 N편, 중복 M건, 무료 PDF K편 | 다음: 포함 여부 표시` (다운로드면 `PDF 저장 N편, 수동 M편`)
- `handoff.md` 갱신, 엑셀 `안내` 시트의 단계 갱신
- 엑셀을 저장하기 전에 사용자가 그 파일을 열어 두었으면 닫아 달라고 한다.
