# Agent Usage Dashboard（繁體中文）

[English README](README.md)

這是一個在本機執行、重視隱私的 Claude Code 與 Codex 用量儀表板。

本專案 fork 自 [phuryn/claude-usage](https://github.com/phuryn/claude-usage)，保留原本的 Claude Token 報表，並加入：

- Codex Token 用量、每日／每小時、模型、專案與工作階段分析
- UsageTray 相容的五小時與每週 quota 快照
- Claude 與 Codex 的摘要比較
- 繁體中文介面、圖表標籤與提示文字

## 先知道的限制

Quota 是「目前用量狀態」，不是 Token 歷史。Claude quota 採取唯讀方式讀取本機登入狀態與用量端點；如果 Claude 修改端點、登入狀態過期，只有 quota 區塊可能變成過期或無資料，Token 報表仍可使用。

如果本機已安裝 UsageTray，Agent Usage 會優先使用它產生的已清理快照，避免重複請求。程式不會自動更新或寫回 Claude 憑證；quota 也不應被視為官方帳單紀錄。

## 會讀取哪些資料

- Claude Code CLI 的本機 JSONL 紀錄
- VS Code 裡的 Claude Code 工作階段
- Codex 的 `~/.codex/sessions/` 工作階段 JSONL
- UsageTray 相容的 quota 快照（若本機有可用資料）

不包含 Cowork 工作階段，因為它在伺服器端執行，不會產生本機 JSONL 紀錄。

## 需求

- Python 3.8 以上
- 不需要第三方 Python 套件，使用標準函式庫

## 快速開始

不需要 `pip install`、虛擬環境或建置步驟。

### Windows

```powershell
git clone https://github.com/wakeuplate/agent-usage
cd agent-usage
python cli.py dashboard
```

瀏覽器開啟 <http://localhost:8080/>。

### macOS／Linux

```bash
git clone https://github.com/wakeuplate/agent-usage
cd agent-usage
python3 cli.py dashboard
```

### Docker

```bash
git clone https://github.com/wakeuplate/agent-usage
cd agent-usage
bash scripts/run-docker.sh
```

Docker 會把 Claude 來源目錄以唯讀方式掛載，SQLite 資料庫放在獨立的 Docker volume。

## 常用指令

```bash
# 掃描 JSONL，寫入 Agent Usage 專用資料庫
python cli.py scan

# 顯示今天的模型用量
python cli.py today

# 顯示最近七天的每日與模型用量
python cli.py week

# 顯示累計統計
python cli.py stats

# 掃描並開啟儀表板
python cli.py dashboard

# 指定主機與連接埠
python cli.py dashboard --host 0.0.0.0 --port 9000
```

掃描是增量式的，會記錄檔案路徑、修改時間與已處理行數；再次執行時只處理新增或變更的資料。

## 資料與隱私

Agent Usage 使用獨立資料庫：

```text
Windows：%LOCALAPPDATA%\AgentUsage\usage.db
其他系統：依環境變數 AGENT_USAGE_DB 或程式預設值
```

程式不會遷移、修改或寫入 `C:\Users\user\.claude\usage.db`。Codex 專案名稱只使用工作目錄推導出的簡短標籤，不會把完整本機路徑顯示在儀表板或 CSV。

測試使用合成或清理過的 fixture，不會掃描使用者的真實歷史資料。

## Codex 報表能做到什麼

只要 Codex JSONL 有提供對應欄位，儀表板會呈現：

- 每日 Token
- 平均每小時 Token 與回合
- 依模型
- 依專案
- 依工作階段
- 輸入、輸出與推理輸出
- 依 OpenAI Token 價格表估算的 credits

Credits 不是美元，也不是訂閱額度餘額。若來源沒有 Claude 對應欄位，程式會明確保留資料限制，不會自行猜測，因此 Codex 不一定能完全複製 Claude 的每一張圖。

## 價格估算

Claude 成本依 Anthropic API 價格（2026 年 6 月）計算：[claude.com/pricing#api](https://claude.com/pricing#api)。這只是 API 價格換算；如果你使用 Pro 或 Max，實際付費方式是訂閱制，不是逐 Token 計費。

Codex 顯示的是 credits，依 Token-based rate card 計算，並與 Claude 的美元成本分開。

## 上游與授權

- 上游專案：[phuryn/claude-usage](https://github.com/phuryn/claude-usage)
- 繁體中文用語參考：[joshhu/claude-usage](https://github.com/joshhu/claude-usage)
- UsageTray schema／collector 行為參考：MIT 授權的 usage-tray 專案
- 授權：[MIT](LICENSE)

規劃、審查與階段報告保留在 [`docs/archive/20260712/`](docs/archive/20260712/)，只是開發歷史，不是執行儀表板的必要檔案。
