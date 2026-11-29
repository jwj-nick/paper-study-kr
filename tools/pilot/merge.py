"""extract_*.csv → records.csv (record_id 재부여, 원래 ID 대응표 저장)"""
import csv, sys
from pathlib import Path
t = Path(sys.argv[1])
F = "record_id,kind,doi_or_exp_id,sample,condition,measure,analyte,value,value_max,flag,sd,unit,method,source_file,page,quote,confidence,status,note".split(",")
rows, mapping, n = [], [], 0
for f in sorted((t/"records").glob("extract_PMC*.csv")):
    for r in csv.DictReader(f.open(encoding="utf-8-sig")):
        n += 1
        new = f"t01-{n:04d}"
        mapping.append({"record_id": new, "orig_id": r.get("record_id", "")})
        r = {k: (r.get(k) or "").strip() for k in F}
        r["record_id"] = new
        rows.append(r)
with (t/"records/records.csv").open("w", encoding="utf-8-sig", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=F); w.writeheader(); w.writerows(rows)
with (t/"records/id_map.csv").open("w", encoding="utf-8-sig", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["record_id", "orig_id"]); w.writeheader(); w.writerows(mapping)
print(len(rows), "rows merged")
