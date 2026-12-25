#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[metadata]
name: agrodb_cli.py
title: tw-agro-db 農業開放大數據引擎主控 CLI
description: 符合 CGS v2.6 規範之 tw-agro-db (A00 Master Hub) 核心控制台，支援管道原生 (Pipeline-Native)、一鍵建置全庫神經網、跨域檢索、分析診斷與 12 大垂直 DB 子命令導航。
category: cli
spec: scripts/specs/agrodb_cli.spec.md
manual: scripts/manuals/agrodb_cli.md
bman: TaiwanAgroDB:ch04
seman: GOV-A19:4
dependencies: typer, rich, sqlite3
cgs_version: 2.6
"""

import os
import sys
import json
import sqlite3
import argparse
from pathlib import Path
from datetime import datetime
from typing import Optional

# 顯式宣告 CGS 規格版號
__cli_spec_version__ = "2.6"

# 定義專案根目錄
repo_root = Path(__file__).resolve().parents[2]
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

_log_file_handle = None

def init_log_file(log_file_path: str = None):
    """初始化 --log-file 目錄與檔案 File Handle"""
    global _log_file_handle
    if not log_file_path:
        return

    if log_file_path == "AUTO":
        log_dir = os.path.join(os.getcwd(), "tmp", "logs")
        os.makedirs(log_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file_path = os.path.join(log_dir, f"agrodb_cli_{timestamp}.log")
    else:
        log_dir = os.path.dirname(os.path.abspath(log_file_path))
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)

    try:
        _log_file_handle = open(log_file_path, "a", encoding="utf-8")
        print(f"ℹ️ [INFO] Log 已自動同步記錄至: {log_file_path}", file=sys.stderr)
    except Exception as e:
        print(f"⚠️ [WARN] 無法開啟 Log 檔案 ({log_file_path}): {e}", file=sys.stderr)

def log_msg(level: str, message: str, verbose: bool = False, json_mode: bool = False):
    """CGS v2.0 統一結構化 Log 輸出函式 (100% 輸出至 sys.stderr)"""
    if level.upper() == "DEBUG" and not verbose:
        return

    if json_mode:
        log_entry = {
            "time": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
            "level": level.upper(),
            "script": "agrodb_cli.py",
            "message": message
        }
        formatted_str = json.dumps(log_entry, ensure_ascii=False, separators=(',', ':'))
    else:
        prefix_map = {
            "INFO": "ℹ️ [INFO] ",
            "WARN": "⚠️ [WARN] ",
            "ERROR": "❌ [ERROR] ",
            "DEBUG": "🔍 [DEBUG] "
        }
        prefix = prefix_map.get(level.upper(), "")
        formatted_str = f"{prefix}{message}"

    print(formatted_str, file=sys.stderr)
    if _log_file_handle:
        _log_file_handle.write(formatted_str + "\n")
        _log_file_handle.flush()

def get_schema():
    """回傳 AI 與主控系統可讀之 JSON Schema 與命令地圖"""
    return {
        "domain": "agriculture",
        "cgs_spec": __cli_spec_version__,
        "title": "agrodb_cli",
        "description": "tw-agro-db (台灣農業開放大數據引擎) A00 母大腦主控 CLI",
        "commands": {
            "build-all": {"description": "建置全庫 12 子模組 ETL、SQL Views、FTS5 全域倒排、食安網與 GraphRAG", "params": ["--db"]},
            "search": {"description": "發動母大腦全域 FTS5 跨領域檢索", "aliases": ["find"], "params": ["keyword", "--limit", "--db"]},
            "analytics": {"description": "查看農產跨市場價格離散 CV 指標", "params": ["--crop-id", "--db"]},
            "doctor": {"description": "母大腦全庫健康度與資料量檢測", "params": ["--db"]},
            "schema": {"description": "輸出 JSON Schema 與路由地圖"},
            "version": {"description": "顯示版本與 CGS 規範資訊"}
        },
        "flags": {
            "-j, --json": "單行緊湊 JSON 輸出 (Token-Saving)",
            "-q, --quiet": "極簡輸出 (僅印主要結果 ID/值)",
            "-v, --verbose": "詳細 Debug 日誌 (至 stderr)",
            "-n, --limit": "最多限制筆數 (預設 20)",
            "-m, --max-tokens": "Token 防爆限制器",
            "-d, --db": "SQLite 資料庫相對或絕對路徑 (預設 db/agro.db)",
            "--log-file": "指定 Log 日誌輸出路徑"
        }
    }

# =========================================================================
# 核心業務邏輯 Core API Functions (0 sys.exit())
# =========================================================================

def execute_build_all(db_path: str = "db/agro.db", force: bool = False, verbose: bool = False, json_mode: bool = False):
    """執行全庫建置核心 API"""
    db_p = repo_root / db_path if not Path(db_path).is_absolute() else Path(db_path)
    log_msg("INFO", f"👑 開始處理 tw-agro-db 母大腦 ({db_p})...", verbose, json_mode)

    # Lazy import 避免載入延遲
    from modules.a10_tw_crop_db.etl import run_etl as run_a10_etl
    from modules.a11_pesticide_db.etl import run_etl as run_a11_etl
    from modules.a12_pest_mrl_alert_db.etl import run_etl as run_a12_etl
    from modules.a13_organic_cert_db.etl import run_etl as run_a13_etl
    from modules.a14_organic_fertilizer_db.etl import run_etl as run_a14_etl
    from modules.a20_fishery_market_db.etl import run_etl as run_a20_etl
    from modules.a21_aquaculture_monitoring_db.etl import run_etl as run_a21_etl
    from modules.a30_livestock_db.etl import run_etl as run_a30_etl
    from modules.a31_vet_drug_food_residue_db.etl import run_etl as run_a31_etl
    from modules.a40_agro_climate_db.etl import run_etl as run_a40_etl
    from modules.a41_soil_water_pollution_db.etl import run_etl as run_a41_etl
    from modules.a50_fao_agrovoc_db.etl import run_etl as run_a50_etl

    from src.a00_core.master_builder.views_domestic import inject_master_views
    from src.a00_core.master_builder.builder_fts import build_global_fts
    from src.a00_core.master_builder.builder_analytics import build_analytics
    from src.a00_core.master_builder.builder_safety_mesh import build_crop_pesticide_safety_mesh
    from src.a00_core.master_builder.builder_agrovoc_mesh import build_agrovoc_mesh
    from src.a00_core.master_builder.builder_ontology_graph import build_ontology_graph
    from src.a00_core.master_builder.builder_environmental_mesh import build_environmental_mesh
    from src.a00_core.master_builder.builder_livestock_mesh import build_livestock_safety_mesh
    from src.a00_core.master_builder.builder_fertilizer_mesh import build_crop_fertilizer_safety_mesh

    # 僅在資料庫不存在或指定 force=True 時才重新執行 ETL 入庫
    if force or not db_p.exists():
        log_msg("INFO", "🚀 執行 12 大垂直 DB 原始 JSON ETL 入庫...", verbose, json_mode)
        run_a10_etl(repo_root / "data" / "samples" / "A10_crop_farm_trans.json", db_p)
        run_a11_etl(repo_root / "data" / "samples" / "A11_pesticide_licenses.json", db_p)
        run_a12_etl(repo_root / "data" / "samples" / "A12_pest_mrl_alert.json", db_p)
        run_a13_etl(repo_root / "data" / "samples" / "A13_organic_farm_list.json", db_p)
        run_a14_etl(repo_root / "data" / "samples" / "A14_organic_fertilizer.json", db_p)
        run_a20_etl(repo_root / "data" / "samples" / "A20_fishery_product_info.json", db_p)
        run_a21_etl(repo_root / "data" / "samples" / "A21_aquaculture_monitoring.json", db_p)
        run_a30_etl(repo_root / "data" / "samples" / "A30_livestock_pork_trans.json", db_p)
        run_a31_etl(repo_root / "data" / "samples" / "A31_vet_drug_food_residue.json", db_p)
        run_a40_etl(repo_root / "data" / "samples" / "A40_agro_climate_stations.json", db_p)
        run_a41_etl(repo_root / "data" / "samples" / "A41_soil_water_pollution.json", db_p)
        run_a50_etl(repo_root / "data" / "samples" / "A50_fao_agrovoc_full.json", db_p)
    else:
        log_msg("INFO", "ℹ️ 檢測到既有 DB 檔案，直接對既有資料庫更新視圖、FTS5 與 Safety Meshes (可帶入 --force 強制清空重建)", verbose, json_mode)

    res_v = inject_master_views(db_p)
    res_fts = build_global_fts(db_p)
    res_ana = build_analytics(db_p)
    res_mesh = build_crop_pesticide_safety_mesh(db_p)
    res_agro_mesh = build_agrovoc_mesh(db_p)
    res_graph = build_ontology_graph(db_p)
    res_env_mesh = build_environmental_mesh(db_p)
    res_live_mesh = build_livestock_safety_mesh(db_p)
    res_fert_mesh = build_crop_fertilizer_safety_mesh(db_p)

    summary = {
        "status": "SUCCESS",
        "db_path": str(db_p),
        "views_injected": res_v.get("injected_views", 0),
        "fts_indexed_records": res_fts.get("indexed_records", 0),
        "analytics_records": res_ana.get("analytics_records_inserted", 0),
        "safety_mesh_records": res_mesh.get("safety_mesh_records_inserted", 0),
        "agrovoc_mesh_records": res_agro_mesh.get("mesh_records_inserted", 0),
        "graph_triples": res_graph.get("graph_triples_inserted", 0),
        "environmental_mesh_records": res_env_mesh.get("environmental_mesh_records_inserted", 0),
        "livestock_safety_mesh_records": res_live_mesh.get("livestock_safety_mesh_records_inserted", 0),
        "fertilizer_safety_mesh_records": res_fert_mesh.get("fertilizer_safety_mesh_records_inserted", 0)
    }
    log_msg("INFO", "✅ A00 母大腦建置與跨域事前融合全效完成！", verbose, json_mode)
    return summary

def execute_search(keyword: str, db_path: str = "db/agro.db", limit: int = 20):
    """執行全域 FTS5 檢索核心 API (0 sys.exit)"""
    db_p = repo_root / db_path if not Path(db_path).is_absolute() else Path(db_path)
    if not db_p.exists():
        raise FileNotFoundError(f"DB 檔案不存在: {db_p}")

    conn = sqlite3.connect(str(db_p))
    cursor = conn.cursor()
    rows = []
    try:
        cursor.execute("""
            SELECT domain_code, entity_id, primary_name, secondary_name, detail_payload
            FROM fts_agro_global
            WHERE fts_agro_global MATCH ?
            LIMIT ?
        """, (keyword, limit))
        rows = cursor.fetchall()
    except sqlite3.OperationalError:
        rows = []
    if not rows:
        cursor.execute("""
            SELECT domain_code, entity_id, primary_name, secondary_name, detail_payload
            FROM fts_agro_global
            WHERE primary_name LIKE ? OR secondary_name LIKE ?
            LIMIT ?
        """, (f"%{keyword}%", f"%{keyword}%", limit))
        rows = cursor.fetchall()
    conn.close()

    results = []
    for r in rows:
        payload = {}
        try:
            payload = json.loads(r[4])
        except Exception:
            payload = {"raw": r[4]}

        results.append({
            "domain": r[0],
            "entity_id": r[1],
            "primary_name": r[2],
            "secondary_name": r[3],
            "payload": payload
        })
    return results

def execute_analytics(crop_id: Optional[str] = None, db_path: str = "db/agro.db", limit: int = 20):
    """查看跨市場離散指標核心 API (0 sys.exit)"""
    db_p = repo_root / db_path if not Path(db_path).is_absolute() else Path(db_path)
    if not db_p.exists():
        raise FileNotFoundError(f"DB 檔案不存在: {db_p}")

    conn = sqlite3.connect(str(db_p))
    cursor = conn.cursor()

    sql = "SELECT trans_date, crop_id, crop_name, market_count, national_avg_price, min_price_market, max_price_market, price_cv, attributes_json FROM a00_master_cross_market_index"
    params = []
    if crop_id:
        sql += " WHERE crop_id = ?"
        params.append(crop_id)
    sql += " LIMIT ?"
    params.append(limit)

    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()

    results = []
    for r in rows:
        results.append({
            "trans_date": r[0],
            "crop_id": r[1],
            "crop_name": r[2],
            "market_count": r[3],
            "national_avg_price": r[4],
            "min_price_market": r[5],
            "max_price_market": r[6],
            "price_cv": r[7],
            "attributes": r[8]
        })
    return results

def execute_doctor(db_path: str = "db/agro.db"):
    """母大腦全庫健康度檢測核心 API (0 sys.exit)"""
    db_p = repo_root / db_path if not Path(db_path).is_absolute() else Path(db_path)
    if not db_p.exists():
        return {"status": "ERROR", "message": f"DB 檔案不存在: {db_p}"}

    conn = sqlite3.connect(str(db_p))
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM fts_agro_global")
    fts_cnt = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM a00_master_cross_market_index")
    ana_cnt = cursor.fetchone()[0]
    conn.close()

    return {
        "status": "PASS",
        "fts_agro_global_count": fts_cnt,
        "analytics_index_count": ana_cnt
    }

def execute_status(db_path: str = "db/agro.db"):
    """掃描全庫所有 Tables/Views 的筆數統計核心 API (0 sys.exit)"""
    db_p = repo_root / db_path if not Path(db_path).is_absolute() else Path(db_path)
    if not db_p.exists():
        raise FileNotFoundError(f"DB 檔案不存在: {db_p}")

    conn = sqlite3.connect(str(db_p))
    cursor = conn.cursor()
    cursor.execute("SELECT name, type FROM sqlite_master WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%' ORDER BY type, name")
    tables = cursor.fetchall()

    status_list = []
    total_rows = 0
    for name, tbl_type in tables:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM \"{name}\"")
            cnt = cursor.fetchone()[0]
        except Exception:
            cnt = -1
        status_list.append({
            "name": name,
            "type": tbl_type,
            "count": cnt
        })
        if cnt > 0 and tbl_type == 'table':
            total_rows += cnt

    conn.close()
    return {
        "db_path": str(db_p),
        "total_tables": len(status_list),
        "status": status_list
    }

# =========================================================================
# Typer CLI CLI 相容層與完整 CGS v2.0 Router
# =========================================================================

import typer
from rich.console import Console
from rich.table import Table

typer_app = typer.Typer(help="👑 tw-agro-db (台灣農業開放大數據引擎) 母大腦主控 CLI (CGS v2.0)")
console = Console()

# 註冊子模組 CLI
from src.cli.commands_a10 import app as a10_app
from src.cli.commands_a11 import app as a11_app
from src.cli.commands_a12 import app as a12_app
from src.cli.commands_a13 import app as a13_app
from src.cli.commands_a14 import app as a14_app
from src.cli.commands_a20 import app as a20_app
from src.cli.commands_a21 import app as a21_app
from src.cli.commands_a30 import app as a30_app
from src.cli.commands_a31 import app as a31_app
from src.cli.commands_a40 import app as a40_app
from src.cli.commands_a41 import app as a41_app
from src.cli.commands_a50 import app as a50_app

typer_app.add_typer(a10_app, name="a10")
typer_app.add_typer(a11_app, name="a11")
typer_app.add_typer(a12_app, name="a12")
typer_app.add_typer(a13_app, name="a13")
typer_app.add_typer(a14_app, name="a14")
typer_app.add_typer(a20_app, name="a20")
typer_app.add_typer(a21_app, name="a21")
typer_app.add_typer(a30_app, name="a30")
typer_app.add_typer(a31_app, name="a31")
typer_app.add_typer(a40_app, name="a40")
typer_app.add_typer(a41_app, name="a41")
typer_app.add_typer(a50_app, name="a50")

@typer_app.command("build-all")
def cli_build_all(
    db_path: str = typer.Option("db/agro.db", "--db", "-d", help="SQLite 資料庫路徑"),
    force: bool = typer.Option(False, "--force", "-f", help="強制清空並重新執行 ETL 入庫重建")
):
    """建置母大腦全域神經網、倒排索引與食安網"""
    res = execute_build_all(db_path=db_path, force=force)
    console.print(f"[bold green]✅ 處理完成！寫入倒排: {res['fts_indexed_records']} 筆, 三元組: {res['graph_triples']} 筆[/bold green]")

@typer_app.command("search")
def cli_search(
    keyword: str = typer.Argument(..., help="全域搜尋關鍵字"),
    db_path: str = typer.Option("db/agro.db", "--db", "-d", help="SQLite 資料庫路徑"),
    limit: int = typer.Option(10, "--limit", "-n", help="顯示筆數限制")
):
    """發動母大腦全域 FTS5 檢索"""
    try:
        rows = execute_search(keyword=keyword, db_path=db_path, limit=limit)
    except Exception as e:
        console.print(f"[bold red]❌ 檢索失敗: {e}[/bold red]")
        raise typer.Exit(1)

    if not rows:
        console.print(f"🔍 全域倒排中找不到關鍵字 '{keyword}'。")
        return

    table = Table(title=f"👑 A00 全域檢索結果: '{keyword}'")
    table.add_column("Domain", style="cyan")
    table.add_column("Entity ID", style="yellow")
    table.add_column("主要名稱", style="green")
    table.add_column("次要描述/市場", style="magenta")
    table.add_column("快照 Payload", style="white")

    for r in rows:
        payload_str = json.dumps(r["payload"], ensure_ascii=False)
        if len(payload_str) > 40:
            payload_str = payload_str[:40] + "..."
        table.add_row(r["domain"], str(r["entity_id"]), r["primary_name"], r["secondary_name"], payload_str)

    console.print(table)

@typer_app.command("analytics")
def cli_analytics(
    crop_id: Optional[str] = typer.Option(None, "--crop-id", "-c", help="篩選農作物主碼"),
    db_path: str = typer.Option("db/agro.db", "--db", "-d", help="SQLite 資料庫路徑")
):
    """查看母大腦全台農產跨市場價格離散指標"""
    try:
        rows = execute_analytics(crop_id=crop_id, db_path=db_path)
    except Exception as e:
        console.print(f"[bold red]❌ 查詢失敗: {e}[/bold red]")
        raise typer.Exit(1)

    table = Table(title="📊 A00 全台農產跨市場離散指標 (a00_master_cross_market_index)")
    table.add_column("日期", style="cyan")
    table.add_column("作物", style="green")
    table.add_column("市場數", justify="right")
    table.add_column("全台均價", justify="right")
    table.add_column("最低價市場", style="yellow")
    table.add_column("最高價市場", style="red")
    table.add_column("離散 CV", justify="right", style="bold magenta")
    table.add_column("標籤/Flag", style="blue")

    for r in rows:
        table.add_row(r["trans_date"], f"{r['crop_name']}({r['crop_id']})", str(r["market_count"]), f"{r['national_avg_price']:.1f}", r["min_price_market"], r["max_price_market"], f"{r['price_cv']:.4f}", str(r["attributes"]))

    console.print(table)

@typer_app.command("doctor")
def cli_doctor(
    db_path: str = typer.Option("db/agro.db", "--db", "-d", help="SQLite 資料庫路徑")
):
    """母大腦全庫健康度診斷"""
    console.print("[bold yellow]🩺 正在執行 tw-agro-db 全庫 Doctor Check...[/bold yellow]")
    res = execute_doctor(db_path=db_path)
    if res["status"] == "PASS":
        console.print(f"  • fts_agro_global: [green]{res['fts_agro_global_count']}[/green] 筆")
        console.print(f"  • a00_master_cross_market_index: [green]{res['analytics_index_count']}[/green] 筆")
        console.print(f"[bold green]👑 A00 MASTER STATUS: [PASS][/bold green]")
    else:
        console.print(f"[bold red]❌ 診斷失敗: {res['message']}[/bold red]")

@typer_app.command("status")
def cli_status(
    db_path: str = typer.Option("db/agro.db", "--db", "-d", help="SQLite 資料庫路徑"),
    json_mode: bool = typer.Option(False, "--json", "-j", help="單行緊湊 JSON 輸出")
):
    """掃描並印出全庫所有 Tables 與 Views 的筆數統計狀態看板"""
    try:
        res = execute_status(db_path=db_path)
    except Exception as e:
        console.print(f"[bold red]❌ 查詢失敗: {e}[/bold red]")
        raise typer.Exit(1)

    if json_mode:
        print(json.dumps(res, ensure_ascii=False, separators=(',', ':')))
        return

    table = Table(title=f"📊 tw-agro-db 全庫資料表與 Views 筆數統計看板 ({res['db_path']})")
    table.add_column("類型 (Type)", style="cyan")
    table.add_column("資料表 / View 名稱", style="green")
    table.add_column("筆數 (Rows)", justify="right", style="bold yellow")

    for item in res["status"]:
        count_str = str(item["count"]) if item["count"] >= 0 else "N/A (Error)"
        type_style = "bold magenta" if item["type"] == "view" else "blue"
        table.add_row(f"[{type_style}]{item['type'].upper()}[/{type_style}]", item["name"], count_str)

    console.print(table)

@typer_app.command("manual")
def cli_manual():
    """於終端機預覽或透過 UNIX Man 查看完整說明書"""
    manual_path = repo_root.parents[1] / "scripts" / "manuals" / "agrodb_cli.md"
    if not manual_path.exists():
        console.print(f"[bold red]❌ 手冊檔案不存在: {manual_path}[/bold red]")
        raise typer.Exit(1)

    try:
        from scripts.utils.man_engine import render_markdown_in_pager
        render_markdown_in_pager(str(manual_path))
    except Exception:
        with open(manual_path, "r", encoding="utf-8") as f:
            print(f.read())

def read_stdin_input() -> str:
    """CGS v2.4 Stdin 管道串流讀取器"""
    if not sys.stdin.isatty():
        try:
            return sys.stdin.read().strip()
        except Exception:
            return ""
    return ""

def main():
    """
    CGS v2.4 入口點 Router:
    支援管道 Friendly Stdin/Stdout、-j/--json/schema/manual 與傳統 Typer 子命令
    """
    parser = argparse.ArgumentParser(description="agrodb_cli (CGS v2.4 Pipeline-Native Standard)", add_help=False)
    parser.add_argument("command", nargs="?", help="子命令 (schema/version/search/build-all/doctor/status/manual...)")
    parser.add_argument("-i", "--input", help="輸入檔案路徑 (傳入 - 代表從 stdin 讀取)")
    parser.add_argument("-j", "--json", action="store_true", help="JSON 輸出")
    parser.add_argument("-q", "--quiet", action="store_true", help="極簡輸出")
    parser.add_argument("-v", "--verbose", action="store_true", help="詳細 Debug 日誌")
    parser.add_argument("-n", "--limit", type=int, default=20, help="顯示筆數限制")
    parser.add_argument("-d", "--db", default="db/agro.db", help="SQLite DB 路徑")
    parser.add_argument("--log-file", help="Log 檔案路徑")
    parser.add_argument("--manual", action="store_true", help="開啟 UNIX Man 說明手冊")

    args, unknown = parser.parse_known_args()

    init_log_file(args.log_file)

    if args.manual or args.command in ["manual", "man"]:
        cli_manual()
        sys.exit(0)

    if args.command == "schema":
        import inspect as _insp
        def _extract_typer(app_obj: typer.Typer, prefix: str = "") -> dict:
            cmds = {}
            for cmd_info in getattr(app_obj, "registered_commands", []):
                cname = cmd_info.name or (cmd_info.callback.__name__ if cmd_info.callback else "")
                if not cname:
                    continue
                full_name = f"{prefix}.{cname}" if prefix else cname
                doc = (cmd_info.help or (cmd_info.callback.__doc__ if cmd_info.callback else "") or "").strip()
                summary = doc.splitlines()[0] if doc else ""
                props, req = {}, []
                if cmd_info.callback:
                    sig = _insp.signature(cmd_info.callback)
                    for pname, param in sig.parameters.items():
                        ann = str(param.annotation)
                        ptype = "integer" if "int" in ann else ("number" if "float" in ann else ("boolean" if "bool" in ann else "string"))
                        props[pname] = {"type": ptype, "description": ""}
                        if param.default is _insp.Parameter.empty:
                            req.append(pname)
                cmds[full_name] = (summary, props, req)
            for grp_info in getattr(app_obj, "registered_groups", []):
                gname = grp_info.name or ""
                if grp_info.typer_instance and gname:
                    full_gname = f"{prefix}.{gname}" if prefix else gname
                    cmds[full_gname] = (grp_info.help or "", {}, [])
                    cmds.update(_extract_typer(grp_info.typer_instance, full_gname))
            return cmds

        _cmds = _extract_typer(typer_app)
        _extra = [a for a in sys.argv[2:] if not a.startswith("-")]
        if _extra:
            _sub = _extra[0]
            if _sub not in _cmds:
                print(json.dumps({"error": f"找不到子命令: {_sub}", "cli": "agrodb_cli"}, ensure_ascii=False, indent=2))
                sys.exit(1)
            _desc, _props, _req = _cmds[_sub]
            _ex = {"subcommand": _sub, **{rk: f"<{rk}>" for rk in _req}}
            print(json.dumps({"cli": "agrodb_cli", "subcommand": _sub, "description": _desc, "input_schema": {"type": "object", "properties": _props, "required": _req}, "example": _ex}, ensure_ascii=False, indent=2))
        else:
            print(json.dumps({"cli": "agrodb_cli", "version": "1.0.0", "subcommands": [{"name": k, "summary": v[0]} for k, v in _cmds.items()]}, ensure_ascii=False, indent=2))
        sys.exit(0)
    elif args.command == "version":
        if args.json:
            print(json.dumps({"name": "agrodb_cli", "version": "0.7.1", "cgs_spec": __cli_spec_version__}, ensure_ascii=False))
        else:
            print(f"agrodb_cli v0.7.1 (CGS v{__cli_spec_version__})")
        sys.exit(0)
    elif args.command in ["search", "find"]:
        kw = unknown[0] if unknown else ""
        if kw == "-" or args.input == "-" or not kw:
            stdin_val = read_stdin_input()
            if stdin_val:
                kw = stdin_val
        if args.json or not sys.stdout.isatty():
            res = execute_search(keyword=kw, db_path=args.db, limit=args.limit)
            print(json.dumps(res, ensure_ascii=False, separators=(',', ':')))
            sys.exit(0)
    elif args.command == "pesticide":
        kw = unknown[0] if unknown else ""
        import sqlite3
        db_p = Path(args.db)
        if not db_p.exists():
            raise FileNotFoundError(f"DB 檔案不存在: {db_p}")
        conn = sqlite3.connect(str(db_p))
        conn.row_factory = sqlite3.Row
        rows = []
        seen = set()
        for tbl, dom in [("a11_pesticide_licenses", "A11"), ("a12_mrl_inspection_records", "A12")]:
            cols = [r[1] for r in conn.execute(f"PRAGMA table_info({tbl})").fetchall()]
            where = " OR ".join([f"CAST({c} AS TEXT) LIKE ?" for c in cols])
            params = [f"%{kw}%"] * len(cols)
            for r in conn.execute(f"SELECT * FROM {tbl} WHERE {where} LIMIT ?", params + [args.limit * 5]).fetchall():
                d = dict(r)
                if dom == "A11":
                    pname = f"{d.get('pesticide_name') or d.get('brand_name') or d.get('pesticide_code', '')} ({d.get('pesticide_lic_id', '')})".strip()
                    status = d.get("revoke_type") or f"有效至 {d.get('expire_date', '')}"
                    sname = f"{d.get('formulation', '')} {d.get('active_ingredient_pct', '')} | {d.get('vendor_name', '')} | {status}".strip(" |")
                    eid = str(d.get("pesticide_lic_id", ""))
                else:
                    pname = d.get("sample_name") or ""
                    sname = f"{d.get('test_result', '')} | {d.get('vendor_name', '')} ({d.get('period_year_month', '')})".strip(" |")
                    eid = str(d.get("record_id", ""))
                if (pname, sname) not in seen:
                    seen.add((pname, sname))
                    rows.append({"domain": dom, "entity_id": eid, "primary_name": pname, "secondary_name": sname, "payload": d})
        conn.close()
        print(json.dumps(rows[:args.limit], ensure_ascii=False, separators=(',', ':')))
        sys.exit(0)
    elif args.command == "organic":
        kw = unknown[0] if unknown else ""
        import sqlite3
        db_p = Path(args.db)
        if not db_p.exists():
            raise FileNotFoundError(f"DB 檔案不存在: {db_p}")
        conn = sqlite3.connect(str(db_p))
        conn.row_factory = sqlite3.Row
        cols = [r[1] for r in conn.execute("PRAGMA table_info(a13_organic_materials_registry)").fetchall()]
        where = " OR ".join([f"CAST({c} AS TEXT) LIKE ?" for c in cols])
        params = [f"%{kw}%"] * len(cols)
        rows = []
        seen = set()
        for r in conn.execute(f"SELECT * FROM a13_organic_materials_registry WHERE {where} LIMIT ?", params + [args.limit * 5]).fetchall():
            d = dict(r)
            pname = f"{d.get('material_name', '')} ({d.get('category_type', '')})".strip()
            sname = f"{d.get('period_year', '')}年 | {d.get('quantity_tons', '')} 公噸 | 產值 {d.get('value_thousand_ntd', '')} 千元".strip(" |")
            if (pname, sname) not in seen:
                seen.add((pname, sname))
                rows.append({"domain": "A13", "entity_id": str(d.get("registry_id", "")), "primary_name": pname, "secondary_name": sname, "payload": d})
        conn.close()
        print(json.dumps(rows[:args.limit], ensure_ascii=False, separators=(',', ':')))
        sys.exit(0)
    elif args.command == "status" and (args.json or not sys.stdout.isatty()):
        res = execute_status(db_path=args.db)
        print(json.dumps(res, ensure_ascii=False, separators=(',', ':')))
        sys.exit(0)

    # 預設透傳至 Typer CLI
    typer_app()

if __name__ == "__main__":
    main()
