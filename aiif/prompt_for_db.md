# tw-agro-db: 資料庫掛載與跨庫共享協同契約 Prompt

> **調用主體**：需與農業大腦全庫（`agro.db`）進行聯邦查詢、JOIN 關聯、食安藥物殘留對照或跨部會 (Med/Gov/FSC) 聯合監理之外部專案。  
> **遵守規格**：DGS v2.0 (資料庫治理規範) & SQLite 聯邦 ATTACH 協定。

---

## 1. 實體資料庫四階解析路徑 (Priority Chain)

外部 Agent 連線時請遵循四階解析順序：
1. **顯式參數**：`--db <path>`
2. **環境變數**：`AGRO_DB_DIR` 或 `AGRO_DB_SHARED_DIR`
3. **外接擴充儲存 (標準位址)**：
   - `/Volumes/D2024/data/argo-db-in/db/agro.db`
4. **本地 Fallback**：
   - `events-2026Q3/agro-db-in/tw-agro-db/db/agro.db`

---

## 2. 外部聯邦掛載語法 (In-Process ATTACH)

外部 Agent 或腳本若需跨庫查詢，請統一使用 **唯讀模式 (mode=ro)** 掛載，防止破壞底層大庫：

```sql
-- 掛載農業大腦核心資料庫
ATTACH DATABASE 'file:/Volumes/D2024/data/argo-db-in/db/agro.db?mode=ro' AS agro_db;

-- 選擇性掛載全政府通用基石庫 (對照 OID / 門牌地址 / 統編)
ATTACH DATABASE 'file:/Volumes/D2024/data/gov-db-in/db/universal_keys.sqlite?mode=ro' AS gov_keys;
```

---

## 3. 🌾 核心資料表 (Core Tables) 結構與規模對照

實體庫 `agro.db` 包含 122 張實體表與分析 View，依 12 大垂直模組劃分：

### 🌾 模組一：農業大腦中樞 (`A00`)
* **`fts_agro_global`**：194,917 筆 FTS5 倒排全文檢索引擎（跨農糧、農藥、水產、畜產與氣象）。
  - 核心欄位：`entity_id`, `domain`, `primary_name`, `content`, `tags`
* **`a00_graph_triples`**：5,539 筆農業本體知識圖譜三元組。
  - 核心欄位：`subject`, `predicate`, `object`, `confidence`
* **`a00_master_cross_market_index`**：2,133 筆全台果菜、水產、肉品拍賣市場名稱與程式碼主檔。

### 🍎 模組二：農糧與市場 (`A10`)
* **`a10_crop_trans_daily`**：6,169 筆每日果菜批發拍賣交易紀錄。
  - 核心欄位：`trans_date`, `crop_code`, `crop_name`, `market_code`, `market_name`, `volume_kg`, `avg_price_twd`
* **`a10_crop_dictionary`**：1,001 筆農糧作物權威字典。
* **`v_master_crop_market`**：6,169 筆批發市場價量趨勢與離散穩定度 (CV) 分析 View。

### 🧪 模組三：農藥與 MRL 殘留 (`A11`, `A12`)
* **`a11_pesticide_licenses`**：9,999 筆農藥許可證權威主檔。
  - 核心欄位：`license_no`, `pesticide_name`, `formulation`, `vendor_name`, `phi_days`
* **`a11_prohibited_pesticides`**：50 筆國定禁用農藥名冊。
* **`a12_mrl_inspection_records`**：50 筆市售農產品農藥殘留抽檢紀錄。
  - 核心欄位：`sample_id`, `crop_name`, `detected_pesticide`, `detected_ppm`, `mrl_limit_ppm`, `is_over_limit`

### 🐟 模組四：水產與寒害 (`A20`, `A21`)
* **`a20_fishery_products`**：65 筆水產品拍賣價格與在地標籤。
* **`a21_aquaculture_monitoring`**：13 筆養殖區水質與寒害預警紀錄（`water_temp_c < 15` 觸發 alert）。

### 🐖 模組五：毛豬與動物用藥 (`A30`, `A31`)
* **`a30_pork_trans_daily`**：5 筆毛豬拍賣交易金額與頭數（支援民國年轉碼）。
* **`a31_vet_drug_residue`**：5 筆動物用藥殘留抽驗與零殘留 (0.0ppm) 禁藥監測。

### 🌤️ 模組六：氣象與環境 (`A40`, `A41`)
* **`a40_climate_daily_obs`**：2,527 筆農業氣象站每日觀測紀錄（氣溫、雨量、水汽壓）。
* **`a41_soil_water_monitoring`**：5 筆農地土壤重金屬與灌溉水質監測紀錄。

### 🌐 模組七：FAO AGROVOC (`A50`)
* **`a50_agrovoc_concepts`**：40,098 筆 FAO 國際農業主題概念。
* **`a50_agrovoc_labels`**：176,093 筆多語系（繁中/英文等）標籤對照表。

---

## 4. 跨專案 JOIN 查詢實務範例

### 範例：跨部會農藥殘留 (Agro) ➔ 衛福部藥品 (Med) ➔ 機關 OID (Gov) 碰撞
```sql
SELECT 
    a.crop_name,
    a.detected_pesticide,
    a.detected_ppm,
    a.mrl_limit_ppm,
    m.license_id,
    g.agency_name
FROM agro_db.a12_mrl_inspection_records a
LEFT JOIN med_db.med_licenses m ON a.detected_pesticide = m.ingredient_name
LEFT JOIN gov_agencies.master_agencies g ON g.agency_name LIKE '%農業部防檢署%'
WHERE a.is_over_limit = 1
LIMIT 5;
```

---

## 5. 跨專案協同邊界與唯讀宣告

1. **嚴禁外部寫入**：`agro.db` 乃農業部開放資料大腦庫，外部 Agent 嚴禁執行任何未經審查之 `INSERT`、`UPDATE`、`DROP` 或 `ALTER`。
2. **客觀去個人特徵**：本專案僅收錄農業部公開產銷、藥物規範與氣象水質資料，不含個人私密隱私資訊。
