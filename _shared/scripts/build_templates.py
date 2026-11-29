"""schema.xlsx와 주제 엑셀 템플릿을 생성한다.

사용: python3 _shared/scripts/build_templates.py [저장소 루트]
엑셀을 손으로 고치지 말고, 이 스크립트의 정의를 바꾼 뒤 다시 생성한다.
(사람의 수정·승인은 생성된 주제 엑셀에서 하고, 스키마 변경은 schema-evolve가 이 정의를 갱신한다.)
"""
import sys
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

SCHEMA_VERSION = "v0.1"

# (field, 한글명, 설명, 필수, 예시)
CORE = [
    ("record_id", "레코드 ID", "주제ID-일련번호, 자동 부여", "필수", "t01-0001"),
    ("kind", "구분", "문헌 / 실험", "필수", "문헌"),
    ("doi_or_exp_id", "DOI·실험 ID", "문헌은 DOI, 실험은 실험노트 ID", "필수", "10.1016/j.foodchem.2021.000000"),
    ("sample", "시료", "식품 매트릭스와 시료 설명", "필수", "배추김치"),
    ("condition", "조건", "처리·저장 조건. '항목=값; 항목=값' 형식", "필수", "염도=2.5%; 저장온도=4°C; 저장일=15"),
    ("measure", "측정 항목", "glossary 시트의 표준 이름", "필수", "pH"),
    ("value", "값", "숫자만. 평균±SD면 평균", "필수", "4.21"),
    ("sd", "표준편차", "있을 때만", "선택", "0.05"),
    ("unit", "단위", "units 시트의 표준 표기", "필수", "-"),
    ("method", "분석법", "측정·분석 방법", "선택", "pH meter"),
    ("source_file", "출처 파일", "sources/ 안의 파일명 또는 실험노트", "필수", "kim2021.pdf"),
    ("page", "쪽", "PDF 뷰어 쪽 번호(1부터). 표·그림은 괄호", "필수", "5 (Table 2)"),
    ("quote", "원문 인용", "원문 그대로 30~200자. 표는 '행 | 열 | 값'", "필수", "Day 15 | pH | 4.21"),
    ("confidence", "확신도", "상 / 중 / 하", "필수", "상"),
    ("status", "검수 상태", "미검수 / 확인 / 수정됨", "필수", "미검수"),
    ("note", "메모", "범위, 단위 변환식, 특이사항", "선택", "범위 4.1~4.3"),
]

# 분야 프리셋: (preset, measure 표준명, 권장 condition 항목, 기본 단위)
PRESETS = [
    ("발효", "pH", "발효온도; 발효일; 염도", "-"),
    ("발효", "적정산도", "발효온도; 발효일", "% (as lactic acid)"),
    ("발효", "젖산균 수", "발효온도; 발효일; 배지", "log CFU/g"),
    ("발효", "유기산 함량", "발효일; 유기산 종류", "mg/100g"),
    ("발효", "환원당", "발효일", "mg/g"),
    ("미생물 안전", "총균수", "저장온도; 저장일; 배지", "log CFU/g"),
    ("미생물 안전", "대장균군", "저장온도; 저장일", "log CFU/g"),
    ("미생물 안전", "병원성균 검출", "균주; 접종량", "검출/불검출"),
    ("화학분석", "수분 함량", "건조법", "%"),
    ("화학분석", "염도", "측정법", "%"),
    ("화학분석", "조단백", "분석법", "%"),
    ("기능성", "총페놀 함량", "추출용매", "mg GAE/g"),
    ("기능성", "DPPH 라디칼 소거능", "시료 농도", "%"),
    ("기능성", "IC50", "분석 종류", "μg/mL"),
    ("가공·저장", "과산화물가", "저장온도; 저장일; 포장", "meq/kg"),
    ("가공·저장", "TBARS", "저장온도; 저장일; 포장", "mg MDA/kg"),
    ("가공·저장", "수분활성도", "저장일", "-"),
    ("가공·저장", "색도 L*", "저장일", "-"),
    ("가공·저장", "경도", "측정기기; 프로브", "N"),
    ("관능", "전반적 기호도", "척도; 패널 수", "점 (9점 척도)"),
    ("관능", "신맛 강도", "척도; 패널 수", "점"),
]

