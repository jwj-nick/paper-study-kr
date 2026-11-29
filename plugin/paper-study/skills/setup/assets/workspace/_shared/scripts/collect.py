"""논문 자동 수집: OpenAlex(주력) · Crossref · PubMed 검색, DOI 중복 제거, 무료 PDF 확인·저장.

사용 (작업 폴더 루트에서):
  python3 _shared/scripts/collect.py search   topics/t01-kimchi --query "kimchi storage temperature" --from 2010 --to 2026
  python3 _shared/scripts/collect.py download topics/t01-kimchi      # '포함'으로 고른 논문의 무료 PDF 저장
  python3 _shared/scripts/collect.py sync     topics/t01-kimchi      # 엑셀 논문목록 ↔ records/papers.csv 맞추기만

API 사양은 docs/verified-specs.md 2절 (2026-11-29 공식 문서 + 실호출로 확인).
- OpenAlex: 키 없이 사용. 키가 있으면 secrets.local.yaml의 openalex_api_key 사용. 초당 10회 이하로 보냄.
- Crossref: contact_email이 있으면 mailto(Polite, 검색 초당 3회), 없으면 Public(검색 초당 1회).
- PubMed: 초당 3회 이하.
- Unpaywall: contact_email이 있을 때만, OpenAlex에 무료 PDF 정보가 없는 DOI에 한해 조회.
표준 라이브러리만 쓴다 (엑셀은 openpyxl).

정본은 records/papers.csv, 사람이 보는 곳은 엑셀 '논문목록' 시트다.
실행할 때마다 먼저 엑셀에서 사람이 고친 칸(포함, 메모, 직접 추가한 행)을 papers.csv로 가져온다.
"""
import argparse
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PAPER_COLS = ["no", "doi", "title", "year", "journal", "authors", "found_by", "PDF 상태", "file", "포함", "메모",
              "oa_url", "abstract"]
HUMAN_COLS = ["포함", "메모", "file", "PDF 상태"]  # 사람이 엑셀에서 고칠 수 있는 칸
UA = "paper-study/0.1 (research literature tool)"

# 초당 요청 간격 (문서 한도보다 여유 있게)
GAP = {"openalex": 0.15, "crossref_polite": 0.4, "crossref_public": 1.1, "pubmed": 0.4, "unpaywall": 0.2, "download": 1.0}
_last_call: dict[str, float] = {}


# ---------- 설정 ----------
def read_secrets(root: Path) -> dict:
    p = root / "_shared/secrets.local.yaml"
    out = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            m = re.match(r'^(\w+):\s*"?([^"#]*)"?', line)
            if m and m.group(2).strip():
                out[m.group(1)] = m.group(2).strip()
    return out


# ---------- HTTP ----------
def http_get(url: str, kind: str, headers: dict | None = None, timeout=30, raw=False):
    """간격을 지키며 GET. 429/5xx는 Retry-After를 지켜 최대 3번 재시도."""
    for attempt in range(4):
        wait = GAP.get(kind, 0.5) - (time.time() - _last_call.get(kind, 0))
        if wait > 0:
            time.sleep(wait)
        _last_call[kind] = time.time()
        req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                return (body, r.headers.get("Content-Type", "")) if raw else json.loads(body)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(float(e.headers.get("Retry-After") or 2 ** attempt))
                continue
            raise
        except urllib.error.URLError:
            if attempt < 3:
                time.sleep(2 ** attempt)
                continue
            raise


# ---------- 정규화 ----------
def norm_doi(d: str) -> str:
    d = (d or "").strip().lower()
    d = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", d)
    return d


def title_key(title: str, year) -> str:
    t = re.sub(r"[^0-9a-z가-힣]", "", (title or "").lower())[:120]
    return f"{t}|{year or ''}"


def paper_key(p: dict) -> str:
    return "doi:" + norm_doi(p["doi"]) if norm_doi(p.get("doi", "")) else "t:" + title_key(p.get("title"), p.get("year"))


def strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s or "").strip()


def abstract_from_index(inv: dict | None, limit=400) -> str:
    if not inv:
        return ""
    pos = sorted((i, w) for w, idxs in inv.items() for i in idxs)
    text = " ".join(w for _, w in pos)
    return text[:limit] + ("…" if len(text) > limit else "")


