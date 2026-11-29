"""sync_records 회귀 테스트. 사용: python3 _shared/scripts/tests/test_sync_records.py"""
import csv
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "_shared/scripts/sync_records.py"
FIELDS = ("record_id,kind,doi_or_exp_id,sample,condition,measure,analyte,value,value_max,flag,sd,unit,method,"
          "source_file,page,quote,confidence,status,note").split(",")


def run(mode, topic):
    r = subprocess.run([sys.executable, "-I", str(SCRIPT), mode, str(topic)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


def main() -> int:
    fails = []

    def check(name, cond):
        print(("ok  " if cond else "FAIL"), name)
        if not cond:
            fails.append(name)

    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / "t01-test"
        (t / "records").mkdir(parents=True)
        (t / "views").mkdir()
        shutil.copy(ROOT / "topics/_template/views/template.xlsx", t / "views/t01.xlsx")
        base = dict.fromkeys(FIELDS, "")
        rows = [
            dict(base, record_id="t01-0001", kind="문헌", measure="pH", value="4.20", unit="-",
                 source_file="a.pdf", page="2", quote="pH 4.20", confidence="상", status="미검수"),
            dict(base, record_id="t01-0002", kind="문헌", measure="산도", value="0.8", unit="%",
                 source_file="a.pdf", page="3", quote="TA 0.8", confidence="중", status="미검수"),
            dict(base, record_id="t01-0003", kind="실험", measure="pH", value="4.3", unit="-",
                 source_file="note1.xlsx", page="", quote="", confidence="상", status="미검수"),
        ]
        with (t / "records/records.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
        (t / "records/check_report.csv").write_text("record_id,check,detail\nt01-0001,일치,\n", encoding="utf-8-sig")

        # 예전(v0.1) 엑셀: analyte·value_max·flag 열이 없다 → to-excel이 열을 덧붙여야 함
        wb0 = load_workbook(t / "views/t01.xlsx")
        for sname in ("추출값", "실험"):
            h0 = [c.value for c in wb0[sname][1]]
            for col in sorted((h0.index(x) + 1 for x in ("analyte", "value_max", "flag")), reverse=True):
                wb0[sname].delete_cols(col)
        wb0.save(t / "views/t01.xlsx")
        run("to-excel", t)
        wb = load_workbook(t / "views/t01.xlsx")
        check("예전 엑셀에 새 열 추가", all(x in [c.value for c in wb["추출값"][1]] for x in ("analyte", "value_max", "flag")))
        ex, lab = wb["추출값"], wb["실험"]
        head = [c.value for c in ex[1]]
        check("문헌 2행이 추출값 시트로", ex.max_row == 3)
        check("실험 1행이 실험 시트로", lab.max_row == 2)
        check("check 열 채움", ex.cell(2, head.index("check") + 1).value == "일치")
        check("value는 숫자로 기록", isinstance(ex.cell(2, head.index("value") + 1).value, float))

        # 변경 없이 왕복: 가짜 수정이 없어야 함
        run("from-excel", t)
        check("왕복 시 수정 0건", not (t / "records/edits.csv").exists())

        # 사람이 수정: 0002 단위·값 수정, 0001 status 확인, 0003 삭제, 새 행 추가
        vcol, ucol, scol = head.index("value") + 1, head.index("unit") + 1, head.index("status") + 1
        ex.cell(3, vcol).value = 0.08
        ex.cell(3, ucol).value = "% (as lactic acid)"
        ex.cell(2, scol).value = "확인"
        lab.delete_rows(2, 1)
        newrow = dict(kind="문헌", doi_or_exp_id="10.x", sample="김치", measure="염도", value=2.5, unit="%",
                      source_file="a.pdf", page="4", quote="salt 2.5%", confidence="상")
        ex.append([newrow.get(h, "") for h in head])
        wb.save(t / "views/t01.xlsx")
        out = run("from-excel", t)
        recs = {r["record_id"]: r for r in csv.DictReader((t / "records/records.csv").open(encoding="utf-8-sig"))}
        edits = list(csv.DictReader((t / "records/edits.csv").open(encoding="utf-8-sig")))
        check("값 수정 반영", recs["t01-0002"]["value"] == "0.08")
        check("수정 행 status=수정됨", recs["t01-0002"]["status"] == "수정됨")
        check("사람이 확인한 status 유지", recs["t01-0001"]["status"] == "확인")
        check("삭제 행은 정본 유지", "t01-0003" in recs)
        check("삭제 요청 기록", any(e["record_id"] == "t01-0003" and "삭제" in e["after"] for e in edits))
        check("새 행 ID 부여", "t01-0004" in recs and recs["t01-0004"]["status"] == "미검수")
        check("새 행 값이 제 열에", recs["t01-0004"]["value"] == "2.5" and recs["t01-0004"]["measure"] == "염도")
        check("수정 칸 2개 기록", sum(1 for e in edits if e["field"] in ("value", "unit")) == 2)
        print(out.strip())
    print(f"{'실패 ' + str(len(fails)) if fails else '모두 통과'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
