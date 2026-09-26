# tw-agro-db (GOV-A19 全台灣農業大腦與農糧水產監理資料庫) 跨專案 AI 協同接駁總覽

> **遵守規格**：PGS v3.2 (專案治理規格書) & CGS v2.4 (CLI 治理規範，Pipeline-Native)  
> **專案代號**：`GOV-A19` (農業部開放資料大腦與農糧水產資料庫，母專案註冊別名: `tw-agro-db`, `agrodb`, `agro`)  
> **當前版本**：`v2.4.0` (跨部會對接驗證通過版，支援 CGS v2.4 萬用管道、JSON 單行串流與 FTS5 全島檢索)  
> **核心使命**：作為台灣農業部（農糧署、漁業署、畜試所、防檢署、氣候環境與 FAO AGROVOC）之開放資料智庫與多維度農業大腦。將全台農糧行情、農藥許可與 MRL 殘留、有機資材、水產寒害、毛豬拍賣、動物用藥、氣象與 FAO AGROVOC 語意詞庫整合為 122 張實體表/View 與 19.4 萬筆倒排全文檢索引擎，支援 360° 產銷履歷穿透、食安藥物殘留溯源與高階長 Pipeline 跨部會監理。

---

## 1. 協同接駁契約索引 (Minimal Viable Context)

外部 AI Agent 或跨專案協同時，**嚴禁耗費大量 Token 暴力掃描全庫原始碼**，請依據需求直接精準讀取對應接駁檔案：

* 🚀 **呼叫 CLI/API 進行農糧行情、藥物殘留、氣象監測或跨部會管道串接** ➔ 請讀取：[prompt_for_api.md](prompt_for_api.md)
* 🗄️ **掛載 (ATTACH) 或唯讀查詢農業大腦核心資料庫 (`agro.db`)** ➔ 請讀取：[prompt_for_db.md](prompt_for_db.md)

---

## 2. 🌾 12 大垂直子模組 (A00~A50) 與資料庫實體全覽 (Domain / Sub-DB Matrix)

本專案底層資料庫為標準 SQLite 資料庫（`agro.db`，DGS v2.0 規範），涵蓋 12 大業務模組、122 張實體表與 View，包含 194,917 筆倒排全文檢索索引（`fts_agro_global`）：

