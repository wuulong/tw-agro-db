"""
src/a00_core/utils/cli_template.py
通用 CLI 抽象框架執行器 (Common CLI Template Executor)
統一封裝全庫子模組 build, search, doctor 標準命令流程與 Rich 終端機繪製
"""
import sqlite3
from pathlib import Path
from typing import Callable, Dict, Any, List, Optional, Union
from rich.console import Console
from rich.table import Table
import typer

from src.a00_core.utils.sync_guard import should_skip_etl_by_hash

console = Console()

def execute_common_build(
    module_name_display: str,
    json_file: str,
    db_path: str,
    meta_json_path: Path,
    repo_root: Path,
    etl_func: Callable[[Path, Path], Dict[str, Any]],
    fts_func: Callable[[Path], Dict[str, Any]],
    meta_func: Callable[[Path], Dict[str, Any]],
    force: bool = False
) -> None:
    """通用 build 指令樣板執行器"""
    console.print(f"[bold yellow]⚙️ 開始建置 {module_name_display}...[/bold yellow]")
    json_p = repo_root / json_file if not Path(json_file).is_absolute() else Path(json_file)
    db_p = repo_root / db_path if not Path(db_path).is_absolute() else Path(db_path)
    
    if not force and meta_json_path.exists():
        skip, f_hash, reason = should_skip_etl_by_hash(json_p, meta_json_path)
        if skip:
            console.print(f"  [cyan]{reason}[/cyan]")
            console.print(f"[bold green]✅ {module_name_display} 數據未修改，智慧跳過完成！[/bold green]")
            return
            
    res_etl = etl_func(json_p, db_p)
    console.print(f"  • ETL 入庫完成: {res_etl}")
    
    res_fts = fts_func(db_p)
    console.print(f"  • FTS5 全文倒排建立完成: {res_fts.get('indexed_records', 0)} 筆")
    
    res_meta = meta_func(db_p)
    console.print(f"  • Metadata 更新成功: {res_meta.get('record_counts')}")
    console.print(f"[bold green]✅ {module_name_display} 建置完成！[/bold green]")

def execute_common_search(
    module_name_display: str,
    keyword: str,
    db_path: str,
    repo_root: Path,
    sql_query: str,
    headers: List[str],
    column_styles: Optional[List[str]] = None,
    json_mode: bool = False
) -> List[Dict[str, Any]]:
    """通用 search 指令樣板 (支援 CGS v2.4 Pipeline Stdin/Stdout 與 Rich Table)"""
    import sys
    import json

    # 1. CGS v2.4 Stdin 管道讀取
    if keyword == "-" or not keyword:
        if not sys.stdin.isatty():
            try:
                stdin_data = sys.stdin.read().strip()
                if stdin_data:
                    # 若管道傳入的是 JSON 陣列/物件，萃取關鍵字
                    if stdin_data.startswith(("[", "{")):
                        try:
                            parsed = json.loads(stdin_data)
                            if isinstance(parsed, list) and len(parsed) > 0:
                                first = parsed[0]
                                keyword = first.get("primary_name") or first.get("crop_name") or first.get("title") or first.get("keyword") or str(first)
                            elif isinstance(parsed, dict):
                                keyword = parsed.get("primary_name") or parsed.get("crop_name") or parsed.get("title") or parsed.get("keyword") or str(parsed)
                        except Exception:
                            keyword = stdin_data
                    else:
                        keyword = stdin_data
            except Exception:
                pass

    if not keyword or keyword == "-":
        print(f"❌ 錯誤: 請提供搜尋關鍵字或透過 stdin 管道傳入數據", file=sys.stderr)
        raise typer.Exit(1)

    db_p = repo_root / db_path if not Path(db_path).is_absolute() else Path(db_path)
    if not db_p.exists():
        print(f"❌ DB 檔案不存在: {db_p}", file=sys.stderr)
        raise typer.Exit(1)
        
    # 淨化 FTS5 特殊字元 (如全角標點、括號、句號)
    import re
    clean_kw = re.sub(r'[\(\)\（\）\％\%\,\.\"\']', ' ', str(keyword)).strip()
    clean_kw = clean_kw.split()[0] if clean_kw.split() else keyword

    conn = sqlite3.connect(str(db_p))
    cursor = conn.cursor()
    search_param = clean_kw
    if "MATCH" in sql_query and not clean_kw.startswith('"') and not clean_kw.endswith('"'):
        search_param = f'"{clean_kw}"'
    cursor.execute(sql_query, (search_param,))
    rows = cursor.fetchall()
    conn.close()

    # 封裝字典結構
    results = []
    for r in rows:
        row_dict = {}
        for idx, h in enumerate(headers):
            row_dict[h] = r[idx] if idx < len(r) else None
        results.append(row_dict)

    # 2. CGS v2.4 Stdout 管道/JSON 輸出判斷
    if json_mode or not sys.stdout.isatty():
        print(json.dumps(results, ensure_ascii=False, separators=(',', ':')))
        return results

    if not rows:
        console.print(f"🔍 找不到關鍵字 '{keyword}' 的相關紀錄。")
        return results
        
    table = Table(title=f"🔍 {module_name_display} 查詢結果: '{keyword}'")
    styles = column_styles or ["green", "cyan", "yellow", "magenta", "blue"]
    for i, h in enumerate(headers):
        table.add_column(h, style=styles[i % len(styles)])
        
    for r in rows:
        table.add_row(*[str(item) for item in r])
        
    console.print(table)
    return results

