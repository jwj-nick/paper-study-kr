# 외부 사양 검증 기록

CLAUDE.md 원칙: 확인되지 않은 API 사양은 구현 전에 공식 문서로 검증한다.
상태: ✅ 공식 문서로 확인 / ⚠️ 일부 확인 / ❌ 미확인 (구현 전 재검증 필수)

검증일: 2026-11-28 (플러그인), 2026-11-29 (서지 API, 네트워크 허용 후 공식 문서 + 실호출).

## 1. Cowork / Claude 플러그인 ✅

출처: code.claude.com/docs/en/plugins, plugins-reference, skills, plugins/marketplace-reference, claude.com/docs/plugins/platform-support, claude.com/docs/cowork/guide/plugins

| 항목 | 확인 내용 | 설계 반영 |
|---|---|---|
| 매니페스트 | `.claude-plugin/plugin.json`, 필수 필드는 `name`(kebab-case) | 플러그인 이름 `paper-study` |
| 스킬 위치 | `skills/<name>/SKILL.md`, frontmatter는 첫 줄부터 | 스킬 3종 + 명령용 스킬 |
| 명령 이름 | `/플러그인명:스킬명` (예: `/paper-study:collect`) | 명령 이름은 영문, 설명은 한국어 |
| 한글 명령 이름 | ❌ 문서에 명시 없음 | ASCII로 고정 |
| claude.ai·Cowork frontmatter | `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`만 허용 | 스킬은 이 6개 필드만 사용 |
| Cowork 로드 대상 | skills, commands, agents, hooks, 원격 MCP | LSP·테마·settings 사용 안 함 |
| 금지 | 최상위 `bin/` 폴더가 있으면 Cowork가 설치하지 않음 | `bin/` 없음, 스크립트는 `skills/*/scripts/` |
| 설치 | Customize > Plugins: GitHub 마켓플레이스 추가, 또는 `.zip` 업로드 | 저장소에 `marketplace.json` 제공 + zip 배포 |
| 크기 제한 | 플러그인당 200 MB, 파일 5,000개 | 샘플 PDF는 플러그인에 넣지 않음 |
| 루트 CLAUDE.md | 플러그인 루트의 CLAUDE.md는 로드되지 않음 | 규칙은 사용자 작업 폴더의 CLAUDE.md에 둠 |
| `~/.claude/skills/` | Cowork는 읽지 않음 | 반드시 플러그인으로 배포 |
| 번들 Python 실행 | ❌ Cowork 문서에 명시 없음 | 스크립트 없이도 동작하게 설계, 파일럿에서 실측 |
| 사용자 로컬 폴더 접근 | ❌ 플러그인 문서에 명시 없음 | 파일럿에서 실측 |

## 2. 서지·PDF API (2026-11-29 재검증: 공식 문서 + 실호출)

