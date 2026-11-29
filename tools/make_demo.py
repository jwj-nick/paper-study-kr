"""연습용 예제 주제를 만든다: t01-kimchi (활성, 시험 추출 단계), t02-packaging (대기).

사용: python3 tools/make_demo.py
- 논문 PDF는 **가상 논문**이다. 모든 쪽에 FICTIONAL DEMO 표시가 있고, DOI는 Crossref 테스트 접두 10.5555를 쓴다.
- 추출값에는 실제로 자주 나는 실수를 일부러 넣었다 (쪽 번호 오류, 값 오타, 단위 오류). 검수 연습용이다.
"""
import csv
import shutil
import subprocess
import sys
from pathlib import Path

from openpyxl import load_workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "topics/_template"
BANNER = "FICTIONAL DEMO PAPER - not real data - for paper-study practice only"

PAPERS = {
    "demo_park2019.pdf": [
        ["Effect of storage temperature on pH and lactic acid bacteria of baechu kimchi",
         "J.H. Park, S.Y. Kim (fictional authors). Demo Journal of Food Science, 2019.",
         "doi: 10.5555/demo.2019.001",
         "",
         "Abstract",
         "Baechu kimchi (salinity 2.5%) was stored at 4 C and 10 C for 21 days.",
         "pH decreased faster at 10 C than at 4 C."],
        ["2. Materials and methods",
         "Kimchi was prepared with 2.5% salinity and stored at 4 C or 10 C.",
         "pH was measured with a pH meter. Lactic acid bacteria (LAB) were",
         "counted on MRS agar and expressed as log CFU/g."],
        ["3. Results",
         "Table 1. pH and LAB count of kimchi during storage",
         "Day   Temp   pH     LAB (log CFU/g)",
         "Day 0   4 C   5.85   3.10",
         "Day 7   4 C   5.12   6.45",
         "Day 14  4 C   4.61   7.92",
         "Day 7   10 C  4.38   8.20",
         "Day 14  10 C  4.02   8.05"],
        ["At 10 C, titratable acidity reached 0.92% on day 14,",
         "while at 4 C it was 0.48% on day 14.",
         "Figure 2 shows the reducing sugar decline during storage."],
    ],
    "demo_choi2022.pdf": [
        ["Influence of salinity on the ripening of kimchi stored at 4 C",
         "M.K. Choi, H.J. Lee (fictional authors). Demo Food Research, 2022.",
         "doi: 10.5555/demo.2022.002",
         "",
         "Abstract",
         "Kimchi with 2.0% and 3.0% salinity was stored at 4 C for 28 days."],
        ["2. Methods",
         "pH was measured with a pH meter after homogenization.",
         "Titratable acidity was expressed as % lactic acid."],
        ["3. Results",
         "The pH of the 2.0% salinity kimchi decreased to 4.35 on day 14,",
         "whereas the 3.0% salinity kimchi showed a pH of 4.78 on day 14.",
         "On day 28, the pH values were 4.05 and 4.29, respectively."],
    ],
}

FIELDS = ("record_id,kind,doi_or_exp_id,sample,condition,measure,analyte,value,value_max,flag,sd,unit,method,"
          "source_file,page,quote,confidence,status,note").split(",")
