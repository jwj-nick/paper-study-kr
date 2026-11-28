# 외부 사양 검증 기록

CLAUDE.md 원칙: 확인되지 않은 API 사양은 구현 전에 공식 문서로 검증한다.
상태: ✅ 공식 문서로 확인 / ⚠️ 일부 확인 / ❌ 미확인 (구현 전 재검증 필수)

검증일: 2026-11-28. 이 세션의 네트워크 정책 때문에 대부분의 API 문서와 API 호스트에 접속하지 못했다. ❌ 항목은 3단계(수집 구현) 전에, 네트워크 허용 후 다시 확인한다.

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

## 2. 서지·PDF API

| API | 상태 | 확인 내용 (출처) | 미확인 |
|---|---|---|---|
| Crossref | ⚠️ | `api.crossref.org/works`, 파라미터 `query`, `filter=a:b,c:d`, `rows`(최대 1000), `cursor=*` 페이징, `mailto` 파라미터(polite pool), DOI는 URL 인코딩, 속도 제한은 `X-Rate-Limit-*` 헤더로 안내 (github.com/CrossRef/rest-api-doc, 해당 문서는 deprecated 표시) | 현재 공식 문서(api.crossref.org)로 재확인 |
| OpenAlex | ❌ | 문서 호스트 접속 불가 | API 키 필수 여부와 전달 방식, 일일 한도·크레딧, OA PDF 필드 |
| Unpaywall | ❌ | 문서 호스트 접속 불가 | 엔드포인트, `email` 파라미터, 일일 한도, PDF 필드 |
| PubMed E-utilities | ❌ | 문서 호스트 접속 불가 | esearch/esummary 사용법, 속도 제한(키 유무별), DOI 추출 |
| arXiv (Pro판) | ❌ | 문서 호스트 접속 불가 | 쿼리 문법, 호출 간격, PDF 이용 조건 |
| ScienceON / KCI | ❌ | 문서 호스트 접속 불가 | 신청 절차, 토큰, 응답 형식, DOI 포함 여부 |

## 3. OKF (Open Knowledge Format) ⚠️

출처(직접 읽음): cloud.google.com/blog/products/data-analytics/how-the-open-knowledge-format-can-improve-data-sharing (2026-06-12, v0.1 발표),
github.com/GoogleCloudPlatform/knowledge-catalog/tree/main/okf (동결본, 이전 안내),
github.com/GoogleCloudPlatform/open-knowledge-format (deprecated, 이전 안내),
github.com/open-knowledge-format/open-knowledge-format SPEC.md (v0.3, 앞부분 원문·뒷부분 요약으로 확인)

- 확인: 필수 키 `type`, 선택 키 `title`·`description`·`resource`·`tags`, `sources[]`·각주 출처, `generated`·`verified`, `status`·`stale_after`, 예약 파일 `index.md`·`log.md`, 표준 md 링크만 인정, 확장 키 `x-<producer>-<name>`, type 값은 중앙 등록 없음
- 주의: Google 블로그(v0.1)와 v0.3 사이에 하위 호환이 깨진 변경 있음. 1.0 전에는 minor 버전에서도 깨질 수 있음(SPEC §12)
- 미확인: open-knowledge-format 조직의 소유 주체(Google 저장소가 후속으로 안내함), 검증 도구 `validate.py` 내용, 제3자 평가 글(dev.to 등 접속 불가)

## 4. 다음 검증에 필요한 네트워크 허용 호스트

문서: `docs.openalex.org`, `unpaywall.org`, `www.ncbi.nlm.nih.gov`, `www.crossref.org`, `info.arxiv.org`, `scienceon.kisti.re.kr`, `www.kci.go.kr`
API 실호출 테스트: `api.openalex.org`, `api.crossref.org`, `api.unpaywall.org`, `eutils.ncbi.nlm.nih.gov`, `export.arxiv.org`

참고: 실제 사용자는 Cowork(본인 PC)에서 실행하므로 이 제한은 개발 세션에만 해당한다.