# 용어집: (표준명, 동의어_ko, 동의어_en)
GLOSSARY = [
    ("pH", "수소이온농도", "pH"),
    ("적정산도", "총산도; 산도", "titratable acidity; TA"),
    ("젖산균 수", "유산균 수; LAB 수", "lactic acid bacteria count; LAB"),
    ("총균수", "일반세균수; 호기성 세균수", "total viable count; TVC; total aerobic bacteria"),
    ("대장균군", "", "coliforms"),
    ("유기산 함량", "", "organic acid content"),
    ("환원당", "", "reducing sugar"),
    ("수분 함량", "수분", "moisture content"),
    ("염도", "염분", "salinity; salt content"),
    ("총페놀 함량", "총 폴리페놀", "total phenolic content; TPC"),
    ("DPPH 라디칼 소거능", "DPPH 소거활성", "DPPH radical scavenging activity"),
    ("과산화물가", "POV", "peroxide value; PV"),
    ("TBARS", "TBA가", "thiobarbituric acid reactive substances"),
    ("수분활성도", "aw", "water activity"),
    ("경도", "", "hardness"),
    ("전반적 기호도", "종합 기호도", "overall acceptability"),
]

# 단위: (표준 표기, 동의어)
UNITS = [
    ("-", "무단위"),
    ("%", "percent; g/100g"),
    ("log CFU/g", "log cfu/g; Log CFU g-1"),
    ("log CFU/mL", "log cfu/ml"),
    ("mg/100g", "mg/100 g"),
    ("mg/g", ""),
    ("mg GAE/g", "mg gallic acid equivalent/g"),
    ("meq/kg", "meq O2/kg"),
    ("mg MDA/kg", "mg malonaldehyde/kg"),
    ("μg/mL", "ug/mL; µg/ml"),
    ("N", "Newton"),
    ("°Brix", "Brix"),
    ("점", "score"),
]

# 논문목록 열 (collect.py와 같은 정의). 포함은 J열이어야 드롭다운이 맞는다.
PAPER_COLS = ["no", "doi", "title", "year", "journal", "authors", "found_by", "PDF 상태", "file", "포함", "메모",
              "oa_url", "abstract"]
PDF_STATES = ["자동 저장", "무료 PDF 있음", "inbox 필요", "inbox 확인", "없음"]

HEAD_FONT = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="1F4E78")
WRAP = Alignment(wrap_text=True, vertical="top")


def header(ws, cols, widths=None):
    ws.append(cols)
    for i, c in enumerate(ws[1], start=1):
        c.font, c.fill = HEAD_FONT, HEAD_FILL
        w = (widths or {}).get(cols[i - 1], max(10, len(str(cols[i - 1])) * 2 + 2))
        ws.column_dimensions[c.column_letter].width = w
    ws.freeze_panes = "A2"


def dropdown(ws, col_letter, options, rows=2000):
    dv = DataValidation(type="list", formula1='"' + ",".join(options) + '"', allow_blank=True)
    dv.add(f"{col_letter}2:{col_letter}{rows}")
    ws.add_data_validation(dv)