# ---------- 검색 ----------
def search_openalex(query, y_from, y_to, max_n, key=None):
    out, page = [], 1
    sel = "id,doi,title,publication_year,primary_location,authorships,open_access,best_oa_location,abstract_inverted_index"
    while len(out) < max_n and page <= 100:
        params = {"search": query, "per_page": min(100, max_n - len(out)), "page": page, "select": sel,
                  "filter": f"from_publication_date:{y_from}-01-01,to_publication_date:{y_to}-12-31,type:article|review"}
        if key:
            params["api_key"] = key
        d = http_get("https://api.openalex.org/works?" + urllib.parse.urlencode(params), "openalex")
        for r in d.get("results", []):
            src = ((r.get("primary_location") or {}).get("source") or {}).get("display_name", "")
            best = r.get("best_oa_location") or {}
            out.append({
                "doi": norm_doi(r.get("doi") or ""), "title": r.get("title") or "", "year": r.get("publication_year") or "",
                "journal": src or "", "authors": "; ".join(a["author"]["display_name"] for a in (r.get("authorships") or [])[:6]),
                "oa_url": best.get("pdf_url") or "", "abstract": abstract_from_index(r.get("abstract_inverted_index")),
                "_src": "openalex"})
        if len(d.get("results", [])) < params["per_page"]:
            break
        page += 1
    return out


def search_crossref(query, y_from, y_to, max_n, email=None):
    params = {"query.bibliographic": query, "rows": min(max_n, 100),
              "filter": f"from-pub-date:{y_from},until-pub-date:{y_to},type:journal-article",
              "select": "DOI,title,issued,container-title,author"}
    kind = "crossref_public"
    if email:
        params["mailto"] = email
        kind = "crossref_polite"
    d = http_get("https://api.crossref.org/works?" + urllib.parse.urlencode(params), kind)
    out = []
    for r in d.get("message", {}).get("items", []):
        year = ((r.get("issued") or {}).get("date-parts") or [[None]])[0][0]
        authors = "; ".join(f"{a.get('given', '')} {a.get('family', '')}".strip() for a in (r.get("author") or [])[:6])
        out.append({"doi": norm_doi(r.get("DOI", "")), "title": strip_tags((r.get("title") or [""])[0]),
                    "year": year or "", "journal": (r.get("container-title") or [""])[0], "authors": authors,
                    "oa_url": "", "abstract": "", "_src": "crossref"})
    return out


def search_pubmed(query, y_from, y_to, max_n, email=None):
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    common = {"db": "pubmed", "retmode": "json", "tool": "paper-study"}
    if email:
        common["email"] = email
    d = http_get(base + "esearch.fcgi?" + urllib.parse.urlencode(
        {**common, "term": query, "retmax": min(max_n, 100), "datetype": "pdat", "mindate": y_from, "maxdate": y_to}), "pubmed")
    ids = d.get("esearchresult", {}).get("idlist", [])
    if not ids:
        return []
    s = http_get(base + "esummary.fcgi?" + urllib.parse.urlencode({**common, "id": ",".join(ids)}), "pubmed")
    res, out = s.get("result", {}), []
    for uid in res.get("uids", []):
        r = res[uid]
        doi = next((a["value"] for a in r.get("articleids", []) if a.get("idtype") == "doi"), "")
        year = (re.match(r"\d{4}", r.get("pubdate", "")) or [""])[0]
        out.append({"doi": norm_doi(doi), "title": strip_tags(r.get("title", "")).rstrip("."), "year": year,
                    "journal": r.get("fulljournalname", ""), "authors": "; ".join(a["name"] for a in r.get("authors", [])[:6]),
                    "oa_url": "", "abstract": "", "_src": "pubmed"})
    return out


def openalex_oa_by_doi(dois: list[str], key=None) -> dict[str, str]:
    """DOI 묶음(최대 50개씩)으로 OpenAlex에서 무료 PDF 주소를 찾는다. 목록 조회라 비용이 거의 없다."""
    out = {}
    for i in range(0, len(dois), 50):
        chunk = dois[i:i + 50]
        params = {"filter": "doi:" + "|".join(chunk), "per_page": 100, "select": "doi,best_oa_location"}
        if key:
            params["api_key"] = key
        try:
            d = http_get("https://api.openalex.org/works?" + urllib.parse.urlencode(params), "openalex")
        except Exception:
            continue
        for r in d.get("results", []):
            url = (r.get("best_oa_location") or {}).get("pdf_url")
            if url:
                out[norm_doi(r.get("doi") or "")] = url
    return out


def unpaywall_pdf(doi, email):
    try:
        d = http_get(f"https://api.unpaywall.org/v2/{urllib.parse.quote(doi)}?email={urllib.parse.quote(email)}", "unpaywall")
    except urllib.error.HTTPError:
        return ""
    return ((d.get("best_oa_location") or {}).get("url_for_pdf")) or ""


# ---------- 엑셀 ↔ papers.csv ----------
def find_xlsx(topic: Path) -> Path | None:
    xs = [p for p in (topic / "views").glob("*.xlsx") if p.name != "template.xlsx" and not p.name.startswith("~$")
          and "_요약_" not in p.name]
    return xs[0] if len(xs) == 1 else None


