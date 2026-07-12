# Agent Usage Dashboard（繁體中文）

[English README](README.md)

這是一個在本機執行、重視隱私的 Claude Code 與 Codex 用量儀表板。

本專案 fork 自 [phuryn/claude-usage](https://github.com/phuryn/claude-usage)，保留原本的 Claude Token 報表，並加入：

- Codex Token 用量、每日／每小時、模型、專案與工作階段分析
- UsageTray 相容的五小時與每週 quota 快照
- Claude 與 Codex 的摘要比較
- 繁體中文介面、圖表標籤與提示文字

## 儀表板畫面

![Agent Usage Dashboard 概覽](docs/agent-usage-overview.png)

儀表板把 Claude Token 歷史、Codex Token 分析與 quota 視窗放在同一個深色介面中。截圖是本機資料範例；實際總量與可用區塊會依每台電腦的紀錄而不同。

## 這個工具的特色

- **一個頁面看兩個 agent：** Claude 的 Token 歷史與 Codex 的 Token event 放在同一個儀表板，但資料不同的地方會分開標示。
- **Token 與 quota 分開：** Token 圖表回答「過去用了多少」；五小時與每週 quota 圖表回答「目前額度用了多少」。
- **Codex 可拆解：** 在本機事件有提供資料時，可依每日、每小時、模型、專案與工作階段查看。
- **可重用 UsageTray 資料：** 優先讀取你現有的 [wakeuplate/usage-tray](https://github.com/wakeuplate/usage-tray) 清理快照；沒有安裝 UsageTray 也能單獨使用。
- **隱私優先：** 使用獨立資料庫，不會寫回 Claude 或 Codex 憑證。

## 先知道的限制

Quota 是「目前用量狀態」，不是 Token 歷史。Claude quota 採取唯讀方式讀取本機登入狀態與用量端點；如果 Claude 修改端點、登入狀態過期，只有 quota 區塊可能變成過期或無資料，Token 報表仍可使用。

如果本機已安裝 [UsageTray](https://github.com/wakeuplate/usage-tray)，Agent Usage 會優先使用它產生的已清理快照，避免重複請求。UsageTray 不是必要安裝項目，Agent Usage 本身包含相容的快照讀取方式。程式不會自動更新或寫回 Claude 憑證；quota 也不應被視為官方帳單紀錄。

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

### macOS／Linux（Homebrew）

```bash
brew tap phuryn/claude-usage https://github.com/phuryn/claude-usage
brew install phuryn/claude-usage/claude-usage
claude-usage dashboard
```

### 任意作業系統（uv／pipx）

```bash
uv tool install git+https://github.com/wakeuplate/agent-usage
claude-usage dashboard
```

如果使用 pipx，也可以安裝同一個 Git repo。這個專案執行時仍然只使用 Python 標準函式庫。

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

儀表板目前套用的 Codex credits（每 1M Token）如下：

| 模型 | 輸入 | 快取輸入 | 輸出 |
|---|---:|---:|---:|
| gpt-5.5 | 125 | 12.50 | 750 |
| gpt-5.4 | 62.5 | 6.25 | 375 |
| gpt-5.6-sol | 125 | 12.50 | 750 |
| gpt-5.6-terra | 62.5 | 6.25 | 375 |

這些是 Codex **credits**，不是 OpenAI API 的美元價格。參考來源是 [OpenAI Codex rate card](https://help.openai.com/en/articles/20001106-codex-rate-card)；少數仍使用舊制 rate card 的 Enterprise workspace 可能不同。

Claude API 價格表（每 MTok）：

| 模型 | 輸入 | 輸出 | 快取建立 | 快取讀取 |
|---|---:|---:|---:|---:|
| claude-fable-5 | $10.00 | $50.00 | $12.50 | $1.00 |
| claude-mythos-5 | $10.00 | $50.00 | $12.50 | $1.00 |
| claude-opus-4-8 | $5.00 | $25.00 | $6.25 | $0.50 |
| claude-opus-4-7 | $5.00 | $25.00 | $6.25 | $0.50 |
| claude-opus-4-6 | $5.00 | $25.00 | $6.25 | $0.50 |
| claude-sonnet-4-6 | $3.00 | $15.00 | $3.75 | $0.30 |
| claude-haiku-4-5 | $1.00 | $5.00 | $1.25 | $0.10 |

只有名稱包含 `fable`、`mythos`、`opus`、`sonnet` 或 `haiku` 的模型會計入 Claude 成本；未知模型與本機模型顯示為 `n/a`，不會被套用錯誤價格。

## VS Code extension

如果希望直接在編輯器內查看，同一個儀表板也可以透過 VS Code extension 顯示在側欄。資料與圖表和網頁版相同；Python 原始碼會隨 extension 打包，使用者只需要 Python 3.8 以上並在 `PATH` 中可執行。

- [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=PawelHuryn.claude-usage-phuryn)
- [Open VSX Registry](https://open-vsx.org/extension/PawelHuryn/claude-usage-phuryn)
- [Extension 使用與本機安裝說明](vscode-extension/README.md)

## 主要檔案

| 檔案 | 用途 |
|---|---|
| `scanner.py` | 解析 Claude JSONL，寫入獨立資料庫 |
| `dashboard.py` | HTTP server 與單頁儀表板 |
| `cli.py` | `scan`、`today`、`week`、`stats`、`dashboard` 指令 |
| `vscode-extension/` | 在 VS Code 側欄嵌入儀表板 |
| `Dockerfile` | Docker 執行映像 |

## 上游與授權

- 上游專案：[phuryn/claude-usage](https://github.com/phuryn/claude-usage)
- 繁體中文用語參考：[joshhu/claude-usage](https://github.com/joshhu/claude-usage)
- UsageTray schema／collector 行為參考：MIT 授權的 usage-tray 專案
- 授權：[MIT](LICENSE)

規劃、審查與階段報告保留在 [`docs/archive/20260712/`](docs/archive/20260712/)，只是開發歷史，不是執行儀表板的必要檔案。