def execute_common_doctor(
    module_name_display: str,
    db_path: str,
    repo_root: Path,
    target_table: str
) -> None:
    """通用 doctor 健康度診斷執行器"""
    db_p = repo_root / db_path if not Path(db_path).is_absolute() else Path(db_path)
    if not db_p.exists():
        console.print(f"[bold red]❌ DB 檔案不存在: {db_p}[/bold red]")
        raise typer.Exit(1)
        
    conn = sqlite3.connect(str(db_p))
    cursor = conn.cursor()
    cursor.execute(f"SELECT COUNT(*) FROM {target_table}")
    rec_cnt = cursor.fetchone()[0]
    conn.close()
    
    console.print(f"🩺 {module_name_display} Doctor Check: 實體表 '{target_table}' 筆數 [green]{rec_cnt}[/green]")
    if rec_cnt > 0:
        console.print(f"[bold green]✅ {module_name_display} STATUS: [PASS][/bold green]")
    else:
        console.print(f"[bold red]❌ {module_name_display} STATUS: [FAIL - 表無資料][/bold red]")

def execute_common_status(
    module_prefix: str,
    module_name_display: str,
    db_path: str,
    repo_root: Path,
    json_mode: bool = False
) -> Dict[str, Any]:
    """通用子模組 status 筆數看板執行器"""
    db_p = repo_root / db_path if not Path(db_path).is_absolute() else Path(db_path)
    if not db_p.exists():
        console.print(f"[bold red]❌ DB 檔案不存在: {db_p}[/bold red]")
        raise typer.Exit(1)
        
    conn = sqlite3.connect(str(db_p))
    cursor = conn.cursor()
    
    prefix_lower = module_prefix.lower()
    sql = """
        SELECT name, type FROM sqlite_master 
        WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%'
        AND (name LIKE ? OR name LIKE ?)
        ORDER BY type, name
    """
    cursor.execute(sql, (f"{prefix_lower}_%", f"v_{prefix_lower}_%"))
    tables = cursor.fetchall()
    
    status_list = []
    for name, tbl_type in tables:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM \"{name}\"")
            cnt = cursor.fetchone()[0]
        except Exception:
            cnt = -1
        status_list.append({"name": name, "type": tbl_type, "count": cnt})
        
    conn.close()
    
    res = {
        "module": module_prefix.upper(),
        "module_name": module_name_display,
        "db_path": str(db_p),
        "total_tables": len(status_list),
        "status": status_list
    }
    
    if json_mode:
        import json
        print(json.dumps(res, ensure_ascii=False, separators=(',', ':')))
    else:
        table = Table(title=f"📊 {module_name_display} ({module_prefix.upper()}) 資料表與 Views 筆數看板")
        table.add_column("類型", style="cyan")
        table.add_column("資料表 / View 名稱", style="green")
        table.add_column("筆數 (Rows)", justify="right", style="bold yellow")
        
        for item in status_list:
            type_style = "bold magenta" if item["type"] == "view" else "blue"
            table.add_row(f"[{type_style}]{item['type'].upper()}[/{type_style}]", item["name"], str(item["count"]))
            
        console.print(table)
        
    return res
