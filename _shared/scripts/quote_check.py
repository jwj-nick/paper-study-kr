"""원문 인용 대조: records.csv의 각 행이 원문 PDF와 맞는지 확인한다.

사용: python3 _shared/scripts/quote_check.py topics/t01-kimchi [--records records/records.csv]

확인 항목
  1. quote가 source_file의 page에 있는가 (정확 일치 → 유사 일치 순)
  2. 그 쪽에 없으면 다른 쪽에 있는가 (쪽 번호 오류 탐지)
  3. quote 속 숫자가 모두 원문 쪽에 있는가 (유사 일치로 숫자가 바뀐 인용 차단)
  4. value(와 value_max)가 quote 안에 있는가. flag=ND면 값이 비어 있고 인용에 ND 표시가 있는가

원본과 records.csv는 수정하지 않는다. 결과는 records/check_report.csv에 쓴다.
표준 라이브러리 + pypdf만 쓴다 (pdfplumber가 있으면 텍스트가 빈 쪽에 보조로 쓴다).
"""
import argparse
import csv
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

FUZZY_OK = 0.90

_page_cache: dict[Path, list[str]] = {}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"-\s*\n\s*", "", s)               # 줄 끝 하이픈 연결
    s = s.replace("−", "-").replace("–", "-").replace("—", "-")
    s = s.replace("+/-", "±").replace("+-", "±")
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


def pdf_pages(path: Path) -> list[str]:
    if path in _page_cache:
        return _page_cache[path]
    from pypdf import PdfReader
    pages = [p.extract_text() or "" for p in PdfReader(str(path)).pages]
    if any(not t.strip() for t in pages):
        try:
            import pdfplumber
            with pdfplumber.open(str(path)) as pdf:
                pages = [t if t.strip() else (pdf.pages[i].extract_text() or "")
                         for i, t in enumerate(pages)]
        except ImportError:
            pass
    _page_cache[path] = [norm(t) for t in pages]
    return _page_cache[path]


