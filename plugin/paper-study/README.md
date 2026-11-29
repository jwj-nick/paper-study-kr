# paper-study: 식품 연구자용 문헌·실험 연구 도우미

엑셀 하나로 논문 모으기, 값 뽑기, 원문 대조 검증, 요약 문서까지 합니다.
모든 값에 출처 논문과 쪽 번호, 원문 인용이 붙습니다.

> **자세한 사용법, 수정 방법, 문제 해결은 [GUIDE.md](GUIDE.md)** 를 보세요.

## 설치 (Claude 데스크톱 앱 · Cowork)
1. Customize > Plugins
2. 둘 중 하나
   - **Add marketplace**에 `jwj-nick/paper-study-kr` 입력 → paper-study 설치
   - **Add > Upload plugin**으로 `paper-study.zip` 업로드
3. 연구용 빈 폴더를 하나 만들어 Cowork에서 연다.

Claude Code(터미널)에서는: `/plugin install paper-study --marketplace jwj-nick/paper-study-kr`

## 사용 순서
| 순서 | 명령 | 내가 할 일 |
|---|---|---|
| 1 | `/paper-study:setup` | 질문에 답한다 (주제, 측정 항목, 키워드) |
| 2 | `/paper-study:collect` | PDF를 `inbox/`에 넣고, 엑셀 `논문목록`에서 포함/제외를 고른다 |
| 3 | `/paper-study:extract` | 엑셀 `추출값`에서 빨간·노란 행을 확인하고 고친다 |
| 4 | `/paper-study:check` (새 대화에서) | 엑셀 `제안` 시트에서 승인/거절을 고른다 |
| 5 | `/paper-study:summary` | 요약 워드 문서를 읽는다 |

처음 extract는 샘플 3편으로 시험합니다. 고친 내용을 학습해서, 다음 추출부터 같은 실수를 줄입니다.

## 알아 둘 것
- 원본 PDF는 수정하지 않습니다.
- 동시에 진행하는 주제는 3개까지입니다 (검수는 사람이 하기 때문입니다).
- 동료와는 엑셀과 `records/` 폴더를 공유합니다. PDF와 `secrets.local.yaml`은 공유하지 않습니다.
- 논문 검색은 OpenAlex·Crossref·PubMed에서 자동으로 합니다 (키 없이 시작). 국내 DB(ScienceON·KCI·RISS)는 검색식만 만들어 드립니다.
- 무료 PDF는 '포함'으로 고른 논문만 저장합니다. 출판사가 자동 다운로드를 막으면 엑셀의 링크를 눌러 받아 `inbox/`에 넣어 주세요.
