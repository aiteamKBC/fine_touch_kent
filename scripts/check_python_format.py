"""Check backend formatting without Black worker processes or shared cache writes."""

import sys
import tomllib
from pathlib import Path

import black

BACKEND = Path(__file__).resolve().parents[1] / "backend"
config = tomllib.loads((BACKEND / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["black"]
mode = black.Mode(
    line_length=config.get("line-length", 88),
    target_versions={
        black.TargetVersion[value.upper()] for value in config.get("target-version", [])
    },
)
files = [BACKEND / "manage.py"]
for directory in ("apps", "config"):
    files.extend(
        path for path in (BACKEND / directory).rglob("*.py") if "migrations" not in path.parts
    )
failed = False
for path in sorted(files):
    original = path.read_text(encoding="utf-8")
    if original != black.format_str(original, mode=mode):
        print(f"Would reformat {path.relative_to(BACKEND)}")
        failed = True
print(f"Checked {len(files)} Python files.")
sys.exit(1 if failed else 0)
