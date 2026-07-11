# Agent Usage Dashboard 開發計畫

> 狀態：設計與資料源規劃中，尚未開始功能實作
>
> 日期：2026-07-12
>
> 工作目錄：`D:\\claude-projects\\agent-usage`

## 1. 產品定位

建立一個本機優先的繁體中文 Agent Usage Dashboard，整合：

1. Claude Code token 用量。
2. Codex token 用量。
3. Claude 與 Codex 的帳號 quota 使用率與歷史趨勢。

產品名稱暫定為 **Agent Usage Dashboard**，專案目錄暫定為 `agent-usage`。

本專案的網頁視覺主題以 `phuryn/claude-usage` 的最新版為準；繁體中文則沿用 `joshhu/claude-usage` 的術語與翻譯品質，不保留舊版繁中 fork 的獨立視覺改版。

## 2. 專案來源與歷史

### 2.1 上游基礎

- 原始專案：[phuryn/claude-usage](https://github.com/phuryn/claude-usage)
- bootstrap 目標：上游 v1.5.5 或開始實作前重新確認的最新 stable tag
- 使用 upstream tag 固定基線，不直接跟隨會移動的 `main`

上游已包含多項後續修正，包括 Fable/Mythos/Opus 4.8 定價、日期與時區修正、schema migration、每日費用線、session title、subagent attribution、Docker／uv／pipx 等。

### 2.2 繁體中文參考

- 繁中 fork：[joshhu/claude-usage](https://github.com/joshhu/claude-usage)
- 用途：翻譯參考、繁中術語表、致謝來源
- 不直接把舊 fork 當成新產品的程式碼基礎

新專案保留 MIT 授權與來源致謝，另增 `CREDITS.md` 說明原始專案、繁中 fork、UsageTray 與本專案新增的 Codex 整合。

### 2.3 UsageTray 的角色

`usage-tray` 保持獨立，繼續負責 quota collector 與 sanitized history。新 dashboard 讀取 UsageTray 的安全快照，不合併 Tauri tray UI，也不讀取 credential 內容。

## 3. 範圍與非目標

### 3.1 本期範圍

- Claude token：input、output、cache read、cache creation、模型、session、專案。
- Codex token：input、cached input、output、reasoning output、total、模型、session、時間。
- Quota：Claude／Codex 的五小時與每週使用率、重置時間、歷史快照趨勢。
- 共用日期範圍、服務篩選、模型篩選、圖表、明細表與 CSV 匯出。
- 本機 localhost dashboard，維持既有安全邊界。

### 3.2 明確不做

- 不把 Claude 與 Codex 的 token 混成一個無法解釋的總數。
- 不把 token 數與 quota 百分比畫在同一個座標軸。
- 不保存 prompt、完整對話、cookie、session key、access token 或 refresh token。
- 不在第一期重做 UsageTray 的 Windows tray UI。
- 不做雲端同步、遙測或帳號服務。

## 4. 資料源與資料契約

### 4.1 Claude token

來源：`%USERPROFILE%\\.claude\\projects\\**\\*.jsonl`。

主要欄位：

- `sessionId`
- `timestamp`
- `cwd`
- `message.model`
- `message.usage.input_tokens`
- `message.usage.output_tokens`
- `message.usage.cache_read_input_tokens`
- `message.usage.cache_creation_input_tokens`

沿用上游 scanner 的 streaming dedupe 與 session reconciliation 行為。

### 4.2 Codex token

來源：`%USERPROFILE%\\.codex\\sessions\\YYYY\\MM\\DD\\*.jsonl`。

Codex 原始檔案具有 `token_count` 事件與：

- event timestamp
- `last_token_usage.input_tokens`
- `last_token_usage.cached_input_tokens`
- `last_token_usage.output_tokens`
- `last_token_usage.reasoning_output_tokens`
- `last_token_usage.total_tokens`
- session 與模型 metadata

必須使用每次事件的 `last_token_usage` 作為該回合用量；`total_token_usage` 是累積值，不得重複加總。

`ccusage codex daily --json` 作為驗證基準，不作為 dashboard 每次啟動時的唯一資料來源。

### 4.3 UsageTray quota

來源：UsageTray 的 sanitized snapshot history，例如 `%APPDATA%\\UsageTray\\snapshots.jsonl`。

保留安全欄位：

- `captured_at`
- provider／source
- `available`
- window name
- `used_percent`
- `remaining_percent`
- `reset_at`
- `window_duration_mins`
- error code

quota 的日期範圍篩選代表「顯示哪段快照歷史」，不改變五小時或每週窗口本身。沒有快照的舊日期顯示無資料，不自行推算。

### 4.4 公開發布時的 quota 取得與 UsageTray 重用

公開 repo 不包含任何使用者的快照、credential、token 或歷史資料；只包含 quota collector、connector、schema、設定說明與 sanitized sample。

Agent Usage Dashboard 不要求使用者安裝 UsageTray。它本身要能取得 Claude／Codex quota；若使用者同時安裝 UsageTray，則優先重用 UsageTray 的最新 sanitized snapshot，避免重複呼叫來源 API。

#### 模式 A：Agent Usage 內建 collector（無 UsageTray 也可用）

- 直接依照 UsageTray 的 stable collector contract 取得 Codex／Claude quota。
- Codex 使用 `codex app-server` 的 rate limit 方法。
- Claude 使用 Claude Code OAuth usage 方法；credential 僅在記憶體中使用。
- collector 只產生 sanitized JSON，不保存 raw credential、prompt 或 conversation。
- OAuth refresh 必須有明確設定與 read-only fallback，不得默默修改使用者設定。

#### 模式 B：偵測並重用 UsageTray

- 自動搜尋 `%APPDATA%\\UsageTray\\snapshots.jsonl`。
- 允許設定或 CLI 以 `--usage-tray-history PATH` 覆寫路徑。
- 若快照仍在 freshness window 內，直接使用 UsageTray 資料，不重新抓 Claude／Codex quota。
- UI 顯示來源為 `UsageTray snapshot`、captured_at 與資料年齡。
- 若快照過期，先顯示上一筆安全資料與 stale 標記，再依設定決定是否由 Agent Usage collector 更新。

#### 防止重複抓取

- UsageTray 快照仍在 freshness window 內時，Agent Usage 完全不發出 quota 請求。
- Agent Usage 更新前檢查 captured_at／檔案 mtime；這能避免最常見的重複抓取。
- 更新時使用 single-flight lock／跨程序 mutex，避免 UsageTray 和 Agent Usage 同時呼叫同一來源。
- Agent Usage 寫入自己的 read model 時只匯入結果，不複製 credential。
- 若 UsageTray 正在更新，Agent Usage 等待或讀取上一筆，不另開第二次請求。
- 必須注意：lock 只能阻止同時請求，不能單獨阻止「UsageTray 先抓一次、Agent Usage 稍後又抓一次」。

若要保證跨程式的嚴格 single-fetch，Phase 2 需要建立共享 refresh protocol：

- 共享 snapshot／refresh lease 的位置與 schema。
- 兩個程式都遵守相同 freshness、lock、captured_at 與 atomic-write 規則。
- 可選方案是修改 UsageTray 讀寫 shared cache，或抽出兩邊共用的 `usage-core` collector package。
- 在 shared protocol 完成前，Agent Usage 對 UsageTray 採「新鮮即重用、過期才 fallback」策略，並在 UI 顯示來源與資料年齡。

#### 長期演進：共享 collector core

若兩個專案未來需要完全一致的即時行為，再把 provider collector 抽成獨立的 `usage-core`／contract package，由 UsageTray 和 Agent Usage 共用。第一期先以 contract、snapshot cache 與 single-flight lock 降低耦合，不直接重構 UsageTray。

UsageTray 為 MIT 授權；若日後重用其程式碼，必須保留 copyright／license／來源說明，並由 Agent Usage 承擔後續同步與安全維護。

### 4.5 統一讀取模型

原始資料仍分來源保存；dashboard 可以使用一個 SQLite read model 加速查詢：

- 既有 Claude `turns`／`sessions`。
- `codex_turns`：每次 Codex token_count 回合。
- `quota_snapshots`：由內建 collector 或 UsageTray snapshot 產生的 sanitized snapshots，保留 source 欄位。
- `processed_codex_files`：Codex 增量掃描進度。
- 必要時使用 schema metadata 做 migration versioning。

不把 prompt 或 raw transcript 寫入新的資料表。

## 5. 系統架構

```text
Claude JSONL ─┐
Codex JSONL  ─┼─> incremental collectors ─> local SQLite read model
UsageTray ────┘                                      │
                                                     ↓
                                            localhost HTTP API
                                                     ↓
                                           Agent Usage Dashboard
```

### 5.1 增量掃描

- Claude：保留上游的 processed-file／message dedupe。
- Codex：以檔案 path、mtime、line count 或安全 event identity 增量讀取。
- UsageTray：只匯入新增快照，避免每次啟動重新解析完整歷史。
- 重複啟動不得重複累加 token。

### 5.2 API

可延伸現有 `/api/data`，加入明確 provider／metric 欄位；必要時拆成：

- `/api/token-data`
- `/api/quota-data`
- `/api/rescan`

API 回傳只包含圖表與表格需要的聚合數字。

## 6. UI/UX 設計

### 6.1 設計來源

- 以上游最新版的色系、字體、卡片、間距、圓角、陰影和圖表 tokens 為唯一視覺基準。
- 不保留舊繁中 fork 的獨立 re-theme。
- 繁中只替換文字，不建立另一套 component style。

### 6.2 頁面結構

```text
共用篩選列
├─ Provider：Claude／Codex／全部
├─ Model：依 provider 動態顯示
└─ Range：今天／本週／本月／7 天／30 天／全部

Token 用量
├─ Claude KPI cards
├─ Codex KPI cards
├─ 每日／每小時 token 圖
├─ 依模型圖表
└─ Session／專案明細

Quota 使用率
├─ Claude 5 小時／每週卡片
├─ Codex 5 小時／每週卡片
├─ 重置時間與資料新鮮度
└─ quota 使用率趨勢線
```

### 6.3 視覺一致性規則

- Token 與 quota 使用同一套卡片、按鈕、表格、tooltip 與圖例。
- 不用 provider-specific 的完全不同配色；以標籤、欄位與單位區分。
- Token 圖使用 token 單位；quota 圖使用百分比單位。
- Codex 沒有 cache creation 時顯示 `—`，不假造 0。
- Codex reasoning output 可作為獨立欄位或可切換資料序列。

### 6.4 必要畫面狀態

- 正常有資料
- 初次掃描／載入中
- 無歷史資料
- Claude unavailable
- Codex unavailable
- UsageTray snapshot 暫停更新
- quota reset rollover
- 長模型名稱與窄視窗

## 7. 分階段執行與模型分工

模型名稱以實作當時可用的最新版本為準；以下是角色分工，不要求所有階段都由同一模型完成。

### Phase 0：基線與 bootstrap

- 固定 upstream tag。
- 建立新 repo／branch。
- 保存上游原版 screenshot、測試結果與 API baseline。
- 建立 `PLAN.md`、`CREDITS.md` 與資料契約草稿。

建議：Codex 強程式模型（目前可用時優先 GPT-5.5 等級）。

### Phase 1：資料源 spike

- 建立 Claude、Codex、UsageTray fixture。
- 驗證 Codex 每回合 token、模型、session 和 timestamp 關聯。
- 驗證 quota snapshot 的 reset 與缺資料行為。

建議：Codex 強程式模型；完成後由 Claude Sonnet 4.6 做獨立資料契約審查。

### Phase 2：繁中在地化

- 使用 `joshhu/claude-usage` 建立術語表。
- 套用繁中 UI 字串、提示、欄位與錯誤訊息。
- 不改上游視覺 tokens。
- 補繁中 dashboard／sidebar 測試。

建議：Claude Sonnet 4.6 或 Fable 5 做語言與介面審查；機械式替換可用較小模型，但不讓小模型決定術語。

### Phase 3：資料層與 API

- 實作 Codex incremental scanner。
- 建立 Codex／quota tables 與 migration。
- 延伸 API 與日期範圍查詢。
- 確認不破壞既有 Claude DB。

建議：Codex 強程式模型主實作，Claude Sonnet 4.6 做獨立 review。

### Phase 4：前端整合

- 依上游原版 component／CSS／chart patterns 加入 Codex token 區塊。
- 加入 quota 區塊與趨勢圖。
- 共用 filter、range、loading、empty、error states。
- 完成設計稿與實際畫面 screenshot。

建議：Codex 強程式模型實作；Fable 5 或 Sonnet 4.6 做視覺一致性 review。

### Phase 5：驗證與硬化

- 完成單元、契約、整合、UI smoke、回歸、隱私與效能測試。
- 與 `ccusage codex daily --json` 交叉比對。
- 完成第一次 full scan 與第二次 incremental scan benchmark。

建議：換另一家模型做獨立 review，避免同一模型自己驗證自己的假設。

### Phase 6：改名與發布準備

- 產品名稱：Agent Usage Dashboard。
- 目錄／repo 名稱：待最後確認，暫定 `agent-usage`。
- 更新 README、CLI、頁面標題、credits、CHANGELOG。
- 保留舊名稱相容 alias 一個版本週期。
- GitHub fork／repository rename 最後處理。

## 8. 測試與驗收標準

### 8.1 Parser 單元測試

- Codex `token_count` 使用 `last_token_usage`。
- 不重複累加 `total_token_usage`。
- 重複 JSONL、壞行、半行、追加行。
- Codex model／session／timestamp mapping。
- Claude 既有 streaming dedupe 不退化。
- UsageTray snapshot 缺漏、reset、error code。

### 8.2 Contract test

- 指定日期的 Codex dashboard 結果與 `ccusage codex daily --json` 比對。
- 指定 session 的 input、output、cached、reasoning、total 比對。
- 成本只作估算檢查，不作 quota 正確性的依據。

### 8.3 API／UI 測試

- Provider、model、日期範圍篩選。
- Token 與 quota 不互相污染。
- 無資料、來源 unavailable、snapshot stale 時有明確訊息。
- 圖表 tooltip、表格排序、CSV 欄位。
- Desktop、窄視窗、長模型名稱與錯誤狀態。

### 8.4 安全與效能

- 不保存 prompt、credential、cookie、token、raw response。
- 預設只 listen localhost。
- 無變更的第二次啟動只走增量路徑。
- API 不因查詢而重新掃描全部 raw files。
- 先記錄 baseline，再設定合理的啟動與 API latency budget。

## 9. Runtime 資料與遷移

- 不把 `~/.claude/usage.db` 或 `%APPDATA%\\UsageTray\\snapshots.jsonl` 放入 Git。
- 新 app 開始前先備份／確認既有 DB 可讀。
- Claude 既有 tables 以 migration 擴充，不直接刪除重建。
- Codex／quota 新資料表可以從現有 raw history 回填。
- 回填完成後再啟用增量掃描。

## 10. 改名策略

### 新名

- 產品顯示名：Agent Usage Dashboard
- 暫定資料夾：`agent-usage`
- 最終 CLI 名稱：`agent-usage` 或同等不與既有套件衝突的名稱

### 舊名相容

- `claude-usage-zh` 保留為舊版參考，不直接覆蓋。
- `claude-usage` command 可保留一個 deprecation alias。
- README 說明新舊名稱與遷移方式。
- GitHub repository rename 在功能完成、測試通過後才做。

## 11. Codex → Claude 交接流程

接近 Codex quota 上限時，在階段邊界執行 handoff：

1. 更新主專案 `STATUS.md`：現況、最近完成、下一步、地雷。
2. 將已完成變更 commit。
3. 產生接手 prompt 並放入剪貼簿。
4. 切換到 Claude，貼上 prompt。
5. Claude 先讀 `CLAUDE.md`、`STATUS.md`、`PLAN.md`，再跑 `git status`／`git diff`。
6. 從 `下一步` 繼續，不重新設計已確認的架構。

建議接手 prompt：

```text
Read CLAUDE.md, PLAN.md, and STATUS.md in D:\\claude-projects\\agent-usage.
Run git status and git diff first.
Continue from the next-step section of STATUS.md.
Follow the approved Agent Usage Dashboard plan; do not redesign the data model or UI theme.
Update STATUS.md and commit when the current phase is complete.
```

若突然耗盡來不及更新 STATUS，Claude 仍應先以 `git status`／`git diff` 讀取實際工作樹，再依本計畫和最近 commit 判斷狀態。

## 12. 目前決策與下一步

已確認：

- 新產品不直接改造舊 `claude-usage-zh`。
- 上游原版視覺主題為設計基準。
- 繁中 fork 只提供翻譯與術語參考。
- UsageTray 保持獨立 collector。
- Codex token 與 quota 分成不同 metric 區塊。

下一步：

1. 鎖定 bootstrap 的上游 stable tag。
2. 初始化新 repo／branch，但先不做功能實作。
3. 建立資料契約 fixture 與翻譯術語表。
4. 使用者審閱本計畫後，才進入 Phase 0／Phase 1。