| 模組代號 | 領域名稱 | 核心實體表 / View 名稱 | 規模與型態 | 核心功能與業務資料源 |
| :---: | :--- | :--- | :---: | :--- |
| **`A00`** | 農業大腦中樞 | `fts_agro_global` | 194,917 筆 FTS5 | 全庫農糧、農藥、水產、畜產、氣象與 AGROVOC 跨網格全文倒排檢索引擎 |
| | | `a00_graph_triples` | 5,539 筆 TABLE | 農業本體知識圖譜三元組（主體-關係-客體）網路 |
| | | `a00_master_cross_market_index` | 2,133 筆 TABLE | 全台農漁畜市場跨市場程式碼與名稱對照主檔 |
| | | `a00_crop_pesticide_safety_mesh` | 200 筆 TABLE | 作物-農藥安全採收期 (PHI) 跨域關連線格 |
| **`A10`** | 農糧批發行情 | `a10_crop_trans_daily` | 6,169 筆 TABLE | 全台果菜批發市場每日交易量、平均價、上價、中價、下價 |
| | | `a10_crop_dictionary` | 1,001 筆 TABLE | 農糧作物標準名稱、程式碼與分類字典 |
| | | `v_master_crop_market` | 6,169 筆 VIEW | 農糧批發市場交易即時動態與價量變異係數 (CV) 統計檢視 |
| **`A11`** | 農藥許可證 | `a11_pesticide_licenses` | 9,999 筆 TABLE | 防檢署核發之農藥許可證（登記名稱、劑型、含量、廠商、有效期限） |
| | | `a11_prohibited_pesticides` | 50 筆 TABLE | 國定禁用農藥與高毒性管制品項名冊 |
| | | `v_master_pesticide_safety` | 9,999 筆 VIEW | 農藥許可證與安全採收等待期 (PHI) 整合檢視 |
| **`A12`** | 農檢 MRL 殘留 | `a12_mrl_inspection_records` | 50 筆 TABLE | 市售農產品農藥殘留抽驗紀錄（檢出量、法定容許量 MRL） |
| | | `v_master_pest_mrl` | 50 筆 VIEW | 農藥殘留抽檢結果與超標率 (MRLRatio > 1.0) 監理分析檢視 |
| **`A13`** | 有機農場資材 | `a13_organic_materials_registry` | 50 筆 TABLE | 有機農業適用資材與驗證機構申報名冊 |
| | | `v_master_organic_cert` | 50 筆 VIEW | 有機資材認證與允許使用作物綜合檢視 |
| **`A14`** | 肥料登記證 | `a14_fertilizer_licenses` | 5 筆 TABLE | 農業部核發之肥料登記證與成分分析 |
| | | `v_a14_fertilizer` | 5 筆 VIEW | 肥料審定合格與有機資材標記檢視 |
| **`A20`** | 水產批發行情 | `a20_fishery_products` | 65 筆 TABLE | 魚市場水產品交易量、價位與臺灣在地標籤 |
| | | `v_master_fishery_product` | 65 筆 VIEW | 水產品批發行情與產地標記統計檢視 |
| **`A21`** | 水質與寒害監測 | `a21_aquaculture_monitoring` | 13 筆 TABLE | 沿海養殖重鎮水質監測、水溫與寒害預警（水溫 < 15°C） |
| | | `v_a21_aquaculture` | 13 筆 VIEW | 養殖水質與寒害預警 (FREEZING_ALERT) 監理檢視 |
| **`A30`** | 毛豬批發拍賣 | `a30_pork_trans_daily` | 5 筆 TABLE | 全台肉品市場毛豬拍賣頭數、平均重量與成交價格 |
| | | `v_master_livestock_pork` | 5 筆 VIEW | 毛豬拍賣行情與民國年自動轉碼分析檢視 |
| **`A31`** | 動物用藥殘留 | `a31_vet_drug_residue` | 5 筆 TABLE | 畜禽產品動物用藥殘留抽驗與零殘留 (0.0ppm) 禁藥監測 |
| | | `v_a31_vet_drug` | 5 筆 VIEW | 動物用藥違規與零殘留國定禁藥 (PROHIBITED) 監理檢視 |
| **`A40`** | 農業氣象觀測 | `a40_climate_daily_obs` | 2,527 筆 TABLE | 農業氣象站每日氣溫、降雨量、相對濕度與水汽壓觀測 |
| | | `v_master_agro_climate` | 2,527 筆 VIEW | 氣象觀測時序與農業氣候災害風險檢視 |
| **`A41`** | 土壤水質環境 | `a41_soil_water_monitoring` | 5 筆 TABLE | 農地土壤與灌溉水質重金屬檢測與污染風險比率 |
| | | `v_master_soil_water` | 5 筆 VIEW | 土壤水質高風險區域 (PollutionRatio >= 1.0) 檢視 |
| **`A50`** | FAO AGROVOC | `a50_agrovoc_concepts` | 40,098 筆 TABLE | 聯合國糧農組織 (FAO) AGROVOC 國際農業主題概念詞庫 |
| | | `a50_agrovoc_labels` | 176,093 筆 TABLE | 多國語言（繁中/英文/法文等）農業詞彙對照標籤 |
| | | `v_master_agrovoc_semantic` | 176,093 筆 VIEW | 國際農業多語系語意對照與概念階層檢視 |

---

## 3. 資料主權與邊界宣告

1. **零重複原則 (Zero-Duplication Pillar Rule)**：本專案嚴禁自行維護重複的全國行政區劃或機關清冊。所有機關 OID、6 碼門牌區碼與企業統編反查，一律對齊 `tw-gov-db (GOV-300)` 通用基石庫。
2. **客觀去個人特徵與公共公開資料**：本專案所有資料均萃取自農業部開放資料平台（data.moa.gov.tw）與公開網站之資料集，不涉及個人未公開隱私資訊。
3. **只讀安全性與外部查詢隔離**：外部 Agent 僅享有對 `agro.db` 之唯讀掛載權 (`mode=ro`)，任何資料變更必須透過標準 ETL 與稽核管線進行。
4. **CGS v2.4 串流分離鐵律**：所有 CLI 產出之格式化展示與除錯日誌嚴格限制於 `stderr`，管道輸出 (`stdout`) 僅流通乾淨 JSON/NDJSON，杜絕管線中斷。