def build_schema(path: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "안내"
    for line in [
        ["schema.xlsx: 문헌·실험 공통 스키마"],
        ["core: 모든 주제가 쓰는 코어 필드 (측정값 한 행에 하나)"],
        ["presets: 분야별 권장 측정 항목. setup 인터뷰에서 필요한 것만 켠다"],
        ["glossary / units: 측정 항목·단위 표준 이름과 동의어"],
        ["changelog: 버전 이력. 변경은 '제안 → 사람 승인' 후에만 반영"],
        ["직접 수정하지 말고, 주제 엑셀의 '제안' 시트로 변경을 요청한다"],
    ]:
        ws.append(line)
    ws.column_dimensions["A"].width = 80

    ws = wb.create_sheet("meta")
    header(ws, ["key", "value"], {"key": 18, "value": 40})
    for row in [("schema_version", SCHEMA_VERSION), ("updated", date.today().isoformat()),
                ("pack", "food"), ("format", "long (측정값 한 행)")]:
        ws.append(row)

    ws = wb.create_sheet("core")
    header(ws, ["field", "한글명", "설명", "필수", "예시"],
           {"field": 16, "한글명": 14, "설명": 50, "필수": 8, "예시": 36})
    for r in CORE:
        ws.append(r)

    ws = wb.create_sheet("presets")
    header(ws, ["preset", "measure", "권장 condition", "기본 단위", "사용"],
           {"preset": 14, "measure": 22, "권장 condition": 32, "기본 단위": 20, "사용": 8})
    for r in PRESETS:
        ws.append(list(r) + [""])

    ws = wb.create_sheet("glossary")
    header(ws, ["표준명", "동의어_ko", "동의어_en"], {"표준명": 22, "동의어_ko": 30, "동의어_en": 50})
    for r in GLOSSARY:
        ws.append(r)

    ws = wb.create_sheet("units")
    header(ws, ["표준 표기", "동의어"], {"표준 표기": 18, "동의어": 40})
    for r in UNITS:
        ws.append(r)

    ws = wb.create_sheet("changelog")
    header(ws, ["version", "date", "변경 내용", "근거(lessons)", "승인자"],
           {"version": 10, "date": 12, "변경 내용": 50, "근거(lessons)": 30, "승인자": 12})
    ws.append([SCHEMA_VERSION, date.today().isoformat(), "초안: 코어 16필드, 프리셋 6분야", "-", "-"])
    wb.save(path)


def build_topic(path: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "안내"
    for line in [
        ["이 엑셀 하나로 작업합니다. 고친 내용은 /paper-study:check 를 실행하면 반영됩니다."],
        [""],
        ["1. 논문목록: '포함' 열에 포함/제외를 고릅니다. 'PDF 상태'가 inbox 필요면 PDF를 inbox/ 폴더에 넣습니다."],
        ["2. 추출값: 틀린 값을 그 칸에서 바로 고칩니다. 빨간 행(인용 불일치)과 주황 행(확신도 하)만 보면 됩니다."],
        ["3. 실험: 본인 실험값을 같은 형식으로 적습니다. source_file에는 실험노트 파일명을 적습니다."],
        ["4. 제안: Claude의 개선안을 보고 '승인' 열에 승인/거절을 고릅니다."],
        [""],
        ["현재 단계", "setup 전"],
        ["다음 할 일", "/paper-study:setup"],
    ]:
        ws.append(line)
    ws.column_dimensions["A"].width = 100

    ws = wb.create_sheet("논문목록")
    cols = PAPER_COLS
    header(ws, cols, {"title": 60, "doi": 30, "journal": 24, "authors": 24, "found_by": 18, "file": 22, "메모": 30,
                      "oa_url": 30, "abstract": 80})
    dropdown(ws, "H", PDF_STATES)
    dropdown(ws, "J", ["포함", "제외", "보류"])

    rec_cols = [c[0] for c in CORE] + ["check"]
    widths = {"sample": 18, "condition": 30, "measure": 18, "method": 16, "source_file": 18,
              "quote": 50, "note": 24, "doi_or_exp_id": 24, "check": 16}
    for name in ["추출값", "실험"]:
        ws = wb.create_sheet(name)
        header(ws, rec_cols, widths)
        letters = {c: ws.cell(row=1, column=i + 1).column_letter for i, c in enumerate(rec_cols)}
        dropdown(ws, letters["kind"], ["문헌", "실험"])
        dropdown(ws, letters["confidence"], ["상", "중", "하"])
        dropdown(ws, letters["status"], ["미검수", "확인", "수정됨"])
        last = letters["check"]
        rng = f"A2:{last}2000"
        ws.conditional_formatting.add(rng, FormulaRule(
            formula=[f'OR(LEFT(${letters["check"]}2,2)="불일",LEFT(${letters["check"]}2,2)="오류")'],
            fill=PatternFill("solid", fgColor="F8CBAD")))
        ws.conditional_formatting.add(rng, FormulaRule(
            formula=[f'${letters["confidence"]}2="하"'],
            fill=PatternFill("solid", fgColor="FFE699")))
        for row in ws.iter_rows(min_row=1, max_row=1):
            for c in row:
                c.alignment = WRAP

    ws = wb.create_sheet("제안")
    header(ws, ["no", "날짜", "유형", "제안 내용", "근거 (반복 수정 예)", "영향", "승인", "처리 결과"],
           {"제안 내용": 50, "근거 (반복 수정 예)": 40, "영향": 24, "처리 결과": 24})
    dropdown(ws, "C", ["용어 통일", "단위 표준화", "필드 추가", "필드 삭제", "추출 규칙", "프리셋"])
    dropdown(ws, "G", ["승인", "거절", "보류"])
    wb.save(path)


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    schema = root / "_shared/schema/schema.xlsx"
    topic = root / "topics/_template/views/template.xlsx"
    schema.parent.mkdir(parents=True, exist_ok=True)
    topic.parent.mkdir(parents=True, exist_ok=True)
    build_schema(schema)
    build_topic(topic)
    print(f"생성: {schema}\n생성: {topic}")


if __name__ == "__main__":
    main()
