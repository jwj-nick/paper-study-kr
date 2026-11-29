"""저장소의 작업 폴더 원본을 플러그인 setup 스킬의 assets로 복사하고, 배포용 zip을 만든다.

사용:
  python3 tools/build_plugin.py          # assets 갱신 + dist/paper-study.zip 생성
  python3 tools/build_plugin.py --check  # assets가 원본과 같은지만 확인 (다르면 exit 1)

원본(단일 출처): 저장소 루트의 _shared/, topics/_template/, topics/t01-kimchi/(make_demo.py 생성), tools/workspace_CLAUDE.md
복사본: plugin/paper-study/skills/setup/assets/  (workspace/ = 빈 작업 폴더, examples/ = 연습용 예제. 직접 고치지 않는다)
"""
import filecmp
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin/paper-study"
ASSETS = PLUGIN / "skills/setup/assets"
DEST = ASSETS / "workspace"

# (원본, 작업 폴더 안의 경로)
FILES = [
    ("tools/workspace_CLAUDE.md", "CLAUDE.md"),
    ("_shared/CLAUDE.md", "_shared/CLAUDE.md"),
    ("_shared/config.yaml", "_shared/config.yaml"),
    ("_shared/secrets.example.yaml", "_shared/secrets.example.yaml"),
    ("_shared/schema/schema.xlsx", "_shared/schema/schema.xlsx"),
    ("_shared/scripts/quote_check.py", "_shared/scripts/quote_check.py"),
    ("_shared/scripts/sync_records.py", "_shared/scripts/sync_records.py"),
    ("_shared/scripts/build_templates.py", "_shared/scripts/build_templates.py"),
    ("_shared/scripts/build_dashboard.py", "_shared/scripts/build_dashboard.py"),
    ("_shared/scripts/collect.py", "_shared/scripts/collect.py"),
]
# (원본 폴더, assets 기준 경로). registry.md와 dashboard.html은 build_dashboard가 만들므로 넣지 않는다.
DIRS = [("topics/_template", "workspace/topics/_template"),
        ("topics/t01-kimchi", "examples/t01-kimchi")]
EMPTY_DIRS = ["_shared/library", "_control/weekly"]


def planned() -> list[tuple[Path, Path]]:
    out = [(ROOT / s, DEST / d) for s, d in FILES]
    for s, d in DIRS:
        for p in sorted((ROOT / s).rglob("*")):
            if p.is_file():
                out.append((p, ASSETS / d / p.relative_to(ROOT / s)))
    for d in EMPTY_DIRS:
        out.append((None, DEST / d / ".gitkeep"))
    return out


def check() -> int:
    bad = []
    for src, dst in planned():
        if not dst.exists():
            bad.append(f"없음: {dst.relative_to(ROOT)}")
        elif src is not None and not filecmp.cmp(src, dst, shallow=False):
            bad.append(f"다름: {dst.relative_to(ROOT)}")
    expected = {dst for _, dst in planned()}
    for p in ASSETS.rglob("*"):
        if p.is_file() and p not in expected:
            bad.append(f"남는 파일: {p.relative_to(ROOT)}")
    for b in bad:
        print(b)
    print("assets 일치" if not bad else f"assets 불일치 {len(bad)}건: python3 tools/build_plugin.py 실행")
    return 1 if bad else 0


def build():
    if ASSETS.exists():
        shutil.rmtree(ASSETS)
    for src, dst in planned():
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src is None:
            dst.touch()
        else:
            shutil.copy2(src, dst)
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    zpath = dist / "paper-study.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(PLUGIN.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                z.write(p, Path("paper-study") / p.relative_to(PLUGIN))
    print(f"assets 갱신: {ASSETS.relative_to(ROOT)}\nzip: {zpath.relative_to(ROOT)} ({zpath.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    sys.exit(check() if "--check" in sys.argv else build())
