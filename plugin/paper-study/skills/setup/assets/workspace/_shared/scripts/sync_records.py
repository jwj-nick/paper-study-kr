"""정본(records.csv)과 주제 엑셀(views/tNN.xlsx) 동기화.

사용:
  python3 _shared/scripts/sync_records.py to-excel   topics/t01-kimchi
  python3 _shared/scripts/sync_records.py from-excel topics/t01-kimchi

to-excel   : records.csv + check_report.csv → 엑셀 '추출값'(문헌)·'실험'(실험) 시트. 다른 시트는 건드리지 않는다.
from-excel : 엑셀에서 사람이 고친 칸을 찾아 records/edits.csv에 누적하고 records.csv에 반영한다.
             값이 바뀌었는데 status가 '미검수'면 '수정됨'으로 바꾼다.
             사람이 엑셀에 새로 적은 행(record_id 없음)은 새 ID를 받아 추가된다.
             엑셀에서 지운 행은 지우지 않고 edits.csv에 '삭제 요청'으로 남긴다 (정본 보호).
엑셀 파일은 tNN.xlsx 하나를 찾아 쓴다 (template.xlsx 제외).
"""
import argparse
import csv
import sys
from datetime import date
from pathlib import Path

from openpyxl import load_workbook

FIELDS = ("record_id,kind,doi_or_exp_id,sample,condition,measure,analyte,value,value_max,flag,sd,unit,method,"
          "source_file,page,quote,confidence,status,note").split(",")
SHEETS = {"문헌": "추출값", "실험": "실험"}
EDIT_FIELDS = ["date", "by", "record_id", "field", "before", "after", "measure", "source_file"]


def find_xlsx(topic: Path) -> Path:
    cands = [p for p in (topic / "views").glob("*.xlsx")
             if p.name != "template.xlsx" and not p.name.startswith("~$")]
    if len(cands) != 1:
        sys.exit(f"views/에 주제 엑셀이 하나여야 합니다: {[p.name for p in cands]}")
    return cands[0]


def read_csv(p: Path) -> list[dict]:
    if not p.exists():
        return []
    return list(csv.DictReader(p.open(encoding="utf-8-sig")))


def write_csv(p: Path, rows: list[dict], fields: list[str], append=False):
    new = not p.exists() or not append
    with p.open("a" if append else "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerows(rows)


NUMERIC = {"value", "value_max", "sd"}


def cell_str(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def to_num(s: str):
    try:
        return float(s.replace(",", "."))
    except (ValueError, AttributeError):
        return None


def same(field: str, a: str, b: str) -> bool:
    """4.20과 4.2처럼 표기만 다른 숫자는 같은 값으로 본다 (가짜 수정 방지)."""
    if a == b:
        return True
    if field in NUMERIC:
        x, y = to_num(a), to_num(b)
        return x is not None and x == y
    return False


def sheet_rows(ws) -> list[dict]:
    head = [cell_str(c.value) for c in ws[1]]
    out = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        d = {h: cell_str(v) for h, v in zip(head, row) if h}
        if any(d.get(f) for f in FIELDS):
            out.append(d)
    return out


def to_excel(topic: Path):
    recs = read_csv(topic / "records/records.csv")
    checks = {r["record_id"]: r["check"] for r in read_csv(topic / "records/check_report.csv")}
    xp = find_xlsx(topic)
    wb = load_workbook(xp)
    for kind, sname in SHEETS.items():
        ws = wb[sname]
        head = [cell_str(c.value) for c in ws[1]]
        for f in FIELDS:  # 예전 버전 엑셀이면 새 필드 열을 덧붙인다 (스키마 v0.2: analyte, value_max, flag)
            if f not in head:
                ws.cell(row=1, column=len(head) + 1, value=f)
                head.append(f)
        if ws.max_row > 1:
            ws.delete_rows(2, ws.max_row - 1)
        for r in (r for r in recs if r.get("kind") == kind):
            vals = dict(r, check=checks.get(r["record_id"], ""))
            ws.append([(to_num(vals.get(h, "")) if h in NUMERIC and to_num(vals.get(h, "")) is not None
                        else vals.get(h, "")) for h in head])
    wb.save(xp)
    print(f"to-excel: {len(recs)}행 → {xp.name}")


def next_id(topic: Path, recs: list[dict]) -> callable:
    prefix = topic.name.split("-")[0]
    nums = [int(r["record_id"].rsplit("-", 1)[1]) for r in recs
            if r.get("record_id", "").rsplit("-", 1)[-1].isdigit()]
    counter = [max(nums, default=0)]

    def gen():
        counter[0] += 1
        return f"{prefix}-{counter[0]:04d}"
    return gen


def from_excel(topic: Path):
    rec_path = topic / "records/records.csv"
    recs = read_csv(rec_path)
    by_id = {r["record_id"]: r for r in recs}
    wb = load_workbook(find_xlsx(topic), data_only=True)
    today = date.today().isoformat()
    edits, seen, added = [], set(), 0
    new_id = next_id(topic, recs)

    for kind, sname in SHEETS.items():
        for row in sheet_rows(wb[sname]):
            rid = row.get("record_id", "")
            if not rid:
                rid = new_id()
                rec = {f: row.get(f, "") for f in FIELDS}
                rec.update(record_id=rid, kind=rec.get("kind") or kind, status=rec.get("status") or "미검수")
                recs.append(rec)
                by_id[rid] = rec
                added += 1
                edits.append({"date": today, "by": "사람(엑셀)", "record_id": rid, "field": "*", "before": "",
                              "after": "새 행", "measure": rec["measure"], "source_file": rec["source_file"]})
                seen.add(rid)
                continue
            seen.add(rid)
            rec = by_id.get(rid)
            if rec is None:
                edits.append({"date": today, "by": "사람(엑셀)", "record_id": rid, "field": "*", "before": "",
                              "after": "정본에 없는 ID (무시함)", "measure": row.get("measure", ""),
                              "source_file": row.get("source_file", "")})
                continue
            changed_value = False
            for f in FIELDS:
                if f == "record_id" or f not in row:
                    continue
                before, after = rec.get(f, ""), row.get(f, "")
                if not same(f, before, after):
                    edits.append({"date": today, "by": "사람(엑셀)", "record_id": rid, "field": f, "before": before,
                                  "after": after, "measure": rec.get("measure", ""),
                                  "source_file": rec.get("source_file", "")})
                    rec[f] = after
                    if f != "status":
                        changed_value = True
            if changed_value and rec.get("status") == "미검수":
                rec["status"] = "수정됨"

    for r in recs:
        if r["record_id"] not in seen:
            edits.append({"date": today, "by": "사람(엑셀)", "record_id": r["record_id"], "field": "*", "before": "",
                          "after": "삭제 요청 (정본 유지, 사람 확인 필요)", "measure": r.get("measure", ""),
                          "source_file": r.get("source_file", "")})

    write_csv(rec_path, recs, FIELDS)
    if edits:
        write_csv(topic / "records/edits.csv", edits, EDIT_FIELDS, append=True)
    n_field = sum(1 for e in edits if e["field"] not in ("*", "status"))
    print(f"from-excel: 수정 칸 {n_field}개, 새 행 {added}개, 기타 {len(edits) - n_field - added}건 → records/edits.csv")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["to-excel", "from-excel"])
    ap.add_argument("topic", type=Path)
    a = ap.parse_args()
    (to_excel if a.mode == "to-excel" else from_excel)(a.topic)


if __name__ == "__main__":
    main()
