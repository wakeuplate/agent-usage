# Agent Usage Dashboard 開發計畫（Sol 整合修訂版）

> 狀態：設計已確認；待建立第一個夜間 Phase 0–1 Goal
>
> 修訂日期：2026-07-12
>
> 整合來源：Luna 初版計畫、Fable 5／Sonnet 實查審查、Sol 盲點審查
>
> 工作目錄：`D:\claude-projects\agent-usage`

## 0. 執行摘要

建立一個本機優先、繁體中文的 **Agent Usage Dashboard**，在同一套視覺語言中呈現：

1. Claude Code token 用量。
2. Codex token 用量。
3. Claude／Codex quota 現況與歷史趨勢。

技術基礎固定在 `phuryn/claude-usage` 的 stable tag；繁中用語參考 `joshhu/claude-usage`，不沿用舊 fork 的視覺改版。

核心修訂：

- Codex parser 改用實際事件結構，明定跨事件 join 與中途換模型規則。
- 新產品使用自己的 SQLite，不碰 `~/.claude/usage.db`。
- SQLite 是攝取後的長期事實來源；原始 JSONL 消失不得刪掉既有歷史。
- UsageTray 是可選加速來源，不是安裝前提；先做快照重用，再完成內建 collector。
- 在地化延後到資料與 UI 結構穩定後，避免重翻。
- 增加資料遮罩、rotation、schema drift、時區、原始資料驗證與無人值守停損規則。

## 1. 產品定位與成功標準

### 1.1 名稱

- 產品顯示名：**Agent Usage Dashboard**
- 專案／CLI 暫定名：`agent-usage`
- 發布前檢查 PyPI／GitHub 名稱衝突；若衝突，只調整套件名，不改產品顯示名。

### 1.2 首版成功標準

- Claude 與 Codex token 可以按日期、provider、model 篩選。
- Claude 與 Codex quota 可以用相同日期範圍查看快照趨勢，但不與 token 共軸。
- Codex token 聚合值可由固定原始 JSONL fixture、明確的事件語意與資料庫查詢結果重現驗證。
- 重跑、檔案追加、原始檔消失與快照 rotation 不會造成重複或歷史倒退。
- UI 延續上游主題，新增區塊看起來是同一產品，不是拼接畫面。
- 未安裝 UsageTray 仍可使用 token dashboard；公開版完成前也能自行取得 quota。
- 不保存 prompt、credential、cookie、OAuth token 或 raw quota response。

### 1.3 非目標

- 不把 Claude 與 Codex token 合成一個缺乏語意的總數。
- 不把 token 數與 quota 百分比放在同一座標軸。
- 不做雲端同步、遙測、帳號系統或 tray UI。
- 不保證補回原始檔已被清理、且從未被本程式攝取的歷史。
- 不在首版支援非 Windows 平台的 quota collector；parser 與 dashboard 盡量跨平台。

## 2. 來源、基線與上游策略

### 2.1 程式基線