P1, P2 = "10.5555/demo.2019.001", "10.5555/demo.2022.002"
F1, F2 = "demo_park2019.pdf", "demo_choi2022.pdf"
RECORDS = [
    # (doi, sample, condition, measure, value, unit, method, file, page, quote, conf, note)
    (P1, "배추김치", "염도=2.5%; 온도=4°C; 기간_일=0", "pH", "5.85", "-", "pH meter", F1, "3 (Table 1)", "Day 0 | 4 C | 5.85", "상", "trial-1"),
    (P1, "배추김치", "염도=2.5%; 온도=4°C; 기간_일=7", "pH", "5.21", "-", "pH meter", F1, "3 (Table 1)", "Day 7 | 4 C | 5.12", "상", "trial-1"),  # 값 오타
    (P1, "배추김치", "염도=2.5%; 온도=4°C; 기간_일=14", "pH", "4.61", "-", "pH meter", F1, "3 (Table 1)", "Day 14 | 4 C | 4.61", "상", "trial-1"),
    (P1, "배추김치", "염도=2.5%; 온도=10°C; 기간_일=7", "pH", "4.38", "-", "pH meter", F1, "3 (Table 1)", "Day 7 | 10 C | 4.38", "상", "trial-1"),
    (P1, "배추김치", "염도=2.5%; 온도=10°C; 기간_일=14", "pH", "4.02", "-", "pH meter", F1, "3 (Table 1)", "Day 14 | 10 C | 4.02", "상", "trial-1"),
    (P1, "배추김치", "염도=2.5%; 온도=4°C; 기간_일=7", "젖산균 수", "6.45", "CFU/g", "MRS agar", F1, "3 (Table 1)", "Day 7 | 4 C | 6.45", "상", "trial-1"),  # 단위 오류
    (P1, "배추김치", "염도=2.5%; 온도=4°C; 기간_일=14", "젖산균 수", "7.92", "CFU/g", "MRS agar", F1, "3 (Table 1)", "Day 14 | 4 C | 7.92", "상", "trial-1"),  # 단위 오류
    (P1, "배추김치", "염도=2.5%; 온도=10°C; 기간_일=14", "적정산도", "0.92", "% (as lactic acid)", "", F1, "3", "At 10 C, titratable acidity reached 0.92% on day 14", "상", "trial-1"),  # 쪽 오류 (실제 4쪽)
    (P1, "배추김치", "염도=2.5%; 온도=4°C; 기간_일=14", "적정산도", "0.48", "% (as lactic acid)", "", F1, "4", "while at 4 C it was 0.48% on day 14", "중", "trial-1; 조건은 앞 문장에서 이어짐"),
    (P2, "배추김치", "염도=2.0%; 온도=4°C; 기간_일=14", "pH", "4.35", "-", "pH meter", F2, "3", "The pH of the 2.0% salinity kimchi decreased to 4.35 on day 14", "상", "trial-1"),
    (P2, "배추김치", "염도=3.0%; 온도=4°C; 기간_일=14", "pH", "4.78", "-", "pH meter", F2, "3", "the 3.0% salinity kimchi showed a pH of 4.78 on day 14", "상", "trial-1"),
    (P2, "배추김치", "염도=2.0%; 온도=4°C; 기간_일=28", "pH", "4.05", "-", "pH meter", F2, "3", "On day 28, the pH values were 4.05 and 4.29, respectively.", "중", "trial-1; 'respectively' 순서 해석"),
    (P2, "배추김치", "염도=3.0%; 온도=4°C; 기간_일=28", "pH", "4.29", "-", "pH meter", F2, "3", "On day 28, the pH values were 4.05 and 4.29, respectively.", "중", "trial-1; 'respectively' 순서 해석"),
]
LAB = [  # 본인 실험값 예시 (가상)
    ("EXP-2026-01", "배추김치(자체 제조)", "염도=2.5%; 온도=4°C; 기간_일=14", "pH", "4.55", "0.04", "-", "pH meter", "실험노트_2026-01.xlsx", "", "", "상", "예제 실험값"),
]

T01_MD = """# 주제: 김치 발효·숙성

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
- 사용 스키마 버전: v0.2

## 파일
- `sources/` 원본 (읽기 전용) · `inbox/` 사용자가 넣은 PDF
- `records/records.csv` 정본 · `records/check_report.csv` 인용 대조 결과
- `views/t01.xlsx` 사용자 엑셀

## 세션 규칙
- 시작: 이 파일, `log.md` 마지막 20줄, `inbox/` 확인
- 끝: `handoff.md` 갱신, `log.md`에 한 줄 요약
- 사람의 수정은 `lessons.md`에 유형별로 기록. 같은 유형이 3번 반복되면 `제안` 시트에 규칙 승격을 제안한다.
"""

T02_MD = """# 주제: 식품 저장성·포장

공통 규칙은 `_shared/CLAUDE.md`를 따른다. 이 파일은 주제별 설정만 담는다.

> 연습용 예제 주제다 (대기 상태 예시).

- topic_id: t02
- 상태: 대기
- 연구 질문: 포장 방법(진공, MAP, 일반)이 냉장 식품의 저장 중 품질 지표 변화에 주는 영향
- keywords_ko: [포장, 진공포장, 가스치환포장, 저장성, 유통기한]
- keywords_en: [packaging, vacuum packaging, modified atmosphere packaging, shelf life, storage stability]
- 검색 기간: 2015 ~ 2026
- 제외 조건: 포장재 소재 개발만 다룬 연구
- 사용 프리셋: [가공·저장, 미생물 안전]
- 주제 전용 측정 항목: []
- 동의어 (국문↔영문): 가스치환포장=MAP
- 신뢰 기준 (저널, 연도, 시료 수): 동료 심사 논문
- 사용 스키마 버전: v0.2
"""


