"""JATS XML (Europe PMC 전문) → 2단 HTML. 파일럿용 PDF 원본을 만든다."""
import sys, html, re
import xml.etree.ElementTree as ET
from pathlib import Path

def txt(e):
    return "" if e is None else re.sub(r"\s+", " ", "".join(e.itertext())).strip()

def inline(e):
    # 인라인 서식 유지(sup/sub/italic)
    out = html.escape(e.text or "")
    for c in e:
        tag = c.tag.split("}")[-1]
        inner = inline(c)
        if tag in ("sup", "sub"):
            out += f"<{tag}>{inner}</{tag}>"
        elif tag in ("italic",):
            out += f"<i>{inner}</i>"
        elif tag in ("bold",):
            out += f"<b>{inner}</b>"
        elif tag in ("xref",):
            out += inner
        elif tag in ("table-wrap", "fig", "disp-formula"):
            pass
        else:
            out += inner
        out += html.escape(c.tail or "")
    return out

def table_html(tw):
    label, cap = txt(tw.find("label")), txt(tw.find("caption"))
    t = tw.find(".//table")
    body = ""
    if t is not None:
        rows = []
        for tr in t.iter("tr"):
            cells = "".join(f"<{c.tag} colspan='{c.get('colspan','1')}' rowspan='{c.get('rowspan','1')}'>{inline(c)}</{c.tag}>" for c in tr if c.tag in ("td", "th"))
            rows.append(f"<tr>{cells}</tr>")
        body = "<table>" + "".join(rows) + "</table>"
    foot = txt(tw.find("table-wrap-foot"))
    return f"<div class='tbl'><p class='cap'><b>{html.escape(label)}</b> {html.escape(cap)}</p>{body}<p class='foot'>{html.escape(foot)}</p></div>"

def sec_html(sec, level=2):
    out = ""
    title = sec.find("title")
    if title is not None:
        out += f"<h{level}>{html.escape(txt(title))}</h{level}>"
    for c in sec:
        tag = c.tag
        if tag == "p":
            out += f"<p>{inline(c)}</p>"
            for tw in c.iter("table-wrap"):
                out += table_html(tw)
            for fg in c.iter("fig"):
                out += f"<p class='fig'><b>{html.escape(txt(fg.find('label')))}</b> {html.escape(txt(fg.find('caption')))} [그림 이미지 생략]</p>"
        elif tag == "sec":
            out += sec_html(c, min(level + 1, 4))
        elif tag == "table-wrap":
            out += table_html(c)
        elif tag == "fig":
            out += f"<p class='fig'><b>{html.escape(txt(c.find('label')))}</b> {html.escape(txt(c.find('caption')))} [그림 이미지 생략]</p>"
        elif tag == "list":
            out += "<ul>" + "".join(f"<li>{inline(li.find('p') if li.find('p') is not None else li)}</li>" for li in c.findall("list-item")) + "</ul>"
    return out

def main(src, dst):
    root = ET.parse(src).getroot()
    meta = root.find(".//article-meta")
    title = txt(meta.find(".//article-title"))
    authors = "; ".join(f"{txt(n.find('surname'))} {txt(n.find('given-names'))}" for n in meta.iter("name"))[:300]
    journal = txt(root.find(".//journal-title"))
    year = txt(meta.find(".//pub-date/year"))
    doi = next((txt(a) for a in meta.iter("article-id") if a.get("pub-id-type") == "doi"), "")
    lic = txt(meta.find(".//license"))[:300]
    abstract = "".join(f"<p>{inline(p)}</p>" for p in meta.find(".//abstract").iter("p")) if meta.find(".//abstract") is not None else ""
    body = root.find(".//body")
    main_html = "".join(sec_html(s) if s.tag == "sec" else (f"<p>{inline(s)}</p>" if s.tag == "p" else "") for s in body) if body is not None else ""
    for tw in root.findall(".//floats-group/table-wrap"):
        main_html += table_html(tw)
    css = """@page{size:A4;margin:16mm 14mm} body{font:9.5pt/1.35 'Times New Roman',serif;color:#000}
    .banner{font:7.5pt sans-serif;color:#555;border-bottom:1px solid #999;margin-bottom:6px}
    h1{font-size:15pt;margin:4px 0} .meta{font-size:8.5pt;margin-bottom:6px} .abs{border:1px solid #bbb;padding:6px;margin-bottom:8px}
    .cols{column-count:2;column-gap:7mm} h2{font-size:11pt;margin:8px 0 3px} h3,h4{font-size:10pt;margin:6px 0 2px}
    p{margin:0 0 4px;text-align:justify} .tbl{column-span:all;margin:6px 0;break-inside:avoid} table{border-collapse:collapse;width:100%;font-size:7.5pt}
    td,th{border-top:1px solid #999;border-bottom:1px solid #999;padding:1px 3px;text-align:center} .cap{font-size:8.5pt} .foot{font-size:7pt;color:#333} .fig{font-size:8.5pt;font-style:italic}"""
    out = f"""<!doctype html><html><head><meta charset='utf-8'><style>{css}</style></head><body>
    <div class='banner'>Pilot copy converted from Europe PMC full text ({html.escape(lic[:120])}). Layout and page numbers differ from the publisher PDF.</div>
    <h1>{html.escape(title)}</h1><div class='meta'>{html.escape(authors)}<br>{html.escape(journal)} ({year}). doi: {html.escape(doi)}</div>
    <div class='abs'><b>Abstract</b>{abstract}</div><div class='cols'>{main_html}</div></body></html>"""
    Path(dst).write_text(out, encoding="utf-8")
    print(Path(src).stem, "|", year, "|", title[:70], "| doi", doi)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