def fuzzy_in(needle: str, hay: str) -> float:
    """hay 안에서 needle과 가장 비슷한 구간의 유사도 (0~1)."""
    if not needle or not hay:
        return 0.0
    if needle in hay:
        return 1.0
    n = len(needle)
    step = max(1, n // 4)
    best = 0.0
    for i in range(0, max(1, len(hay) - n + 1), step):
        r = SequenceMatcher(None, needle, hay[i:i + n]).ratio()
        if r > best:
            best = r
            if best >= 0.99:
                break
    return best


def label_score(label: str, page_text: str) -> float:
    """표 머리글 조각. 다단 머리글은 추출자가 여러 칸을 이어 적으므로('t0 Started kimchi', 'pH Control')
    구절이 그대로 없으면 단어마다 따로 찾는다. 단어가 모두 그 쪽에 있으면 통과."""
    s = fuzzy_in(label, page_text)
    if s >= FUZZY_OK:
        return s
    words = [w for w in re.split(r"[\s()/,;:>]+", label) if w]  # '>'는 v0.2 다단 머리글 구분자
    if words and all(w in page_text for w in words):
        return FUZZY_OK
    return s


def quote_score(quote: str, page_text: str) -> float:
    """표 인용('행 | 열 | 값')은 조각별로, 일반 인용은 통째로 비교한다.
    마지막 조각(값 칸)은 구절 그대로 있어야 하고, 앞 조각(머리글)은 단어 단위로도 인정한다."""
    q = norm(quote)
    if " | " in q:
        parts = [p.strip() for p in q.split("|") if p.strip()]
        if not parts:
            return 0.0
        scores = [label_score(p, page_text) for p in parts[:-1]] + [fuzzy_in(parts[-1], page_text)]
        return min(scores)
    return fuzzy_in(q, page_text)


def number_forms(value: str) -> list[str]:
    v = (value or "").strip().replace(",", ".")
    try:
        f = float(v)
    except ValueError:
        return [norm(value)]
    # 같은 수를 나타내는 표기만 허용 (4.2 = 4.20). 반올림 형태(4.2 → 4)는 허용하지 않는다.
    forms = {v}
    for d in range(0, 4):
        x = f"{f:.{d}f}"
        if float(x) == f:
            forms.add(x)
    forms |= {x.replace(".", ",") for x in list(forms)}
    return [x for x in forms if x]


NUM_RE = re.compile(r"(?<![\d.,])\d+(?:[.,]\d+)?(?![\d])")


def numbers_missing(quote: str, page_text: str) -> list[str]:
    """인용 속 숫자 중 원문 쪽에 없는 것. 유사 일치가 바뀐 숫자를 통과시키지 않게 한다."""
    page_nums = set(NUM_RE.findall(page_text))
    return [n for n in NUM_RE.findall(norm(quote)) if n not in page_nums]


def value_in_quote(value: str, quote: str) -> bool:
    q = norm(quote)
    q = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", q)  # 천 단위 쉼표 (18,086.70)
    for form in number_forms(value):
        if re.search(rf"(?<![\d.]){re.escape(form)}(?![\d])", q):
            return True
    # 지수 표기: value 1.9E6 ↔ 원문 '1.9 × 10^6' (PDF 텍스트에서 위첨자가 '106'으로 붙는다)
    m = re.fullmatch(r"\s*([\d.]+)\s*[eE]\s*([+-]?\d+)\s*", value or "")
    if m:
        mant, exp = m.group(1), str(int(m.group(2)))
        if re.search(rf"(?<![\d.]){re.escape(mant)}\s*[×x*]\s*10\s*\^?\s*{re.escape(exp)}(?!\d)", q):
            return True
    return False


def parse_page(page: str) -> int | None:
    m = re.match(r"\s*(\d+)", page or "")
    return int(m.group(1)) if m else None


def check_row(row: dict, sources: Path) -> tuple[str, str]:
    if row.get("kind") == "실험":
        return "건너뜀", "실험 레코드는 실험노트로 사람이 확인"
    src = sources / (row.get("source_file") or "")
    if not row.get("source_file") or not src.is_file():
        return "오류: 파일 없음", str(src)
    if src.suffix.lower() != ".pdf":
        return "건너뜀", "PDF가 아님 (사람이 확인)"
    page = parse_page(row.get("page", ""))
    quote = row.get("quote", "")
    if page is None or not quote.strip():
        return "불일치: 쪽·인용 누락", ""
    pages = pdf_pages(src)
    if not any(pages):
        return "오류: 텍스트 없음", "스캔 PDF로 보임 (OCR 필요)"
    if not 1 <= page <= len(pages):
        return "불일치: 쪽 범위 초과", f"PDF는 {len(pages)}쪽"

    score = quote_score(quote, pages[page - 1])
    if score < FUZZY_OK:
        best = max(range(len(pages)), key=lambda i: quote_score(quote, pages[i]))
        best_score = quote_score(quote, pages[best])
        if best_score >= FUZZY_OK:
            return "불일치: 쪽 다름", f"{best + 1}쪽에서 발견 (유사도 {best_score:.2f})"
        return "불일치: 인용 없음", f"최고 유사도 {max(score, best_score):.2f}"
    missing = numbers_missing(quote, pages[page - 1])
    if missing:
        return "불일치: 인용 속 숫자가 원문에 없음", ", ".join(missing)
    flag = (row.get("flag") or "").strip().upper()
    if flag == "ND":
        if (row.get("value") or "").strip():
            return "불일치: ND인데 값이 있음", f"value={row.get('value')}"
        if not re.search(r"\bnd\b|not detected|검출되지|불검출", norm(quote)):
            return "불일치: 인용에 ND 표시 없음", ""
    elif not value_in_quote(row.get("value", ""), quote):
        return "불일치: 값이 인용에 없음", f"value={row.get('value')}"
    vmax = (row.get("value_max") or "").strip()
    if vmax and not value_in_quote(vmax, quote):
        return "불일치: 최댓값이 인용에 없음", f"value_max={vmax}"
    return ("일치" if score >= 0.999 else "일치(유사)"), f"유사도 {score:.2f}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("topic", type=Path)
    ap.add_argument("--records", default="records/records.csv")
    ap.add_argument("--out", default="records/check_report.csv")
    a = ap.parse_args()

    rec_path = a.topic / a.records
    rows = list(csv.DictReader(rec_path.open(encoding="utf-8-sig")))
    results = []
    for row in rows:
        try:
            res, detail = check_row(row, a.topic / "sources")
        except Exception as e:  # 손상된 PDF 등. 한 행 때문에 전체가 멈추지 않게 한다
            res, detail = "오류: 읽기 실패", f"{type(e).__name__}: {e}"
        results.append({"record_id": row.get("record_id", ""), "check": res, "detail": detail})

    out = a.topic / a.out
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["record_id", "check", "detail"])
        w.writeheader()
        w.writerows(results)

    counts: dict[str, int] = {}
    for r in results:
        key = r["check"].split(":")[0]
        counts[key] = counts.get(key, 0) + 1
    print(f"{len(results)}행 확인 → {out}")
    for k, v in sorted(counts.items()):
        print(f"  {k}: {v}")
    return 1 if any(r["check"].startswith(("불일치", "오류")) for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
