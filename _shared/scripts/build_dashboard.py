"""작업 폴더의 파일을 읽어 _control/dashboard.html과 _control/registry.md를 자동 생성한다.

사용: python3 _shared/scripts/build_dashboard.py [작업 폴더 루트]
사람이 손으로 갱신하지 않는다. setup·collect·extract·check·summary가 끝날 때마다 실행한다.

신호등 (단계별)
  초록 = 완료, 노랑 = 사람 차례(검수·선택 필요), 빨강 = 막힘(오류), 회색 = 시작 전
"""
import csv
import html
import re
import sys
from datetime import datetime
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None
try:
    from openpyxl import load_workbook
except ImportError:
    load_workbook = None

STAGES = ["수집", "추출", "검수", "요약"]
COLORS = {"green": "완료", "yellow": "내 차례", "red": "막힘", "gray": "시작 전"}


def read_csv(p: Path) -> list[dict]:
    return list(csv.DictReader(p.open(encoding="utf-8-sig"))) if p.exists() else []


def read_config(root: Path) -> dict:
    p = root / "_shared/config.yaml"
    if not p.exists():
        return {}
    text = p.read_text(encoding="utf-8")
    if yaml:
        return yaml.safe_load(text) or {}
    cfg = {}
    for line in text.splitlines():
        m = re.match(r"^(\w+):\s*([^#]*)", line)
        if m:
            cfg[m.group(1)] = m.group(2).strip()
    return cfg


def topic_meta(tdir: Path) -> dict:
    text = (tdir / "CLAUDE.md").read_text(encoding="utf-8") if (tdir / "CLAUDE.md").exists() else ""
    name = re.search(r"^# 주제:\s*(.+)$", text, re.M)
    state = re.search(r"^- 상태:\s*(\S+)", text, re.M)
    st = state.group(1) if state else "대기"
    return {"name": name.group(1).strip() if name else tdir.name,
            "state": st if st in ("대기", "활성", "완료") else "대기"}


def log_lines(tdir: Path) -> list[str]:
    p = tdir / "log.md"
    if not p.exists():
        return []
    return [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if re.match(r"^\d{4}-\d{2}-\d{2} \|", l.strip())]


def excel_stats(tdir: Path) -> dict:
    out = {"papers": 0, "included": 0, "undecided": 0, "need_pdf": 0, "proposals": 0}
    xs = [p for p in (tdir / "views").glob("*.xlsx") if p.name != "template.xlsx" and not p.name.startswith("~$")]
    if not xs or load_workbook is None:
        return out
    wb = load_workbook(xs[0], read_only=True, data_only=True)
    if "논문목록" in wb.sheetnames:
        rows = list(wb["논문목록"].iter_rows(values_only=True))
        head = list(rows[0]) if rows else []
        for r in rows[1:]:
            d = dict(zip(head, r))
            if not (d.get("doi") or d.get("title")):
                continue
            out["papers"] += 1
            inc = d.get("포함")
            out["included"] += inc == "포함"
            out["undecided"] += not inc
            out["need_pdf"] += inc != "제외" and d.get("PDF 상태") == "inbox 필요"
    if "제안" in wb.sheetnames:
        rows = list(wb["제안"].iter_rows(values_only=True))
        head = list(rows[0]) if rows else []
        for r in rows[1:]:
            d = dict(zip(head, r))
            if d.get("제안 내용") and not d.get("승인"):
                out["proposals"] += 1
    wb.close()
    return out