- 上游：[phuryn/claude-usage](https://github.com/phuryn/claude-usage)
- bootstrap：鎖定 v1.5.5；實作開始前只再確認一次最新 stable，不跟隨移動中的 `main`。
- 繁中參考：[joshhu/claude-usage](https://github.com/joshhu/claude-usage)
- quota 參考／可選資料源：本機 `usage-tray`，遵循其 sanitized collector contract。

### 2.2 授權與致謝

- 保留上游 MIT LICENSE 與 copyright。
- 新增 `CREDITS.md`，列出原始專案、繁中 fork、UsageTray，以及實際採用或改寫的部分。
- 若複用 UsageTray 程式碼，保留其 license notice；若只實作 contract，也在文件中標示設計來源。
- fixture、README、測試 snapshot 與公開截圖不得含真實帳號、路徑或對話資訊。

### 2.3 降低上游分歧

- collector、Codex parser、quota adapter、API schema 與 UI 區塊盡量做成獨立模組。
- 避免把 provider 判斷散落在上游既有檔案。
- 每次發布前再評估一次是否吸收上游安全／資料正確性修正；不追求逐 commit 同步。
- 改名與 package metadata 放在功能穩定後，避免過早擴大 diff。

## 3. 資料契約

### 3.1 Claude token

攝取來源：`%USERPROFILE%\.claude\projects\**\*.jsonl`。

使用欄位：

- `sessionId`、`timestamp`、`cwd`
- `message.model`
- `message.usage.input_tokens`
- `message.usage.output_tokens`
- `message.usage.cache_read_input_tokens`
- `message.usage.cache_creation_input_tokens`

規則：

- 沿用上游 streaming dedupe 與 session reconciliation，先以 regression test 固定行為。
- JSONL 是攝取來源，不是長期保存保證。
- 原始檔日後消失時，rescan 不得刪除已匯入 SQLite 的紀錄。
- session title 若可能由對話衍生，預設不寫入；若保留上游功能，使用設定開關控制並可遮罩，不直接刪除 code path。

### 3.2 Codex token

攝取來源：`%USERPROFILE%\.codex\sessions\YYYY\MM\DD\*.jsonl`。

實際事件關係：

- token 增量：`token_count.payload.info.last_token_usage.*`
- session id：第一筆 `session_meta`，並可由檔名輔助驗證
- 預設模型：`thread_settings_applied.payload.thread_settings.model`
- response item 可能自帶模型；它比 session 預設模型更接近實際生成事件

聚合規則：

1. 每筆 token_count 只加 `last_token_usage`，不可加累積的 `total_token_usage`。
2. parser 維護「當前模型」狀態；遇到新的 thread settings 後才切換後續事件歸屬。
3. response item 有明確 model 時，優先使用該 model；否則使用當前 thread model。
4. 無法可靠配對時記為 `unknown`，不可猜測或回填成最後一個模型。
5. session id 以事件值為主、檔名為校驗；不一致時保留事件值並產生診斷。
6. `cached_input_tokens` 是否為 `input_tokens` 子集由 Phase 1 fixture 與原始事件語意確認；確認前 KPI 分欄顯示，不把兩者相加成「總輸入」。
7. parser schema 以 versioned adapter 處理；未知事件格式跳過並記 sanitized diagnostic，不讓整檔失敗。

必要 fixture：單模型、session 中途換模型、response item model override、缺 session_meta、壞行、半行、追加行、重複事件、未知 schema。

### 3.3 Quota snapshot

UsageTray 實際格式為：

```text
captured_at
agents.{claude,codex}.windows.{five_hour,weekly,weekly_scoped}
```

內部正規化後每列保存：

- `captured_at`
- `provider`
- `source`
- `window_name`
- `available`
- `used_percent`
- `remaining_percent`
- `reset_at`
- `window_duration_mins`
- `error_code`
- `schema_version`

規則：

- 日期範圍只篩選快照歷史，不改變五小時／每週窗口語意。
- 沒有快照的時間不內插；折線在 gap 處中斷。
- reset 邊界在圖上標示；不硬編碼固定星期／時刻，以每筆 `reset_at` 為準。
- 百分比 clamp 到 0–100 只限顯示層；原始異常值保留為診斷，不默默改資料。
- 所有時間先保存 UTC timestamp，UI 再以使用者本地時區顯示。

## 4. Quota 取得策略

### 4.1 原則

UsageTray 不是必要依賴。Agent Usage 依序選擇：

1. 新鮮的 UsageTray sanitized snapshot。
2. Agent Usage 自己上次的安全快照。
3. 內建 collector（功能完成後）。
4. 都不可用時顯示 quota 無資料；token 功能照常運作。

UI 必須顯示 `source`、`captured_at`、資料年齡與 stale 狀態。

### 4.2 第一個可執行切片：UsageTray adapter

- 自動偵測 `%APPDATA%\UsageTray\snapshots.jsonl`。
- 支援設定／CLI 覆寫路徑。
- 只增量匯入 sanitized snapshot，不讀 credential。
- 新鮮資料直接重用；過期資料顯示 stale，不在此切片重抓。
- 未安裝 UsageTray 顯示 quota 尚無資料與可選說明，不影響 token dashboard。

這個切片用來先驗證 quota schema、DB、API 與 UI，不代表公開版永久依賴 UsageTray。

### 4.3 公開版門檻：內建 collector

在標記第一個公開 release 前必須完成：

- Codex：透過 `codex app-server` 的 rate-limit 方法取得 quota。
- Claude：可採用 UsageTray 已驗證的 undocumented OAuth usage endpoint，但 README 必須明示 endpoint 可能變動、失效或觸發服務端限制。
- credential 只以 read-only 方式從既有檔案讀取並在記憶體中使用；不得 refresh、寫回、修改帳號設定，亦不得寫入 log、DB、fixture 或錯誤訊息。
- token 過期或 endpoint 失效時，quota 顯示 unavailable 與人工處理指引，不自動要求使用者安裝 UsageTray，也不自行修改 credential。
- collector 輸出先經 sanitizer，再交給 snapshot repository。
- Codex collector 使用已驗證的 app-server rate-limit 方法；Claude 與 Codex provider 各自獨立，可單獨停用。
- 一個 provider 失敗不影響另一個或 token parser。

Phase 1 先做安全與可行性 spike。已知且由 UsageTray 實際驗證過的 endpoint 可列入白天決策材料；若需要新的逆向工程、refresh、寫回 credential、改帳號設定或無法建立可靠測試，必須停止。是否接受 undocumented endpoint 的維護風險，只能由使用者在白天確認，不得由夜間 agent 自行蓋章。

### 4.4 避免重複抓取

首版採 freshness reuse：

- UsageTray snapshot 在 5 分鐘 freshness window 內，Agent Usage 不發 quota 請求。
- 過期時先顯示 stale，再由使用者設定決定是否更新。
- freshness window 可設定，預設為 5 分鐘；這與 UsageTray 約 300 秒的落地節流相符。

嚴格跨程式 single-fetch 需要 UsageTray 共同遵守 lease／lock／atomic-write protocol，不能只改 Agent Usage 就宣稱完成。因此：

- 不把跨程式 mutex 列為首版完成條件。
- 未經使用者明確同意，不修改 `usage-tray` 專案。
- 若日後確有需求，再另立 `usage-core`／shared refresh protocol 子專案。

## 5. 儲存與增量攝取

### 5.1 獨立資料庫

- Windows 預設：`%LOCALAPPDATA%\AgentUsage\usage.db`
- 可用 CLI／設定檔覆寫，測試使用 temporary directory。
- 不讀寫或 migration `C:\Users\user\.claude\usage.db`。
- 不與 `claude-usage-zh` 共用資料庫。
- DB write 使用 transaction；migration 有 schema version、可重跑且先備份現有 DB。

### 5.2 SQLite 是攝取後的長期事實來源

資料表概念：

- `claude_turns`／`claude_sessions`
- `codex_turns`／`codex_sessions`
- `quota_snapshots`
- `ingestion_files`：來源、path identity、size、mtime、offset、fingerprint、最後狀態
- `schema_metadata`

規則：

- 原始 JSONL 或 snapshot 消失，不刪除已匯入紀錄。
- 「全部」顯示 DB 中實際最早資料日期與覆蓋提示，不暗示完整帳號歷史。
- event identity／unique constraint 保證重跑 idempotent。
- 不依賴 path＋mtime 作唯一 identity；檔案被覆寫或時鐘異常時，以 fingerprint／event identity 校驗。
- SQLite 開 WAL、設定 busy timeout；同時啟動多個 dashboard 時避免 database locked 崩潰。

### 5.3 Rotation 與截斷

- UsageTray snapshot 以 byte offset 增量讀取。
- 若檔案 size 小於舊 offset、Windows file identity 或前綴 fingerprint 不符，視為 rotation／truncate；不依賴 Unix inode。
- 新檔從頭匯入，靠 snapshot unique identity 去重。
- JSONL 最後一行未完成時不提交 offset，等待下次補齊。
- 提供 compact／retention 工具時只清 Agent Usage DB 的可重建 metadata；不自動刪使用者原始資料。

## 6. API 與模組邊界

```text
Claude JSONL ─> Claude Adapter ─┐
Codex JSONL  ─> Codex Adapter  ├─> Ingestion Service ─> Agent Usage SQLite
UsageTray    ─> Quota Adapter  ┘                           │
Built-in collectors ─> Sanitizer ─> Quota Repository      │
                                                           ↓
                                               localhost read-only API
                                                           ↓
                                                   Web Dashboard
```

模組責任：

- adapters：把來源格式轉成 versioned internal records。
- ingestion service：transaction、dedupe、offset、rotation、diagnostic。
- repositories：DB query／migration，不知道 UI。
- collectors：只取得 quota，不直接寫 DB。
- sanitizer：移除敏感資料，輸出 quota contract。
- API：只回傳聚合數字與安全 metadata，不觸發 full scan。
- UI：只依 API schema 顯示，不解析原始檔。

端點可沿用上游 API，但應至少分清：

- `/api/token-data`
- `/api/quota-data`
- `/api/rescan`
- `/api/status`（來源、資料起點、新鮮度、最近錯誤）

`/api/rescan` 只允許 localhost，且用單程序 job lock 防止同一 app 重入。

## 7. UI/UX 設計

### 7.1 設計語言

- 以上游 stable tag 的色彩、字體、卡片、間距、圓角、陰影、table、tooltip 與 chart token 為唯一基準。
- Claude／Codex 用小型標籤與資料序列區分，不各做一套主題。
- Token 與 quota 共用元件，但單位、圖表與資訊層級分離。
- 繁中沿用既有 fork 的熟悉術語；新詞先進術語表，再套入介面。

### 7.2 頁面結構

```text
頁首：產品名／資料更新時間／重新掃描
共用篩選：Provider／Model／Range／Timezone

Token 用量
├─ Provider KPI cards
├─ 每日或每小時 token 圖
├─ 依模型圖表
└─ Session／專案明細與 CSV

Quota 使用率
├─ Claude／Codex 五小時與每週卡片
├─ 重置時間、來源、新鮮度
└─ 使用率趨勢線（gap 中斷、reset marker）

資料覆蓋與隱私
└─ 最早資料日、來源狀態、路徑遮罩狀態
```

### 7.3 篩選語意

- Provider＝全部時，token 圖可並列比較，但不得無標籤相加。
- Model 選項依 provider 動態產生；切 provider 時清除不相容 model filter。
- Range 同時作用於 token 與 quota；quota 只裁切快照時間。
- UI 與 CSV 使用同一 query/filter contract，避免畫面與匯出不一致。
- 時區預設系統時區；日界線、週界線、DST 由同一 time service 計算。

### 7.4 隱私顯示

- 預設 UI 可顯示本機專案 basename，但不顯示完整絕對路徑。
- 提供排除清單與「隱私模式」：專案名雜湊／泛稱、session title 隱藏。
- CSV 預設使用目前隱私模式；匯出完整路徑需明確勾選。
- README screenshot 與 fixture 強制使用 synthetic data。

### 7.5 必要狀態

- 初次掃描、增量掃描、正常、空資料、部分 provider unavailable。
- quota fresh、stale、gap、reset rollover、collector disabled。
- schema drift／部分壞檔但仍可顯示舊資料。
- 長模型名、窄視窗、鍵盤操作、色彩對比與非色彩辨識。

## 8. 分階段實作計畫

每個 Phase 都必須有：獨立 branch/commit、測試結果、`STATUS.md` 更新、下一階段入口條件。模型名稱以執行時可用版本為準，角色優先於品牌版本號。

### Phase 0：Bootstrap 與可重現基線

交付：

- 從固定 upstream tag 建立工作樹與 `codex/agent-usage-bootstrap` branch。
- 保存 upstream 測試結果、API sample、synthetic screenshot baseline。
- 建立 `CLAUDE.md`、`STATUS.md`、`CREDITS.md`、資料契約文件。
- 明確設定 Agent Usage 自己的 DB 路徑與測試 temp path。

執行：Codex 強程式模型。不得更動舊 `claude-usage-zh`、`usage-tray` 或 GitHub remote。

入口：本計畫獲使用者確認。

出口：upstream tests 可重現；工作樹乾淨；文件沒有未完成佔位符。

### Phase 1：資料源與安全 Spike

交付：

- 建立全 synthetic／sanitized fixtures。
- 驗證 Codex 跨事件 join、中途換模型、cached input 語意。
- 驗證 UsageTray nested schema、rotation 與 freshness 行為。
- 研究內建 quota collector 的必要介面、credential 邊界與可測試性，產出供使用者白天裁決的風險報告；此階段不複製或 refresh credential，也不自行決定 go／no-go。

執行：Codex 強程式模型主查；不同模型做資料契約 review。

出口：所有資料假設都有 fixture 或明確標記 unknown；collector 若有安全疑慮則停在報告。

### Phase 2：獨立 DB、Adapter 與增量攝取

交付：

- schema/migration、Claude adapter、Codex adapter、UsageTray adapter。
- idempotency、append、partial line、truncate、rotation、raw deletion retention tests。
- `/api/status` 與資料覆蓋 metadata。

執行：Codex 強程式模型主實作；獨立模型 review migration 與資料正確性。

出口：重跑不重複；原始檔消失不丟歷史；不碰舊 DB。

### Phase 3：Token API 與 Codex UI

交付：

- Claude／Codex token query API、filters、CSV。
- Codex KPI、圖表、session/project 明細。
- 以固定 fixture 與原始 JSONL 聚合結果建立可重現的正確性報告。

執行：Codex 強程式模型；視覺部分遵循上游元件，不先全面翻譯。

出口：token 功能完整；fixture 預期值與 parser／API／UI 聚合結果一致。

### Phase 4：Quota UI（UsageTray adapter slice）

交付：

- quota API、卡片、趨勢、range、gap、reset、fresh/stale/source。
- 沒有 UsageTray 時的可理解 empty state。
- token 與 quota 共用設計 token，單位與圖表分離。

執行：Codex 實作；Fable／Sonnet 類模型做視覺一致性 review。

出口：quota snapshot 歷史可用；未安裝 UsageTray 不影響 token dashboard。

### Phase 5：內建 Quota Collector

本 Phase 不屬於第一個夜間 goal。只有使用者白天確認 undocumented endpoint、read-only credential 與維護風險後，才可建立獨立 goal。

交付：

- 依 Phase 1 go 決策實作 Codex／Claude collector 與 sanitizer。
- read-only 預設、timeout、retry 上限、錯誤隔離、credential redaction tests。
- UsageTray fresh snapshot 優先，避免常見重複抓取。

執行：Codex 強程式模型；另一家強模型做安全 review。

出口：未裝 UsageTray 也能安全取得 quota；若 Phase 1 no-go，本 Phase 不自動繞過限制，公開 release 標記延後。

### Phase 6：繁中在地化與 UI/UX 收斂

交付：

- 術語表、所有可見字串、錯誤訊息、tooltip、empty state。
- 隱私模式、排除清單、響應式與 accessibility。
- synthetic data 的桌面／窄版 screenshot 與視覺回歸。

執行：Fable／Sonnet 類模型做繁中與視覺 review；Codex 修正與測試。

出口：沒有未翻譯 UI；新增區塊符合上游設計語言。

### Phase 7：硬化、命名與發布候選

交付：

- 全測試、效能、安全、打包、安裝／升級／回滾測試。
- README、CREDITS、CHANGELOG、資料遷移與隱私文件。
- 最終套件名衝突檢查與 release candidate。
- 舊 `claude-usage-zh` 只在新版本驗收後另行結案；未經明確要求不修改。

執行：不同模型做最終 blind review；Codex 處理阻斷缺陷。

出口：所有發布門檻通過；推 GitHub／建 release 仍需使用者明確授權。

## 9. 測試與驗收

### 9.1 Parser／攝取

- Codex 實際 `payload.info.last_token_usage` 路徑。
- model／session 跨事件 join、中途換模型與 unknown fallback。
- cached input 子集語意固定在測試與 UI 文案。
- 重複事件、壞行、半行、append、truncate、rotation、mtime rollback。
- 原始檔消失後 DB 歷史仍存在。
- Claude 上游 regression 全數保留。

### 9.2 原始資料驗證

- 每個 fixture 直接列出預期 token totals、session、模型與日期歸屬；parser 輸出必須逐欄相等。
- 使用同一資料集合、同一時區與同一日期邊界測試每日／每週聚合；差異必須能用 dedupe、schema 或邊界規則逐筆解釋。
- 對真實本機資料只輸出 sanitized aggregate，人工抽樣回查原始事件與 dashboard 結果，不將敏感原始檔納入 repo。
- quota 以 sanitized source snapshot 逐欄相等，不以畫面 OCR 驗證。

### 9.3 API／UI

- Provider／model／range／timezone 組合。
- Token 與 quota 不互相污染；UI／CSV filter 一致。
- gap 不連線、reset marker 正確、stale 顯示來源與年齡。
- 隱私模式不洩漏 cwd、title；synthetic screenshot 無本機資訊。
- 鍵盤操作、焦點、對比、窄視窗、長模型名稱。

### 9.4 安全

- secret scanning 覆蓋 repo、fixture、log、snapshot、錯誤訊息。
- collector timeout／retry 有上限，不造成 API flood。
- localhost bind 明確；不得默認暴露 LAN。
- 路徑 traversal、任意 history path、CSV formula injection 有測試。
- API 不回傳完整 raw path、prompt 或 raw provider response。

### 9.5 效能與可靠性

- Phase 0 先記 baseline，再定 budget；不在沒有量測前硬猜毫秒數。
- full scan 與第二次 no-change scan 分別 benchmark。
- API query 不觸發 full scan。
- 大型 snapshot／session fixture 測 memory ceiling。
- migration 中斷、DB locked、磁碟空間不足時不損壞舊資料。

## 10. 夜間多階段 Goal 執行契約

使用者確認本版後，第一個夜間 goal 只執行 Phase 0 → Phase 1。使用者白天驗收 spike 報告與資料契約後，才另建第二個 goal 執行 Phase 2 → Phase 4。Phase 5 內建 collector 一律是白天決策後才可開始；Phase 6／7 不放入第一個夜間 goal，且不得自行發布。

執行機制：使用 Codex goal mode；建立 goal 時明確設定本次 token budget。當 goal 使用量達該 budget 的 80% 或平台回報接近上限時，停止新增工作，先完成當前測試、commit 與 `STATUS.md`，再結束本次 goal。

### 10.1 自主權範圍

夜間允許：

- 在 `D:\claude-projects\agent-usage` 內建立／修改程式、測試與文件。
- 讀取 Claude／Codex／UsageTray 的必要資料結構；fixture 必須 sanitized。
- 建 branch、commit、執行本機測試與啟動 localhost smoke test。
- 安裝 Phase 0 已寫入 lockfile 的相依套件，只限本專案環境；夜間不得自行引入 lockfile 外的新套件。

夜間禁止：

- 修改 `C:\Users\user\.claude\`、舊 `claude-usage-zh` 或 `usage-tray`。
- push、建立 PR、發布 package／release、改 GitHub repo、刪除資料。
- 寫入 credential、啟用 OAuth refresh、變更帳號設定。
- 為了通過測試而放寬隱私或資料正確性規則。

### 10.2 每階段 checkpoint

每一個已獲授權執行的 Phase：

1. 先更新 `STATUS.md` 為 in-progress。
2. 只做該 Phase 範圍。
3. 跑該 Phase 測試與既有 regression。
4. 由執行模型完成機械檢查；另外產出可供白天人工或另一模型驗收的 diff、secret、未追蹤檔與資料路徑證據，不把自我審查當成最終驗收。
5. 測試通過才 commit；commit message 包含 phase。
6. 更新 `STATUS.md`：完成項、證據、已知限制、下一步。

失敗時保留可重現證據，不用破壞性 git 操作，不把失敗狀態 commit 成「完成」。

### 10.3 必須停止 Goal 的條件

- 需要使用者 credential、OAuth refresh、寫回 credential 或外部帳號操作。
- Phase 5 內建 collector 尚未取得使用者白天明確裁決。
- 需要修改其他專案或紅區。
- 資料契約與實查相衝突，且兩種解釋會改變 token／quota 數字。
- migration 有資料遺失風險或無法安全回滾。
- 測試連續三次仍因同一根因失敗，且沒有新的安全路徑。
- 需要 push／publish／刪除／付費服務。
- 額度達到預設停損門檻；先完成當前測試、commit、更新 `STATUS.md`，再停止，不開始下一個 Phase。

停止時將 goal 標為 blocked，`STATUS.md` 寫清楚單一阻塞點與建議選項；其餘不依賴的測試／文件可先完成。第一個夜間 goal 的正常終點是 Phase 1 報告完成，不是自動跨入 Phase 2。

### 10.4 睡醒後的交付摘要

- 已完成到哪個 Phase／commit。
- 測試數、通過／失敗、benchmark 與原始資料驗證結果。
- 可直接打開的 localhost 啟動方式與 screenshot（若 UI 已完成）。
- 安全／隱私檢查結果。
- blocked 或延期項目及理由。
- 不宣稱未驗證功能已完成。

## 11. 交接與恢復

`STATUS.md` 是執行狀態唯一入口；`PLAN.md` 是範圍與決策真本。接手者必須先讀專案 `CLAUDE.md`、`PLAN.md`、`STATUS.md`，再看 `git status`、`git diff`、最近 commits。

階段邊界換手：

1. 更新 `STATUS.md`。
2. 測試已完成且變更一致時 commit。
3. handoff prompt 指定目前 Phase、下一個可執行步驟、阻塞與測試命令。
4. 新模型不得重做已確認架構；若發現事實衝突，記錄 evidence 後停在決策點。

突然額度耗盡時，接手者以工作樹、最近 commit 與測試結果重建狀態，不猜測未完成項目。

## 12. Sol 盲點審查結論

除 Fable review 已指出的項目外，本版新增處理：

1. **Schema drift**：Codex／UsageTray 都可能改事件格式，因此 adapter 與內部 contract 需版本化，未知格式不能拖垮全檔。
2. **時區與日界線**：原始事件驗證、每日圖與 quota reset 若時區不同會產生假差異，統一保存 UTC、查詢時套本地時區。
3. **mtime／offset 不可靠**：rotation、truncate、時鐘回撥會破壞單純增量策略，需 fingerprint＋event identity。
4. **SQLite 併發與中斷**：多程序、migration 中斷、磁碟不足要有 WAL、timeout、transaction 與備份。
5. **公開輸出攻擊面**：CSV formula injection、任意路徑、錯誤訊息洩密、LAN bind 都納入安全測試。
6. **內建 collector 的隱性擴權**：先安全 spike；已知 UsageTray 驗證過的 undocumented endpoint 只能列入白天決策，遇新的逆向工程、credential refresh、寫回或帳號設定變更就停，不因夜間自動化而越權。
7. **驗證必須可重現**：不依賴另一個工具的 dedupe 口徑；以 versioned fixture、明確事件語意與逐筆預期值驗證 parser，真實資料僅做 sanitized 抽樣回查。
8. **公開版與自用 MVP 的矛盾**：MVP 先重用 UsageTray 以降低風險；公開 release 是否接受已知 undocumented Claude endpoint，必須由使用者白天裁決，不能由夜間 goal 自行決定。
9. **無人值守的完成幻覺**：每 Phase 有出口、commit、證據與停止條件；不允許把部分成功包裝成全部完成。

## 13. 使用者確認後的第一步

1. 建立第一個夜間 goal：只執行 Phase 0–1，並設定 token budget 與 80% 停損。
2. Phase 0 鎖定 upstream tag、建立專案規則／狀態／credits 與可重現 baseline。
3. Phase 1 用 synthetic fixtures 驗證資料契約與 collector 安全可行性，產出白天決策報告。
4. Phase 1 checkpoint 後停止，等待使用者驗收；不得自動進入 Phase 2。

本計畫確認不等於授權 push、發布、修改 UsageTray、修改舊專案或寫入 credential。

## 14. 已確認的 quota 風險決策

使用者已確認接受以下交換：Agent Usage 可以用 read-only credential 與已由 UsageTray 驗證的 undocumented Claude usage endpoint 自行取得 quota；代價是該 endpoint 未來可能改變或失效，屆時只影響 Claude quota 顯示，不影響 token 歷史與其他 dashboard 功能。

本機使用情境優先讀取 UsageTray 的新鮮 sanitized snapshot，不重複發出 quota 請求。內建 collector 不自動 refresh、不寫回 credential，也不把 quota 當成官方帳務紀錄。
