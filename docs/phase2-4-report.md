# Phase 2–4 implementation report

日期：2026-07-12（台灣時間）

## 已完成

- Agent Usage 使用獨立 SQLite：Windows 預設 `%LOCALAPPDATA%\\AgentUsage\\usage.db`，可用 `AGENT_USAGE_DB` 覆寫。
- 保留 upstream Claude tables；新增 `codex_turns`、`quota_snapshots`、`ingestion_files` 與 `agent_schema_meta`。
- Codex adapter 讀取 `payload.info.last_token_usage`，處理 session meta、thread model、response-item model 與 unknown event。
- 實機驗收發現 Codex 真實事件外層是 `event_msg`、內層才是 `payload.type`；adapter 已支援並回補解析，現有本機資料已讀到 416 筆 Codex token events。
- Codex／UsageTray JSONL 支援 offset 增量、partial line、truncate／rotation 的 size＋fingerprint 防禦、重跑去重與原始檔刪除後保留 DB 歷史。
- Dashboard data 增加 Codex daily/session data、quota snapshots 與 ingestion status。
- 新增 `/api/token-data`、`/api/quota-data`、`/api/status`，支援 provider、model、日期範圍查詢。
- UI 增加同一套上游深色卡片語言的 Agent Usage quota 區塊與 Codex token 區塊，包含 KPI、圖表、source／freshness／stale、gap、reset time、CSV。
- UsageTray 新鮮快照優先；五分鐘後顯示 stale，不會自動呼叫內建 Claude collector。
- 沒有 UsageTray 時 token dashboard 仍可運作，quota 顯示明確 empty state。

## 驗證

- `python -m unittest discover -s tests -v`
- 155 tests passed。
- 新增測試涵蓋：Codex 跨事件 join、中途換模型、累積 total 不重複、partial line、增量／重跑／刪檔保留、UsageTray nested flatten、獨立 DB、dashboard data 與 API routes。
- `python -m py_compile` 已通過所有新增與修改的 Python modules。

## 明確未做

- 尚未實作內建 Claude quota collector，也沒有讀取或 refresh 真實 credential。
- 尚未全面套用繁體中文翻譯。
- 尚未做真實資料的第一次 full scan、瀏覽器視覺人工驗收或發布流程。
- 尚未修改 `usage-tray`、`claude-usage-zh`、`C:\\Users\\user\\.claude\\`，也沒有 push 或發布。

## 下一個人工 checkpoint

使用者啟動 localhost dashboard，確認 Codex token 與 UsageTray quota 區塊的實際資料、篩選、CSV 與視覺一致性；確認後才決定是否進入內建 collector／繁中在地化階段。