def topic_status(tdir: Path) -> dict:
    meta = topic_meta(tdir)
    recs = read_csv(tdir / "records/records.csv")
    checks = {}
    for r in read_csv(tdir / "records/check_report.csv"):
        checks[r["record_id"]] = r["check"]  # 같은 ID가 여러 줄이면 마지막 줄
    xl = excel_stats(tdir)
    logs = log_lines(tdir)
    lit = [r for r in recs if r.get("kind") == "문헌"]
    unreviewed = sum(r.get("status") == "미검수" for r in recs)
    mismatch = sum(1 for r in lit if checks.get(r["record_id"], "").startswith("불일치"))
    errors = sum(1 for r in lit if checks.get(r["record_id"], "").startswith("오류"))
    extracted_files = {r.get("source_file") for r in lit}
    trial_passed = any("extraction-trial | 통과" in l for l in logs)
    summaries = sorted((tdir / "views").glob("*_요약_*"))
    rec_mtime = (tdir / "records/records.csv").stat().st_mtime if (tdir / "records/records.csv").exists() else 0

    s = {}
    # 수집
    if xl["papers"] == 0:
        s["수집"] = ("gray", "논문 없음")
    elif xl["undecided"] or xl["need_pdf"]:
        s["수집"] = ("yellow", f"포함 선택 {xl['undecided']} · PDF 필요 {xl['need_pdf']}")
    else:
        s["수집"] = ("green", f"{xl['papers']}편 (포함 {xl['included']})")
    # 추출
    if not lit:
        s["추출"] = ("gray", "시작 전")
    elif not trial_passed:
        s["추출"] = ("yellow", f"시험 추출 중 · {len(lit)}행")
    elif xl["included"] and len(extracted_files) < xl["included"]:
        s["추출"] = ("yellow", f"{len(extracted_files)}/{xl['included']}편")
    else:
        s["추출"] = ("green", f"{len(extracted_files)}편 · {len(lit)}행")
    # 검수
    if not recs:
        s["검수"] = ("gray", "시작 전")
    elif errors:
        s["검수"] = ("red", f"오류 {errors}행 (파일·텍스트)")
    elif mismatch or unreviewed or xl["proposals"]:
        parts = [f"빨간 행 {mismatch}"] if mismatch else []
        parts += [f"미검수 {unreviewed}"] if unreviewed else []
        parts += [f"제안 {xl['proposals']}"] if xl["proposals"] else []
        s["검수"] = ("yellow", " · ".join(parts))
    else:
        s["검수"] = ("green", f"{len(recs)}행 확인")
    # 요약
    if not summaries:
        s["요약"] = ("gray", "없음")
    elif summaries[-1].stat().st_mtime < rec_mtime:
        s["요약"] = ("yellow", "새 값 반영 필요")
    else:
        s["요약"] = ("green", summaries[-1].name)

    todo = []
    if xl["undecided"]:
        todo.append(f"논문목록에서 포함/제외 고르기 {xl['undecided']}편")
    if xl["need_pdf"]:
        todo.append(f"PDF를 inbox/에 넣기 {xl['need_pdf']}편")
    trial_rows = sum(1 for r in lit if "trial-" in r.get("note", "") and r.get("status") == "미검수")
    if trial_rows and not trial_passed:
        todo.append(f"시험 추출 {trial_rows}행 전체 확인 (빨간 행 {mismatch}) → 새 대화에서 check")
    elif mismatch:
        todo.append(f"추출값의 빨간 행 확인 {mismatch}행")
    if xl["proposals"]:
        todo.append(f"제안 시트에서 승인/거절 {xl['proposals']}건")
    last = logs[-1] if logs else ""
    nxt = last.split("|")[-1].strip() if last.count("|") >= 3 else ""
    nxt = re.sub(r"^다음\s*:\s*", "", nxt)
    return {"id": tdir.name, **meta, "stages": s, "todo": todo, "last": last, "next": nxt,
            "rows": len(recs), "unreviewed": unreviewed}