| API | 상태 | 확인 내용 | 출처 |
|---|---|---|---|
| **OpenAlex** | ✅ | 기본 URL `https://api.openalex.org`. **키 없이 사용 가능**, 무료 키는 일일 예산 10배($1/일)이고 cursor 페이징(첫 페이지 이후)에 필요. 키는 `api_key` 파라미터 또는 `Authorization: Bearer`. 비용: 단건 조회 $0, 목록 $0.0001, 검색 $0.001. 초당 요청: 키 없음 10, 무료 키 30. `per_page` 최대 100, 일반 페이징 최대 10,000건, filter의 OR 값 최대 100. 429면 `Retry-After` 후 재시도. **키 발급**: `POST /api-keys {"email"}` → 사용자가 메일 링크 클릭 시 활성화(가짜·에이전트 이름 이메일은 거부). 실호출: `search`, `filter=from_publication_date,to_publication_date,type:article`, `page=2`(키 없이 동작), `open_access.oa_url`, `best_oa_location.pdf_url/license/version`, `abstract_inverted_index`, `authorships[].author.display_name`, `primary_location.source.display_name` 확인 | help.openalex.org/how-to-use-the-api/rate-limits-and-authentication, /api-overview (2026-11-23 갱신본) |
| **Crossref** | ✅ | `api.crossref.org/works`. 인증 없음(Public), `mailto` 파라미터(Polite), Plus 키. 초당/동시: Public DOI 조회 5/1, Public 검색 1/1, **Polite DOI 조회 10/3, Polite 검색 3/3**. 429면 속도를 낮춰 재시도, 차단은 403. 실호출 헤더 `x-rate-limit-limit: 3` 확인. 검색 파라미터 `query.bibliographic`, `filter=from-pub-date,until-pub-date`, `rows`, `select` | crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/, tips-for-using-the-crossref-rest-api/ |
| **Unpaywall** | ✅ | `GET /v2/:doi?email=` (이메일 필수), 하루 100,000건 이하. 응답 `is_oa`, `oa_status`, `best_oa_location.url_for_pdf`·`url_for_landing_page`·`license`·`version`. **`/v2/search`는 2026-09-18 종료(410), 후속은 OpenAlex** (같은 팀·같은 데이터) | unpaywall.org/products/api, /data-format (브라우저 렌더링으로 확인) |
| **PubMed E-utilities** | ⚠️ | 공식 문서 페이지는 CAPTCHA로 접근 불가. 실호출로 확인: `esearch.fcgi?db=pubmed&term=&retmode=json` → `idlist`, `esummary.fcgi?db=pubmed&id=&retmode=json` → `articleids`에 `doi`·`pmc`. 응답 헤더 `x-ratelimit-limit: 3` (키 없음) | 실호출만 |
| **arXiv** (Pro판) | ✅ | 레거시 API(`export.arxiv.org/api/query`, https)는 **3초에 1회, 연결 1개**. 메타데이터는 저장·공유 가능, e-print 본문은 개인·연구 용도, 재배포는 저작권자 허락 필요 | info.arxiv.org/help/api/tou.html |
| **Europe PMC** | ✅ | REST `https://www.ebi.ac.uk/europepmc/webservices/rest` (공식 OpenAPI: `/v3/api-docs`). `GET /search?query=&format=json&resultType=core` → `pmcid`, `doi`, `license`, `fullTextUrlList`. 질의 필드 `OPEN_ACCESS:y`, `HAS_PDF:y`, `LICENSE:"cc by"`, `PUB_TYPE:"research-article"`, `PUB_YEAR:[a TO b]` 실호출 확인. **`GET /{PMCID}/fullTextXML`** 로 오픈액세스 전문(JATS XML) 수신 확인. API에 PDF 엔드포인트는 없음. 검색 결과의 PDF 링크(`europepmc.org/articles/PMC…?pdf=render`)는 Cloudflare JS 확인 페이지로 막혀 프로그램 다운로드 불가 → 우회하지 않음 | www.ebi.ac.uk/europepmc/webservices/rest/v3/api-docs, 실호출 |
| ScienceON | ❌ | API Gateway 포털만 확인, 기술 사양 페이지 미확인 → 자동 수집에서 제외, 수동 검색 안내만 | scienceon.kisti.re.kr/apigateway/ |
| KCI | ❌ | 서버가 이 IP의 접근을 거부 → 제외 | - |

### 설계 반영
- **검색 주력은 OpenAlex** (무료 PDF 정보까지 한 번에). Crossref는 보완 검색, PubMed는 선택.
- **무료 PDF 확인**: OpenAlex `best_oa_location.pdf_url` → 없으면 Unpaywall `url_for_pdf` (이메일이 있을 때).
- 키 없이 시작하고, 필요할 때만 OpenAlex 키를 발급받는다(사용자 이메일 동의 후 `POST /api-keys`).
- 키 없는 OpenAlex 일일 예산은 무료 키의 1/10 ($0.10, 검색 약 100회). 초보 사용량에는 충분하다.

## 3. OKF (Open Knowledge Format) ⚠️

출처(직접 읽음): cloud.google.com/blog/products/data-analytics/how-the-open-knowledge-format-can-improve-data-sharing (2026-06-12, v0.1 발표),
github.com/GoogleCloudPlatform/knowledge-catalog/tree/main/okf (동결본, 이전 안내),
github.com/GoogleCloudPlatform/open-knowledge-format (deprecated, 이전 안내),
github.com/open-knowledge-format/open-knowledge-format SPEC.md (v0.3, 앞부분 원문·뒷부분 요약으로 확인)

- 확인: 필수 키 `type`, 선택 키 `title`·`description`·`resource`·`tags`, `sources[]`·각주 출처, `generated`·`verified`, `status`·`stale_after`, 예약 파일 `index.md`·`log.md`, 표준 md 링크만 인정, 확장 키 `x-<producer>-<name>`, type 값은 중앙 등록 없음
- 주의: Google 블로그(v0.1)와 v0.3 사이에 하위 호환이 깨진 변경 있음. 1.0 전에는 minor 버전에서도 깨질 수 있음(SPEC §12)
- 미확인: open-knowledge-format 조직의 소유 주체(Google 저장소가 후속으로 안내함), 검증 도구 `validate.py` 내용, 제3자 평가 글(dev.to 등 접속 불가)

## 4. 개발 환경

개발 세션은 `paper-study-kr` 환경(서지 API·문서 호스트 허용)을 쓴다. 실제 사용자는 본인 PC의 Cowork에서 실행하므로 이 설정과 무관하다.