def read_papers(topic: Path) -> list[dict]:
    p = topic / "records/papers.csv"
    return list(csv.DictReader(p.open(encoding="utf-8-sig"))) if p.exists() else []


def excel_rows(xp: Path) -> list[dict]:
    from openpyxl import load_workbook
    wb = load_workbook(xp, read_only=True, data_only=True)
    if "논문목록" not in wb.sheetnames:
        return []
    rows = list(wb["논문목록"].iter_rows(values_only=True))
    wb.close()
    head = [str(h) if h is not None else "" for h in rows[0]] if rows else []
    out = []
    for r in rows[1:]:
        d = {h: ("" if v is None else str(v).strip()) for h, v in zip(head, r) if h}
        if d.get("doi") or d.get("title"):
            out.append(d)
    return out


def pull_excel(topic: Path, papers: list[dict]) -> list[dict]:
    """엑셀에서 사람이 고친 칸과 직접 추가한 행을 papers에 반영한다."""
    xp = find_xlsx(topic)
    if not xp:
        return papers
    by_key = {paper_key(p): p for p in papers}
    for row in excel_rows(xp):
        k = paper_key(row)
        if k in by_key:
            for c in HUMAN_COLS:
                if c in row:
                    by_key[k][c] = row[c]
        else:
            new = {c: row.get(c, "") for c in PAPER_COLS}
            new["doi"] = norm_doi(new["doi"])
            papers.append(new)
            by_key[k] = new
    return papers


