"""quote_check 회귀 테스트. 사용: python3 _shared/scripts/tests/test_quote_check.py"""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

from reportlab.pdfgen import canvas

SCRIPT = Path(__file__).resolve().parents[1] / "quote_check.py"
H = ("record_id,kind,doi_or_exp_id,sample,condition,measure,analyte,value,value_max,flag,sd,unit,method,"
          "source_file,page,quote,confidence,status,note").split(",")
Q3 = "The pH decreased to 4.21 after 15 days of fermentation at 4 C."
# (id, kind, value, source_file, page, quote, 기대 판정 앞부분)
CASES = [
    ("01", "문헌", "4.21", "kim2021.pdf", "2 (Table 2)", "Day 15 | pH | 4.21", "일치"),
    ("02", "문헌", "4.21", "kim2021.pdf", "3", Q3, "일치"),
    ("03", "문헌", "4.21", "kim2021.pdf", "2", Q3, "불일치: 쪽 다름"),
    ("04", "문헌", "4.12", "kim2021.pdf", "3", Q3, "불일치: 값이 인용에 없음"),
    ("05", "문헌", "4.2", "kim2021.pdf", "3", "The pH decreased to 3.9 after 20 days", "불일치: 인용 없음"),
    ("06", "문헌", "8.35", "kim2021.pdf", "2", "Day 15 | LAB | 8.35", "일치"),
    ("07", "문헌", "4.21", "missing.pdf", "2", "x", "오류: 파일 없음"),
    ("08", "실험", "4.3", "note.xlsx", "", "", "건너뜀"),
    ("09", "문헌", "4.21", "kim2021.pdf", "3", "The pH  decreased to 4.21 after 15 day of fermentation at 4C", "일치(유사)"),
    ("10", "문헌", "4.31", "kim2021.pdf", "3", Q3.replace("4.21", "4.31"), "불일치: 인용 속 숫자가 원문에 없음"),
    ("11", "문헌", "4.210", "kim2021.pdf", "3", Q3, "일치"),
    # 파일럿 4b-1에서 나온 경우
    ("12", "문헌", "0.52", "kim2021.pdf", "4 (Table 3)", "t26 Started kimchi | Total Lactic Acid | 0.52 ± 0.04 a,A", "일치(유사)"),
    ("13", "문헌", "0.52", "kim2021.pdf", "4 (Table 3)", "t26 Unknown group | Total Lactic Acid | 0.52 ± 0.04 a,A", "불일치: 인용 없음"),
    ("14", "문헌", "18086.70", "kim2021.pdf", "4", "lactic acid increased to 18,086.70 ± 655.77 mg/kg", "일치"),
    ("15", "문헌", "1.9E6", "kim2021.pdf", "4", "decreased to 1.9 × 106 CFU/mL after 24 h", "일치"),
    ("16", "문헌", "1.9E5", "kim2021.pdf", "4", "decreased to 1.9 × 106 CFU/mL after 24 h", "불일치: 값이 인용에 없음"),
    # v0.2: '묶음행 > 행 | 상위열 > 열 | 값'
    ("21", "문헌", "0.52", "kim2021.pdf", "4 (Table 3)", "t26 > Started kimchi | Lactic Acid > Total Lactic Acid | 0.52 ± 0.04 a,A", "일치(유사)"),
    # v0.2: flag, value_max
    ("17", "문헌", "", "kim2021.pdf", "4", "CNC | Leuconostoc spp. | ND", "일치", {"flag": "ND"}),
    ("18", "문헌", "3.1", "kim2021.pdf", "4", "CNC | Leuconostoc spp. | ND", "불일치: ND인데 값이 있음", {"flag": "ND"}),
    ("19", "문헌", "4.05", "kim2021.pdf", "4", "pH ranged from 4.05 to 4.75 on day 7", "일치", {"value_max": "4.75"}),
    ("20", "문헌", "4.05", "kim2021.pdf", "4", "pH ranged from 4.05 to 4.75 on day 7", "불일치: 최댓값이 인용에 없음", {"value_max": "4.57"}),
]


def main() -> int:
    with tempfile.TemporaryDirectory() as d:
        t = Path(d)
        (t / "sources").mkdir()
        (t / "records").mkdir()
        c = canvas.Canvas(str(t / "sources/kim2021.pdf"))
        c.drawString(50, 800, "Page one: introduction about kimchi fermentation.")
        c.showPage()
        c.drawString(50, 800, "Table 2. Changes in pH during storage at 4 C")
        c.drawString(50, 780, "Day 15   pH   4.21   LAB 8.35 log CFU/g")
        c.showPage()
        c.drawString(50, 800, Q3)
        c.showPage()
        c.drawString(50, 800, "Table 3. Organic acids. Total Lactic Acid")
        c.drawString(50, 780, "t26 Control kimchi 0.40 ± 0.02 a,B Started kimchi 0.52 ± 0.04 a,A")
        c.drawString(50, 760, "lactic acid increased to 18,086.70 ± 655.77 mg/kg in 7 days.")
        c.drawString(50, 740, "Total bacteria decreased to 1.9 \u00d7 106 CFU/mL after 24 h.")
        c.drawString(50, 720, "CNC Leuconostoc spp. ND Lactobacillus spp. ND")
        c.drawString(50, 700, "pH ranged from 4.05 to 4.75 on day 7 among starter kimchi.")
        c.showPage()
        c.save()
        with (t / "records/records.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(H)
            for case in CASES:
                cid, kind, val, src, page, quote, _ = case[:7]
                extra = case[7] if len(case) > 7 else {}
                row = dict.fromkeys(H, "") | dict(record_id=f"t-{cid}", kind=kind, doi_or_exp_id="10.x", sample="김치",
                                                  measure="pH", value=val, unit="-", source_file=src, page=page,
                                                  quote=quote, confidence="상", status="미검수") | extra
                w.writerow([row[h] for h in H])
        subprocess.run([sys.executable, "-I", str(SCRIPT), str(t)], capture_output=True)
        got = {r["record_id"]: r["check"] for r in csv.DictReader((t / "records/check_report.csv").open(encoding="utf-8-sig"))}
    fails = [(c[0], c[6], got.get(f"t-{c[0]}")) for c in CASES if got.get(f"t-{c[0]}") != c[6]]
    for f in fails:
        print("FAIL", f)
    print(f"{len(CASES) - len(fails)}/{len(CASES)} 통과")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
