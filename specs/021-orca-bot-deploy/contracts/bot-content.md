# Contract: bot 的內容

`orca/project-supervisor/` 內的檔案以相同的相對路徑部署到 bot 的資料夾。

## SOUL.md

以 [soul-baseline.md](./soul-baseline.md) 為底稿，只做下列調整，其餘逐字保留：

| 位置 | 調整 | 理由 |
|---|---|---|
| 標題 `# project 監督者` | 改為 `# Project Supervisor` | 目標 bot 的名稱（FR-002） |
| 第一段「你負責在 Spec 定案之後…」 | 說明監督的是管理者交付的所有專案，不限定單一專案 | FR-002；Orca 以第一段作為 bot 的用途說明 |
| `---` 與 `# project 追蹤` | 刪除分隔線，改為 `## 追蹤節奏` | 一份文件只有一個主標題 |
| 「當任務由 `project 監督者` 接管時」 | 改為「當任務由你接管時」 | 舊 bot 已不存在 |
| 追蹤節奏的第一項 | 補上步驟寫在 `skills/sdd-watch/SKILL.md` | 讓規則與 skill 相連 |

- MUST NOT 有 `Never` 段落或「未經允許不得變更」的規則（FR-003）。
- MUST NOT 有對話 ID、機器路徑、信箱、機密，或特定專案的名稱（FR-005）；這些屬於 bot 的記憶。
- 022 要增加的紅線與其他行為不在這份規則內。

## skills/sdd-watch

- `SKILL.md`：英文；frontmatter 有 `name: sdd-watch` 與 `description`。保留現有的流程：先查狀態、執行中不干擾、完成後 push 與開 PR、
  合併門檻與介入依 `SOUL.md`、合併後才開始下一份、同一卡點最多 2 次。
  MUST NOT 有特定的專案、spec 編號、路徑、日期或 session；開始下一份的授權與使用的 session 從 bot 的 item 取得。
- `README.md`：繁體中文簡述。
- `scripts/check.py`：Orca automation 的 precheck。

| 項目 | 規定 |
|---|---|
| 執行 | `uv run <skill 資料夾>/scripts/check.py <專案路徑>`；以 `python3` 執行也要能用，既有的 automation 不必立刻修改 |
| 結束碼 | 0 喚醒 bot；1 不喚醒 |
| 對專案 | 只讀取 |
| 狀態 | skill 資料夾的 `state.json`，以專案的絕對路徑分開記錄；舊格式或無法讀取時視為沒有紀錄 |
| 卡住 | 同一步驟超過 30 分鐘時喚醒一次，與 `SOUL.md` 一致 |
| 文字 | 讀寫檔案與子程序的輸出都指定 UTF-8 |

`state.json` 不在專案內，由 `.gitignore` 排除。
