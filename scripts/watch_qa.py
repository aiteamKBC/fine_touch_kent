"""Rerun local checks after source changes settle; never edit application files.

Run with .qa-venv/Scripts/python.exe scripts/watch_qa.py (Ctrl+C to stop).
Use --once for one pass. Results are written to .qa/latest.json and .qa/watch.log.
Backend tests use an isolated in-memory SQLite database, not development data.
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / ".qa"
EXCLUDED = {
    "node_modules",
    "dist",
    ".venv",
    "__pycache__",
    ".ruff_cache",
    ".pytest_cache",
}
SUFFIXES = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".mjs",
    ".json",
    ".css",
    ".html",
    ".toml",
    ".txt",
}


def snapshot():
    files = {}
    for area in ("backend", "frontend"):
        for directory, folders, names in os.walk(ROOT / area):
            folders[:] = [name for name in folders if name not in EXCLUDED]
            for name in names:
                path = Path(directory) / name
                if path.suffix not in SUFFIXES or name.startswith(".env"):
                    continue
                try:
                    files[str(path.relative_to(ROOT))] = hashlib.sha256(
                        path.read_bytes()
                    ).hexdigest()
                except FileNotFoundError:
                    pass  # A file was renamed while the snapshot was being collected.
    return files


def run_checks(areas):
    env = os.environ.copy()
    env.update(
        DJANGO_SETTINGS_MODULE="config.settings.dev",
        DJANGO_SECRET_KEY="qa-only-key-not-for-production-012345678901234567890",
        DATABASE_URL="sqlite://:memory:",
        PYTHONIOENCODING="utf-8",
        BLACK_NUM_WORKERS="1",
    )
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    node = shutil.which("node")
    commands = []
    if "backend" in areas:
        commands += [
            (
                "backend",
                "Django tests (SQLite)",
                [sys.executable, "manage.py", "test", "--noinput"],
            ),
            ("backend", "Ruff", [sys.executable, "-m", "ruff", "check", "."]),
            (
                "backend",
                "Black",
                [sys.executable, str(ROOT / "scripts" / "check_python_format.py")],
            ),
        ]
    if "frontend" in areas and npm:
        commands += [
            ("frontend", task, [npm, "run", task]) for task in ("build", "lint", "format:check")
        ]
        tests = sorted((ROOT / "frontend" / "tests").glob("*.test.mjs"))
        if tests and node:
            commands.append(("frontend", "regression tests", [node, "--test", *map(str, tests)]))
    results = []
    for area, label, command in commands:
        print(f"Running {area}: {label}", flush=True)
        try:
            result = subprocess.run(
                command,
                cwd=ROOT / area,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=180,
            )
            code, output = result.returncode, result.stdout + result.stderr
        except (OSError, subprocess.TimeoutExpired) as error:
            code, output = -1, str(error)
        with (OUTPUT / "watch.log").open("a", encoding="utf-8") as log:
            log.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] {area}: {label}\n{output}\n")
        results.append({"area": area, "check": label, "exit_code": code})
        print(f"{'PASS' if code == 0 else 'FAIL'} {area}: {label}", flush=True)
    report = {"checked_at": time.time(), "areas": sorted(areas), "results": results}
    (OUTPUT / "latest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return all(result["exit_code"] == 0 for result in results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / ".gitignore").write_text("*\n", encoding="utf-8")
    previous = snapshot()
    passed = run_checks({"backend", "frontend"})
    if args.once:
        return 0 if passed else 1
    print("Watching for source changes (6-second quiet period).", flush=True)
    while True:
        time.sleep(3)
        current = snapshot()
        if current == previous:
            continue
        time.sleep(6)
        if snapshot() != current:
            continue
        changed = [
            name
            for name in current.keys() | previous.keys()
            if current.get(name) != previous.get(name)
        ]
        areas = {Path(name).parts[0] for name in changed}
        previous = current
        print("Changed: " + ", ".join(sorted(changed)), flush=True)
        run_checks(areas)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("QA watcher stopped.", flush=True)
