# Phase 1 safety and data-source report

日期：2026-07-12（台灣時間）

## 已完成證據

- upstream v1.5.5 固定在 commit `3eea154474e93761f774ed38beeaf45baf838a45`。
- 上游 regression suite：Python 3.12.10，147 tests passed。
- synthetic fixture validation：3 個 JSONL 與 1 個 JSON 全部可解析。
- fixture 未包含真實路徑、credential、token、prompt 或對話。

## Codex contract findings

- `token_count` 的 usage 位於 `payload.info.last_token_usage`。
- session id 由 `session_meta` 提供；thread model 由 `thread_settings_applied` 提供；response item 可能提供 model override。
- `total_tokens` 是該事件的累積值，不能跨事件直接相加。
- `cached_input_tokens` 與 `input_tokens` 的子集關係尚未由真實事件充分確認，後續 parser 必須先分欄保存。
- `tests/fixtures/codex/mixed-model-session.jsonl` 已涵蓋中途換模型與未知事件。

## UsageTray contract findings

實查 sibling `usage-tray/docs/COLLECTOR-CONTRACT.md`、collector 與 history helper：

- collector schema：`usage-tray.collector.v0`。
- snapshot schema：`usage-tray.snapshot.v0`。
- top-level 使用 UTC `captured_at` 與 `agents.codex`／`agents.claude`。
- quota windows 為 nested `agents.<provider>.windows.<window>`，不是平鋪欄位。
- history helper 的 `DEFAULT_MIN_INTERVAL_SEC` 是 300 秒；Agent Usage 預設 freshness window 設為 5 分鐘。
- Codex quota 使用 `account/rateLimits/read`。
- Claude quota 使用 `GET https://api.anthropic.com/api/oauth/usage`，文件明示它不是公開穩定 endpoint。
- Claude collector 預設可讀取 `~/.claude/.credentials.json`，並可能 refresh 後寫回；Agent Usage Phase 1 不執行這個流程。
- UsageTray 本身目前沒有 snapshot rotation；Agent Usage 只做防禦性 offset／size／fingerprint 處理，不替 sibling project 修改 rotation。

## 安全決策

Phase 1 不實作、不呼叫內建 quota collector，不讀取真實 credential，也不做 OAuth refresh。已知 endpoint 與 read-only credential 方案只形成白天給使用者裁決的風險材料。

若未來獲准實作：

1. 只讀取現有 access token 到記憶體。
2. 禁止 refresh、寫回 credential 與修改帳號設定。
3. endpoint 失效或 token 過期時回報 unavailable，不自行修復。
4. collector 輸出先 sanitizer，再進 quota repository。
5. README 必須說明 undocumented endpoint 的維護與失效風險。

## 尚未解決、交給白天決策的問題

- 是否接受 Claude undocumented endpoint 作為公開版可選能力。
- 未 refresh 時 token 過期的 UX 與人工處理指引。
- 是否需要另立 `usage-core`／shared refresh protocol；本 goal 不修改 UsageTray。
- Codex response-item model override 在所有 schema 變體中的可靠性。

## Phase 1 結論

資料契約與安全邊界已足以進入白天人工驗收；不自動進入 Phase 2，也不在夜間 goal 中決定內建 collector 的 go／no-go。