def make_pdf(path: Path, pages: list[list[str]]):
    c = canvas.Canvas(str(path), pagesize=A4)
    for i, lines in enumerate(pages, 1):
        c.setFont("Helvetica-Bold", 9)
        c.drawString(40, 815, BANNER)
        c.setFont("Helvetica", 11)
        y = 770
        for line in lines:
            c.drawString(50, y, line)
            y -= 18
        c.setFont("Helvetica", 9)
        c.drawString(290, 30, str(i))
        c.showPage()
    c.save()


def fresh_topic(tid: str, md: str) -> Path:
    d = ROOT / "topics" / tid
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(TPL, d)
    num = tid.split("-")[0]
    (d / "views/template.xlsx").rename(d / f"views/{num}.xlsx")
    (d / "CLAUDE.md").write_text(md, encoding="utf-8")
    return d


def main():
    t = fresh_topic("t01-kimchi", T01_MD)
    for name, pages in PAPERS.items():
        make_pdf(t / "sources" / name, pages)

    rows = []
    for i, r in enumerate(RECORDS, 1):
        doi, sample, cond, meas, val, unit, method, f, page, quote, conf, note = r
        rows.append(dict.fromkeys(FIELDS, "") | dict(
            record_id=f"t01-{i:04d}", kind="문헌", doi_or_exp_id=doi, sample=sample, condition=cond, measure=meas,
            value=val, unit=unit, method=method, source_file=f, page=page, quote=quote, confidence=conf,
            status="미검수", note=note))
    for j, r in enumerate(LAB, len(RECORDS) + 1):
        exp, sample, cond, meas, val, sd, unit, method, f, page, quote, conf, note = r
        rows.append(dict.fromkeys(FIELDS, "") | dict(
            record_id=f"t01-{j:04d}", kind="실험", doi_or_exp_id=exp, sample=sample, condition=cond, measure=meas,
            value=val, sd=sd, unit=unit, method=method, source_file=f, page=page, quote=quote, confidence=conf,
            status="미검수", note=note))
    with (t / "records/records.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    xp = t / "views/t01.xlsx"
    wb = load_workbook(xp)
    ws = wb["논문목록"]
    ws.append([1, P1, "Effect of storage temperature on pH and lactic acid bacteria of baechu kimchi (가상)",
               2019, "Demo Journal of Food Science", "Park JH; Kim SY", "inbox", "inbox 확인", F1, "포함", "가상 논문"])
    ws.append([2, P2, "Influence of salinity on the ripening of kimchi stored at 4 C (가상)",
               2022, "Demo Food Research", "Choi MK; Lee HJ", "inbox", "inbox 확인", F2, "포함", "가상 논문"])
    ws.append([3, "10.5555/demo.2024.003", "Organic acid profiles of kimchi fermented with starter cultures (가상)",
               2024, "Demo Fermentation", "Yoon S", "사용자 목록", "inbox 필요", "", None, "가상 논문"])
    guide = wb["안내"]
    for row in guide.iter_rows():
        if row[0].value == "현재 단계":
            row[1].value = "시험 추출 검수 (trial-1)"
        if row[0].value == "다음 할 일":
            row[1].value = "추출값 시트 전체 확인·수정 → 새 대화에서 /paper-study:check"
    wb.save(xp)

    (t / "log.md").write_text(
        "# log\n\n"
        "2026-11-29 | setup | 주제 생성, 인터뷰 완료 (프리셋: 발효) | 다음: collect\n"
        "2026-11-29 | collect | 신규 3편, 중복 0편, PDF 필요 1편 | 다음: 포함 여부 표시 후 extract\n"
        "2026-11-29 | extraction-trial | trial-1 시작, 샘플 2편 13행 (예제는 2편) | 다음: 엑셀 전체 검수 후 check\n",
        encoding="utf-8")
    (t / "handoff.md").write_text(
        "# handoff\n\n- 단계: 시험 추출 trial-1 검수 대기\n- 사람 할 일: 추출값 13행 전체 확인 (빨간 행 2, 노란 행 없음), 논문 3번 포함 여부\n"
        "- 다음 명령: 새 대화에서 /paper-study:check\n", encoding="utf-8")

    scripts = ROOT / "_shared/scripts"
    subprocess.run([sys.executable, "-I", str(scripts / "quote_check.py"), str(t)], check=False)
    subprocess.run([sys.executable, "-I", str(scripts / "sync_records.py"), "to-excel", str(t)], check=True)

    t2 = fresh_topic("t02-packaging", T02_MD)
    (t2 / "log.md").write_text("# log\n\n2026-11-29 | setup | 주제 생성 (대기) | 다음: 활성 주제가 끝나면 collect\n",
                               encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(scripts / "build_dashboard.py"), str(ROOT)], check=True)


if __name__ == "__main__":
    main()
