#!/usr/bin/env python3
"""tw-agro-db 統一 Native CLI 薄層入口，轉發至 src/cli/agrodb_cli.py。"""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "cli"))

if __name__ == "__main__":
    runpy.run_path(str(ROOT / "src" / "cli" / "agrodb_cli.py"), run_name="__main__")
