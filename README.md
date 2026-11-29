# paper-study-kr

식품 연구자용 문헌·실험 연구 시스템 (Claude Code / Cowork 기반). 시작은 `CLAUDE.md`를 본다.

## 사용자 가이드
- `plugin/paper-study/GUIDE.md`: 설치, 사용법, 엑셀 읽는 법, 수정 방법, 문제 해결, Claude 채팅으로 고치기

## 설계 문서
- `docs/design-v3.md`: 초보판·심화판 (식품, 엑셀 중심). 현재 기준 문서
- `docs/design-pro.md`: Pro판 (개인용 기술 학습·발행, md 중심). 아이디어 단계
- `docs/verified-specs.md`: 외부 API·플러그인 사양 검증 기록
- `docs/pilot-4b1.md`: 실제 논문 10편 자율 파일럿 보고서 (스키마 v0.2의 근거)

## 구조
- `plugin/paper-study/`: Cowork·Claude Code 플러그인 (스킬 8개: setup, schema-interview, collect, extract, extraction-trial, check, schema-evolve, summary)
- `.claude-plugin/marketplace.json`: GitHub 마켓플레이스 등록용
- `_shared/`, `_control/`, `topics/_template/`: 작업 폴더 원본 (플러그인 setup이 이것을 복사해 사용자 폴더를 만든다)
- `topics/t01-kimchi/`: 연습용 예제 (가상 논문 2편, 검수 연습용 실수 포함) · `topics/t02-packaging/`: 대기 주제 예시
- `_control/dashboard.html`: 주제×단계 신호등과 "오늘 내가 할 일" (자동 생성)

## 개발
```
python3 _shared/scripts/build_templates.py .        # schema.xlsx, template.xlsx 생성
python3 _shared/scripts/tests/test_quote_check.py   # 인용 대조 테스트
python3 _shared/scripts/tests/test_sync_records.py  # 엑셀↔정본 동기화 테스트
python3 _shared/scripts/tests/test_collect.py       # 논문 수집 테스트 (오프라인)
python3 tools/make_demo.py                          # 예제 주제 t01(가상 논문)·t02 생성 + 대시보드
python3 _shared/scripts/build_dashboard.py .        # _control/dashboard.html, registry.md 생성
python3 tools/build_plugin.py                       # 플러그인 assets 갱신 + dist/paper-study.zip
python3 tools/build_plugin.py --check               # assets가 원본과 같은지 확인
claude plugin validate ./plugin/paper-study
```
작업 폴더 원본을 고치면 `build_plugin.py`를 다시 실행한다. `plugin/.../assets/`는 직접 고치지 않는다.
