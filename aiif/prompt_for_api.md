# tw-agro-db: API / CLI 調用協同契約 Prompt (AI Agent Cheat Sheet)

> **調用主體**：Antigravity、Cursor、Claude Code、部會子專案 (`tw-med-db`, `tw-gov-db`, `tw-fsc-db` 等)、外部 Agent、Shell 管道。  
> **遵守規格**：CGS v2.4 (Pipeline-Native, Token-Saving, Clean JSON, Master-Sub Router)。  
> **專案代號**：`GOV-A19` (農業部母專案簡碼: `tw-agro-db`, `agrodb`, `agro`)。

---

## 1. 核心 CLI 工具進入點

```bash
# 途徑 A：總控 CLI (專案根路徑: events-2026Q3/agro-db-in/tw-agro-db)
python src/cli/agrodb_cli.py <subcommand> [flags]

# 途徑 B：12 大垂直子模組獨立 CLI 入口
python src/cli/commands_a10.py <subcommand> [flags] # A10 農糧行情
python src/cli/commands_a11.py <subcommand> [flags] # A11 農藥許可證
python src/cli/commands_a12.py <subcommand> [flags] # A12 農檢 MRL 殘留
python src/cli/commands_a13.py <subcommand> [flags] # A13 有機農場資材
python src/cli/commands_a14.py <subcommand> [flags] # A14 肥料登記證
python src/cli/commands_a20.py <subcommand> [flags] # A20 水產行情
python src/cli/commands_a21.py <subcommand> [flags] # A21 水質寒害監測
python src/cli/commands_a30.py <subcommand> [flags] # A30 毛豬拍賣
python src/cli/commands_a31.py <subcommand> [flags] # A31 動物用藥殘留
python src/cli/commands_a40.py <subcommand> [flags] # A40 農業氣象
python src/cli/commands_a41.py <subcommand> [flags] # A41 土壤水質環境
python src/cli/commands_a50.py <subcommand> [flags] # A50 FAO AGROVOC
```

---

## 2. 常用子命令速查表

### 2.1 全域查詢中樞 (`agrodb_cli.py`)
1. **`status`**：動態掃描農業大腦全庫 122 張 Table/View 筆數統計與健康看板。
2. **`search <query>`**：全庫 FTS5 倒排檢索（支援從 stdin 管道 `-` 讀取關鍵字，`-j` 輸出單行 JSON）。
3. **`build-all [--force/-f]`**：一鍵建置或更新全庫 12 大垂直模組與倒排索引。
4. **`manual`**：於終端機發動 UNIX Man 頁面翻頁檢視 `agrodb_cli.1` 完整手冊。

### 2.2 12 大垂直領域子模組專案指令

* **`A10` 農糧批發行情 (`commands_a10.py`)**：
  - **`search <keyword>`**：查詢果菜批發行情（支援 `--market "台北一"` 指定市場、`--cv-stability` 計算離散穩定度）。
* **`A11` 農藥許可證 (`commands_a11.py`)**：
  - **`search <keyword>`**：檢索防檢署農藥許可證（支援 `--min-phi-days 7` 篩選安全採收期）。
* **`A12` 農檢 MRL 殘留 (`commands_a12.py`)**：
  - **`search <keyword>`**：檢索農藥殘留抽驗（支援 `--over-limit-only` 僅顯示超標違規品項）。
* **`A13` 有機農場資材 (`commands_a13.py`)**：
  - **`search <keyword>`**：查詢有機資材（支援 `--cert-body "采園"` 指定驗證機構）。
* **`A14` 肥料登記證 (`commands_a14.py`)**：
  - **`search <keyword>`**：檢索肥料（支援 `--organic-approved-only` 僅顯示審定合格有機資材）。
* **`A20` 水產批發行情 (`commands_a20.py`)**：
  - **`search <keyword>`**：查詢水產品價格（支援 `--local-taiwan-only` 僅顯示臺灣在地標籤品項）。
* **`A21` 水質與寒害監測 (`commands_a21.py`)**：
  - **`search <keyword>`**：查詢養殖監測據點（支援 `--freezing-alert` 僅顯示水溫 < 15°C 寒害預警）。
* **`A30` 毛豬批發拍賣 (`commands_a30.py`)**：
  - **`search <keyword>`**：查詢毛豬拍賣（支援 `--roc-date "1150819"` 民國年自動轉碼）。
* **`A31` 動物用藥殘留 (`commands_a31.py`)**：
  - **`search <keyword>`**：檢索動物用藥殘留（支援 `--prohibited-only` 僅顯示 MRL = 0.0ppm 國定禁藥）。
* **`A40` 農業氣象觀測 (`commands_a40.py`)**：
  - **`search <keyword>`**：查詢氣象站觀測歷史（支援 `--obs-date "2015-12-03"` 指定日期）。
* **`A41` 土壤水質環境 (`commands_a41.py`)**：
  - **`search <keyword>`**：查詢重金屬據點（支援 `--high-risk-only` 僅顯示污染比率 >= 1.0 高風險區）。
* **`A50` FAO AGROVOC (`commands_a50.py`)**：
  - **`search <keyword>`**：檢索聯合國糧農組織國際農業主題概念詞庫與多語標籤。

---

## 3. 標準輸出調用規範 (`--json / -j`)

* **機器/Agent 消費 (強制推薦)**：傳入 `--json`（或 `-j`），保證 stdout 輸出純淨單行或緊湊 JSON，零 ANSI 碼與雜訊。
* **日誌分流保證**：所有除錯、診斷與進度提示一律自動分流至 `stderr`，絕對不干擾 Unix Pipe。

---

## 4. Pipeline 管道串聯實戰範例 (Unix Pipe Cookbook)

### 場景 A：衛福部藥品殘留 ➔ 農業部動物用藥禁藥對照 (跨部會 zero-disk I/O)
```bash
python ../../TDHI_haba/med-db-in/tw-med-db/src/cli/meddb_cli.py search "氯黴素" -j | \
  python src/cli/commands_a31.py search - -j
```

### 場景 B：農糧批發關鍵字 ➔ 全庫 FTS5 倒排檢索
```bash
echo "高麗菜" | python src/cli/agrodb_cli.py search - -j | jq .
```

### 場景 C：水產寒害預警區域 ➔ 跨庫機關與氣象查詢
```bash
python src/cli/commands_a21.py search "七股區" --freezing-alert -j | \
  jq -r '.results[].location' | python src/cli/commands_a40.py search - -j
```
