"""quote_check 회귀 테스트. 사용: python3 _shared/scripts/tests/test_quote_check.py"""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

from reportlab.pdfgen import canvas

SCRIPT = Path(__file__).resolve().parents[1] / "quote_check.py"
H = ("record_id,kind,doi_or_exp_id,sample,condition,measure,value,sd,unit,method,"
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
        c.save()
        with (t / "records/records.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(H)
            for cid, kind, val, src, page, quote, _ in CASES:
                w.writerow([f"t-{cid}", kind, "10.x", "김치", "", "pH", val, "", "-", "", src, page, quote, "상", "미검수", ""])
        subprocess.run([sys.executable, "-I", str(SCRIPT), str(t)], capture_output=True)
        got = {r["record_id"]: r["check"] for r in csv.DictReader((t / "records/check_report.csv").open(encoding="utf-8-sig"))}
    fails = [(cid, exp, got.get(f"t-{cid}")) for cid, *_, exp in CASES if got.get(f"t-{cid}") != exp]
    for f in fails:
        print("FAIL", f)
    print(f"{len(CASES) - len(fails)}/{len(CASES)} 통과")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