def write_all(topic: Path, papers: list[dict]):
    for i, p in enumerate(papers, 1):
        p["no"] = str(i)
    with (topic / "records/papers.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=PAPER_COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(papers)
    xp = find_xlsx(topic)
    if not xp:
        print("주의: views/에 주제 엑셀이 하나가 아니라서 엑셀은 갱신하지 않았습니다.")
        return
    from openpyxl import load_workbook
    wb = load_workbook(xp)
    ws = wb["논문목록"]
    head = [c.value for c in ws[1]]
    for c in PAPER_COLS:  # 예전 템플릿이면 빠진 열을 덧붙인다
        if c not in head:
            ws.cell(row=1, column=len(head) + 1, value=c)
            head.append(c)
    if ws.max_row > 1:
        ws.delete_rows(2, ws.max_row - 1)
    url_col = head.index("oa_url") + 1
    for p in papers:
        ws.append([int(p[h]) if h in ("no", "year") and str(p.get(h, "")).isdigit() else p.get(h, "") for h in head])
        if p.get("oa_url"):  # 클릭하면 브라우저에서 열리도록
            c = ws.cell(row=ws.max_row, column=url_col)
            c.hyperlink = p["oa_url"]
            c.style = "Hyperlink"
    wb.save(xp)


def merge(papers: list[dict], found: list[dict]) -> tuple[int, int]:
    by_key = {paper_key(p): p for p in papers}
    by_title = {title_key(p.get("title"), p.get("year")): p for p in papers}
    new = dup = 0
    for f in found:
        k = paper_key(f)
        ex = by_key.get(k) or by_title.get(title_key(f["title"], f["year"]))
        if ex:
            dup += 1
            srcs = [s for s in ex.get("found_by", "").split(";") if s]
            if f["_src"] not in srcs:
                ex["found_by"] = ";".join(srcs + [f["_src"]])
            for c in ("doi", "oa_url", "abstract", "journal", "authors"):  # 비어 있는 칸만 채운다
                if not ex.get(c) and f.get(c):
                    ex[c] = f[c]
            if ex.get("oa_url") and not ex.get("PDF 상태"):
                ex["PDF 상태"] = "무료 PDF 있음"
            continue
        p = {c: "" for c in PAPER_COLS}
        p.update({c: str(f.get(c, "")) for c in ("doi", "title", "year", "journal", "authors", "oa_url", "abstract")})
        p["found_by"] = f["_src"]
        p["PDF 상태"] = "무료 PDF 있음" if p["oa_url"] else "inbox 필요"
        papers.append(p)
        by_key[k] = p
        by_title[title_key(p["title"], p["year"])] = p
        new += 1
    return new, dup


# ---------- 명령 ----------
def cmd_search(topic: Path, a, sec: dict):
    papers = pull_excel(topic, read_papers(topic))
    email, key = sec.get("contact_email"), sec.get("openalex_api_key")
    found, report = [], []
    for src in a.sources.split(","):
        try:
            if src == "openalex":
                r = search_openalex(a.query, a.y_from, a.y_to, a.max, key)
            elif src == "crossref":
                r = search_crossref(a.query, a.y_from, a.y_to, min(a.max, 50), email)
            elif src == "pubmed":
                r = search_pubmed(a.query, a.y_from, a.y_to, min(a.max, 50), email)
            else:
                report.append(f"{src}: 알 수 없는 소스")
                continue
            report.append(f"{src}: {len(r)}건")
            found += r
        except Exception as e:  # 한 소스가 실패해도 나머지는 계속
            report.append(f"{src}: 실패 ({type(e).__name__}: {e})")
    # 무료 PDF 정보 보완: Crossref·PubMed 결과 → OpenAlex DOI 일괄 조회 → (이메일이 있으면) Unpaywall
    missing = sorted({f["doi"] for f in found if f["doi"] and not f["oa_url"] and f["_src"] != "openalex"})
    oa = openalex_oa_by_doi(missing, key) if missing else {}
    for f in found:
        if not f["oa_url"] and f["doi"] in oa:
            f["oa_url"] = oa[f["doi"]]
    if email:
        for f in found:
            if f["doi"] and not f["oa_url"] and f["_src"] != "openalex":
                f["oa_url"] = unpaywall_pdf(f["doi"], email)
    new, dup = merge(papers, found)
    write_all(topic, papers)
    free = sum(1 for p in papers if p.get("PDF 상태") == "무료 PDF 있음")
    print(" · ".join(report))
    print(f"검색 결과 {len(found)}건 → 신규 {new}편, 중복 {dup}건. 전체 {len(papers)}편 (무료 PDF 있음 {free}편)")


def safe_name(p: dict, taken: set) -> str:
    first = (p.get("authors") or "anon").split(";")[0].strip().split(" ")[-1]
    first = re.sub(r"[^A-Za-z0-9]", "", first).lower() or "paper"
    base = f"{first}{p.get('year') or ''}"
    name, i = f"{base}.pdf", 2
    while name in taken:
        name, i = f"{base}_{i}.pdf", i + 1
    return name


def cmd_download(topic: Path, a, sec: dict):
    papers = pull_excel(topic, read_papers(topic))
    src_dir = topic / "sources"
    taken = {p.name for p in src_dir.glob("*")}
    ok = fail = 0
    for p in papers:
        if p.get("포함") != "포함" or p.get("file") or not p.get("oa_url"):
            continue
        try:
            body, ctype = http_get(p["oa_url"], "download", timeout=60, raw=True)
            if not body.startswith(b"%PDF") or len(body) > 80 * 1024 * 1024:
                raise ValueError(f"PDF가 아님 ({ctype or '형식 모름'})")
            name = safe_name(p, taken)
            (src_dir / name).write_bytes(body)
            taken.add(name)
            p.update({"file": name, "PDF 상태": "자동 저장"})
            ok += 1
        except Exception as e:
            # 출판사·PMC는 프로그램의 다운로드를 막는 경우가 많다. 우회하지 않고 사람에게 링크를 넘긴다.
            if isinstance(e, urllib.error.HTTPError) and e.code in (401, 403):
                why = "출판사가 자동 다운로드를 막음"
            elif isinstance(e, ValueError):
                why = "PDF 대신 웹페이지가 열림"
            else:
                why = "접속 실패"
            p["PDF 상태"] = "inbox 필요"
            note = f"자동 저장 안 됨({why}): oa_url 링크를 눌러 받은 뒤 inbox/에 넣기"
            p["메모"] = note if not p.get("메모") or "자동 저장 안 됨" in p.get("메모", "") else f"{p['메모']} / {note}"
            fail += 1
    write_all(topic, papers)
    need = sum(1 for p in papers if p.get("포함") == "포함" and not p.get("file"))
    print(f"무료 PDF 저장 {ok}편, 실패 {fail}편. 포함 논문 중 PDF가 아직 없는 것 {need}편 (inbox/에 넣어 주세요)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["search", "download", "sync"])
    ap.add_argument("topic", type=Path)
    ap.add_argument("--query", default="")
    ap.add_argument("--from", dest="y_from", type=int, default=2010)
    ap.add_argument("--to", dest="y_to", type=int, default=2026)
    ap.add_argument("--max", type=int, default=100, help="소스당 최대 건수 (Crossref·PubMed는 50까지)")
    ap.add_argument("--sources", default="openalex,crossref")
    a = ap.parse_args()
    root = a.topic.resolve().parents[1]
    sec = read_secrets(root)
    (a.topic / "records").mkdir(exist_ok=True)
    if a.mode == "search":
        if not a.query:
            sys.exit("--query가 필요합니다")
        cmd_search(a.topic, a, sec)
    elif a.mode == "download":
        cmd_download(a.topic, a, sec)
    else:
        write_all(a.topic, pull_excel(a.topic, read_papers(a.topic)))
        print("논문목록 동기화 완료")


if __name__ == "__main__":
    main()