def render_html(cfg: dict, topics: list[dict], now: str) -> str:
    e = html.escape
    active = [t for t in topics if t["state"] == "활성"]
    todo_items = "".join(
        f"<li><b>{e(t['id'])}</b> {e(x)}</li>" for t in active for x in t["todo"]) or "<li>지금 할 일이 없습니다.</li>"
    head = "".join(f"<th>{e(x)}</th>" for x in STAGES)
    body = ""
    for t in topics:
        cells = "".join(
            f'<td><span class="dot {c}" title="{COLORS[c]}"></span><span class="txt">{e(txt)}</span></td>'
            for c, txt in (t["stages"][x] for x in STAGES))
        body += (f'<tr class="{"dim" if t["state"] != "활성" else ""}"><th scope="row"><div class="tid">{e(t["id"])}</div>'
                 f'<div class="tname">{e(t["name"])}</div><div class="tstate">{e(t["state"])}</div></th>{cells}</tr>')
    cards = "".join(
        f'<section class="card"><h3>{e(t["id"])} · {e(t["name"])}</h3>'
        f'<p><span class="k">다음</span>{e(t["next"] or "-")}</p>'
        f'<p><span class="k">최근</span><code>{e(t["last"] or "기록 없음")}</code></p></section>'
        for t in topics)
    legend = "".join(f'<span><span class="dot {c}"></span>{v}</span>' for c, v in COLORS.items())
    over = len(active) > 3
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>연구 대시보드</title>
<style>
:root{{--bg:#f7f7f5;--fg:#1d1d1f;--mut:#6b6b70;--card:#fff;--line:#e3e3e0;--green:#2e9d5b;--yellow:#e0a800;--red:#d64545;--gray:#b9b9bd;--accent:#1f4e78}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#151517;--fg:#ececee;--mut:#9a9aa0;--card:#1f1f22;--line:#333338;--gray:#55555b;--accent:#8fb8e0}}}}
:root[data-theme="dark"]{{--bg:#151517;--fg:#ececee;--mut:#9a9aa0;--card:#1f1f22;--line:#333338;--gray:#55555b;--accent:#8fb8e0}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif}}
main{{max-width:1040px;margin:0 auto;padding:24px 16px 48px}}
h1{{font-size:22px;margin:0 0 4px}}.meta{{color:var(--mut);font-size:13px;margin-bottom:20px}}
h2{{font-size:16px;margin:28px 0 10px}}
.todo{{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--yellow);border-radius:8px;padding:12px 16px}}
.todo ul{{margin:0;padding-left:18px}}.warn{{color:var(--red);font-weight:600}}
.wrap{{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:8px}}
table{{border-collapse:collapse;width:100%;min-width:620px}}
th,td{{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
thead th{{font-size:13px;color:var(--mut);font-weight:600}}tbody tr:last-child>*{{border-bottom:0}}
.tid{{font-weight:700}}.tname{{font-weight:400}}.tstate{{font-size:12px;color:var(--mut)}}
tr.dim{{opacity:.55}}
.dot{{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:8px;vertical-align:-1px}}
.dot.green{{background:var(--green)}}.dot.yellow{{background:var(--yellow)}}.dot.red{{background:var(--red)}}.dot.gray{{background:var(--gray)}}
.txt{{font-size:13px}}.legend{{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--mut);margin-top:8px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 16px}}
.card h3{{font-size:15px;margin:0 0 8px}}.card p{{margin:4px 0;font-size:13px}}
.k{{display:inline-block;min-width:36px;color:var(--mut)}}code{{font-size:12px;word-break:break-all}}
</style></head><body><main>
<h1>연구 대시보드</h1>
<div class="meta">생성 {e(now)} · 판 {e(str(cfg.get("level", "basic")))} · 스키마 {e(str(cfg.get("schema_version", "-")))} · 활성 주제 <span class="{"warn" if over else ""}">{len(active)}/3</span>{" (3개 초과)" if over else ""}</div>
<h2>오늘 내가 할 일</h2>
<div class="todo"><ul>{todo_items}</ul></div>
<h2>주제 × 단계</h2>
<div class="wrap"><table><thead><tr><th>주제</th>{head}</tr></thead><tbody>{body}</tbody></table></div>
<div class="legend">{legend}</div>
<h2>주제별 상태</h2>
<div class="cards">{cards}</div>
</main></body></html>
"""


def render_registry(topics: list[dict], now: str) -> str:
    lines = [f"# registry (자동 생성 {now}, 직접 고치지 않음)", "",
             "| 주제 | 상태 | " + " | ".join(STAGES) + " | 다음 할 일 | 마지막 기록 |",
             "| --- | --- | " + " | ".join("---" for _ in STAGES) + " | --- | --- |"]
    icon = {"green": "🟢", "yellow": "🟡", "red": "🔴", "gray": "⚪"}
    for t in topics:
        cells = " | ".join(f"{icon[c]} {txt}" for c, txt in (t["stages"][x] for x in STAGES))
        last = t["last"].split("|")[0].strip() if t["last"] else "-"
        lines.append(f"| {t['id']} {t['name']} | {t['state']} | {cells} | {t['next'] or '-'} | {last} |")
    return "\n".join(lines) + "\n"


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    cfg = read_config(root)
    tdirs = sorted(p for p in (root / "topics").glob("t[0-9]*") if p.is_dir())
    topics = [topic_status(t) for t in tdirs]
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    (root / "_control").mkdir(exist_ok=True)
    (root / "_control/dashboard.html").write_text(render_html(cfg, topics, now), encoding="utf-8")
    (root / "_control/registry.md").write_text(render_registry(topics, now), encoding="utf-8")
    print(f"대시보드: {len(topics)}개 주제 → _control/dashboard.html, registry.md")


if __name__ == "__main__":
    main()
