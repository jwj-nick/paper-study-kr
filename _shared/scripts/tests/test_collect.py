"""collect.py 오프라인 테스트 (네트워크 없이 로컬 서버로). 사용: python3 _shared/scripts/tests/test_collect.py"""
import csv
import http.server
import os
import shutil
import sys
import tempfile
import threading
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "_shared/scripts"))
os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"
import collect  # noqa: E402

collect.GAP = {k: 0 for k in collect.GAP}
PDF = b"%PDF-1.4\n% test\n"


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/ok.pdf"):
            self.send_response(200); self.send_header("Content-Type", "application/pdf"); self.end_headers(); self.wfile.write(PDF)
        elif self.path.startswith("/blocked"):
            self.send_response(403); self.end_headers()
        else:
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(b"<html>wait</html>")

    def log_message(self, *a):
        pass


def main() -> int:
    fails = []

    def check(name, cond):
        print(("ok  " if cond else "FAIL"), name)
        if not cond:
            fails.append(name)

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"

    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / "topics/t01-x"
        for sub in ("records", "views", "sources"):
            (t / sub).mkdir(parents=True)
        shutil.copy(ROOT / "topics/_template/views/template.xlsx", t / "views/t01.xlsx")

        # 1) 정규화·중복 제거
        check("DOI 정규화", collect.norm_doi("https://doi.org/10.1/ABC") == "10.1/abc")
        papers = []
        found = [
            {"doi": "10.1/a", "title": "Kimchi A", "year": 2020, "journal": "J", "authors": "Kim A", "oa_url": f"{base}/ok.pdf", "abstract": "", "_src": "openalex"},
            {"doi": "10.1/A", "title": "Kimchi A", "year": 2020, "journal": "J", "authors": "", "oa_url": "", "abstract": "", "_src": "crossref"},
            {"doi": "", "title": "Kimchi  B!", "year": 2021, "journal": "", "authors": "Lee B", "oa_url": f"{base}/blocked", "abstract": "", "_src": "pubmed"},
            {"doi": "10.1/b", "title": "kimchi b", "year": 2021, "journal": "K", "authors": "Lee B", "oa_url": "", "abstract": "", "_src": "crossref"},
            {"doi": "10.1/c", "title": "Kimchi C", "year": 2022, "journal": "", "authors": "Park C", "oa_url": f"{base}/page.html", "abstract": "", "_src": "openalex"},
        ]
        new, dup = collect.merge(papers, found)
        check("신규 3편, 중복 2건", (new, dup) == (3, 2))
        a = next(p for p in papers if p["doi"] == "10.1/a")
        check("found_by 합치기", a["found_by"] == "openalex;crossref")
        b = next(p for p in papers if p["title"].startswith("Kimchi  B"))
        check("DOI 없는 중복을 제목으로 찾고 DOI 채우기", b["doi"] == "10.1/b")
        check("무료 PDF 상태", a["PDF 상태"] == "무료 PDF 있음")
        collect.write_all(t, papers)

        # 2) 사람이 엑셀에서 포함 선택 + 직접 행 추가
        xp = t / "views/t01.xlsx"
        wb = load_workbook(xp)
        ws = wb["논문목록"]
        head = [c.value for c in ws[1]]
        inc = head.index("포함") + 1
        for r in range(2, ws.max_row + 1):
            ws.cell(r, inc).value = "포함"
        ws.append([None, "10.9/manual", "Manual paper", 2019, "", "", "사용자 목록", "inbox 필요", "", "보류", "직접 추가"])
        wb.save(xp)
        check("oa_url 하이퍼링크", ws.cell(2, head.index("oa_url") + 1).hyperlink is not None)

        # 3) 다운로드: 성공 1, 차단 1, 웹페이지 1
        collect.cmd_download(t, None, {})
        rows = {p["doi"]: p for p in csv.DictReader((t / "records/papers.csv").open(encoding="utf-8-sig"))}
        check("직접 추가한 행 보존", rows.get("10.9/manual", {}).get("포함") == "보류")
        check("PDF 저장", rows["10.1/a"]["PDF 상태"] == "자동 저장" and (t / "sources" / rows["10.1/a"]["file"]).read_bytes() == PDF)
        check("파일 이름", rows["10.1/a"]["file"] == "a2020.pdf")
        check("차단 사유", "막음" in rows["10.1/b"]["메모"] and rows["10.1/b"]["PDF 상태"] == "inbox 필요")
        check("웹페이지 사유", "웹페이지" in rows["10.1/c"]["메모"])

        # 4) 다시 실행해도 저장된 파일은 다시 받지 않고 메모도 중복되지 않음
        collect.cmd_download(t, None, {})
        rows2 = {p["doi"]: p for p in csv.DictReader((t / "records/papers.csv").open(encoding="utf-8-sig"))}
        check("재실행 시 메모 중복 없음", rows2["10.1/b"]["메모"].count("자동 저장 안 됨") == 1)
        check("재실행 시 파일 하나", len(list((t / "sources").glob("*.pdf"))) == 1)
    srv.shutdown()
    print("모두 통과" if not fails else f"실패 {len(fails)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
