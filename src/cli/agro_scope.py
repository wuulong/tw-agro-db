#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[metadata]
name: agro_scope.py
title: 農業開放大數據引擎 (tw-agro-db / GOV-A19) 6-Tab 終端互動瞄準鏡
description: 遵循 tui-scope-architect 與 CGS v2.6 規範，支援 0~5 分頁直達、w 鍵子模組切換、--snapshot 與協議 A/B 資產跳轉。
category: cli
spec: scripts/specs/agro_scope.spec.md
cgs_version: 2.6
"""

import argparse
import json
import os
import sqlite3
import subprocess
import sys
import termios
import tty
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

__cli_spec_version__ = "2.6"
__version__ = "1.0.0"

REPO_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = REPO_ROOT / "db" / "agro.db"

TAB_CONFIG: Dict[str, Tuple[str, List[str]]] = {
    "0": ("0:農業雷達", []),
    "1": ("1:A10農糧", ["a10", "a11", "a12", "a13", "a14"]),
    "2": ("2:A20漁業", ["a20", "a21"]),
    "3": ("3:A30畜牧", ["a30", "a31"]),
    "4": ("4:A40林業", ["a40", "a41"]),
    "5": ("5:A50水保", ["a50"]),
}


def read_key() -> str:
    """以 raw 模式讀取單一按鍵，結束後立即還原終端設定。"""
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        return sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def safe_open_db() -> Tuple[Optional[sqlite3.Connection], Optional[str]]:
    """安全開啟唯讀資料庫，處理外部磁碟未掛載或權限不足。"""
    try:
        if not DB_PATH.exists():
            return None, f"找不到資料庫: {DB_PATH}"
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        return conn, None
    except (PermissionError, OSError, sqlite3.Error) as exc:
        return None, f"無法存取資料庫 ({type(exc).__name__}): {exc}"


def list_tables_for_prefix(prefix: str) -> Tuple[List[str], Optional[str]]:
    conn, err = safe_open_db()
    if err:
        return [], err
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE ? ORDER BY name",
            (f"{prefix}%",),
        ).fetchall()
        return [r[0] for r in rows], None
    finally:
        conn.close()


def query_table(
    table: str, keyword: str = "", limit: int = 15, offset: int = 0
) -> Tuple[List[str], List[Tuple[Any, ...]], int]:
    """唯讀查詢 db/agro.db 指定資料表。"""
    conn, err = safe_open_db()
    if err:
        return ["狀態"], [(err,)], 0
    try:
        cols = [r[1] for r in conn.execute(f'PRAGMA table_info("{table}")').fetchall()]
        if not cols:
            return ["狀態"], [(f"找不到資料表: {table}",)], 0
        display_cols = cols[:6]
        col_sql = ", ".join(f'"{c}"' for c in display_cols)
        where_sql, params = "", []
        if keyword:
            likes = " OR ".join(f'CAST("{c}" AS TEXT) LIKE ?' for c in display_cols)
            where_sql = f"WHERE {likes}"
            params = [f"%{keyword}%"] * len(display_cols)
        total = conn.execute(f'SELECT COUNT(*) FROM "{table}" {where_sql}', params).fetchone()[0]
        rows = conn.execute(
            f'SELECT {col_sql} FROM "{table}" {where_sql} LIMIT ? OFFSET ?',
            params + [limit, offset],
        ).fetchall()
        return display_cols, rows, total
    finally:
        conn.close()


def collect_overview() -> Tuple[List[Tuple[str, int]], Optional[str]]:
    """彙整所有資料表筆數水位。"""
    conn, err = safe_open_db()
    if err:
        return [], err
    summary = []
    try:
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
        ]
        for t in tables:
            try:
                cnt = conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
            except sqlite3.Error as exc:
                print(f"[WARN] {t}: {exc}", file=sys.stderr)
                cnt = -1
            summary.append((t, cnt))
    finally:
        conn.close()
    return summary, None


class AgroScopeApp:
    """tw-agro-db 6-Tab 終端瞄準鏡"""

    def __init__(self, initial_tab: str = "0", page_size: int = 15) -> None:
        self.tab = initial_tab if initial_tab in TAB_CONFIG else "0"
        self.sub_idx = 0
        self.cursor = 0
        self.page = 0
        self.page_size = page_size
        self.keyword = ""

    def current_prefix(self) -> Optional[str]:
        prefixes = TAB_CONFIG[self.tab][1]
        if not prefixes:
            return None
        return prefixes[self.sub_idx % len(prefixes)]

    def build_table(self) -> Tuple[Table, int]:
        if self.tab == "0":
            tbl = Table(title="tw-agro-db 全庫農業大數據水位總覽", expand=True)
            tbl.add_column("資料表", no_wrap=True, overflow="ellipsis")
            tbl.add_column("筆數", no_wrap=True, overflow="ellipsis")
            rows, err = collect_overview()
            if err:
                tbl.add_row(Text(err, style="yellow"), Text("-"))
                return tbl, 1
            for idx, (tname, cnt) in enumerate(rows[: self.page_size]):
                style = "reverse" if idx == self.cursor else ""
                tbl.add_row(Text(tname), Text(str(cnt)), style=style)
            return tbl, min(len(rows), self.page_size)

        prefix = self.current_prefix()
        tables, err = list_tables_for_prefix(prefix)
        if err:
            tbl = Table(title=f"模組 {prefix.upper()}", expand=True)
            tbl.add_column("狀態", no_wrap=True, overflow="ellipsis")
            tbl.add_row(Text(err, style="yellow"))
            return tbl, 1
        if not tables:
            tbl = Table(title=f"模組 {prefix.upper()}", expand=True)
            tbl.add_column("狀態", no_wrap=True, overflow="ellipsis")
            tbl.add_row(Text(f"查無 {prefix}_* 資料表"))
            return tbl, 1

        target_table = tables[0]
        cols, rows, total = query_table(
            target_table, keyword=self.keyword, limit=self.page_size, offset=self.page * self.page_size
        )
        kw_info = f" | 搜尋: {self.keyword}" if self.keyword else ""
        tbl = Table(title=f"{prefix.upper()} ({target_table}) - 共 {total} 筆{kw_info}", expand=True)
        for col in cols:
            tbl.add_column(col, no_wrap=True, overflow="ellipsis", max_width=28)
        for idx, row in enumerate(rows):
            style = "reverse" if idx == self.cursor else ""
            tbl.add_row(*(Text(str(v) if v is not None else "") for v in row), style=style)
        return tbl, len(rows)

    def render(self, console: Console) -> int:
        tabs_text = Text()
        for k, (name, _) in TAB_CONFIG.items():
            style = "bold black on cyan" if k == self.tab else "dim"
            tabs_text.append(f" {name} ", style=style)
        console.print(Panel(tabs_text, title="tw-agro-db Scope (CGS v2.6)", border_style="cyan"))

        tbl, row_count = self.build_table()
        console.print(tbl)

        footer = Text(
            "[0-5]切頁  [w]子模組  [j/k]上下  [H/L]翻頁  [/]搜尋  [o]筆記  [p]開目錄  [r]重載  [q]退出",
            style="dim",
        )
        console.print(footer)
        return row_count

    def run(self) -> None:
        console = Console()
        dirty = True
        row_count = 0
        try:
            while True:
                if dirty:
                    console.clear()
                    row_count = self.render(console)
                    dirty = False
                ch = read_key()
                if ch in ("q", "\x03"):
                    break
                elif ch in TAB_CONFIG:
                    self.tab, self.sub_idx, self.cursor, self.page, dirty = ch, 0, 0, 0, True
                elif ch == "w":
                    self.sub_idx += 1
                    self.cursor, self.page, dirty = 0, 0, True
                elif ch == "j" and row_count > 0:
                    self.cursor = min(self.cursor + 1, row_count - 1)
                    dirty = True
                elif ch == "k" and row_count > 0:
                    self.cursor = max(self.cursor - 1, 0)
                    dirty = True
                elif ch == "L":
                    self.page += 1
                    self.cursor, dirty = 0, True
                elif ch == "H" and self.page > 0:
                    self.page -= 1
                    self.cursor, dirty = 0, True
                elif ch == "/":
                    console.print("\n搜尋關鍵字 (留空清除): ", end="")
                    try:
                        self.keyword = input().strip()
                    except (EOFError, KeyboardInterrupt):
                        pass
                    self.cursor, self.page, dirty = 0, 0, True
                elif ch == "o":
                    note_path = REPO_ROOT / "docs" / "scope_notes.md"
                    note_path.parent.mkdir(parents=True, exist_ok=True)
                    editor = os.environ.get("EDITOR", "nano")
                    subprocess.call([editor, str(note_path)])
                    dirty = True
                elif ch == "p":
                    subprocess.Popen(["open", str(REPO_ROOT / "db")])
                elif ch == "r":
                    dirty = True
        finally:
            console.clear()


def main() -> None:
    parser = argparse.ArgumentParser(description="tw-agro-db 6-Tab 終端互動瞄準鏡")
    parser.add_argument("--tab", default="0", help="起始分頁 (0~5)")
    parser.add_argument("--snapshot", action="store_true", help="輸出靜態渲染畫面後直接退出")
    parser.add_argument("-n", "--limit", type=int, default=15, help="每頁顯示筆數")
    parser.add_argument("-j", "--json", action="store_true", help="以 JSON 格式輸出版本資訊")
    parser.add_argument("command", nargs="?", default="tui", choices=["tui", "version"], help="執行模式")
    args = parser.parse_args()

    if args.command == "version":
        data = {"script": "agro_scope.py", "version": __version__, "cgs_version": __cli_spec_version__}
        print(json.dumps(data, ensure_ascii=False) if args.json else f"agro_scope.py v{__version__} (CGS v{__cli_spec_version__})")
        return

    app = AgroScopeApp(initial_tab=args.tab, page_size=args.limit)
    if args.snapshot:
        app.render(Console())
        return
    app.run()


if __name__ == "__main__":
    main()
