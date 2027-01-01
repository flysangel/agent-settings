# Data Model: 其餘 SDD skill 可在 agy 使用

既有的 `progress.json`、`state.json`、`open-step.json`、`plan-inputs.json` 與安裝紀錄的格式、`schema` 都不變。以下只列新增或改變的部分。

## 部署的 skill 檔案

來源是 `claude/skills/` 內部署工具會處理的檔案（沿用 `IGNORED_NAMES`）。

| 欄位 | Claude | agy |
|---|---|---|
| 目標 | `~/.claude/skills/<skill>/…` | `~/.gemini/config/plugins/agent-settings/skills/<skill>/…` |
| `SKILL.md` | 與來源相同 | 經過兩項改寫（[contracts/deploy.md](./contracts/deploy.md)） |
| 其他檔案 | 與來源相同 | 與來源相同 |

規則：

- 安裝紀錄存的是改寫後內容的雜湊。同一台電腦的路徑不變，所以重複執行沒有異動。
- `agy/plugins/` 若也有同一個目標路徑，視為兩個來源，以錯誤停止。

## 進度草稿 `draft.json`

位置：`.specify/sdd-grill/draft.json` 與 `.specify/sdd-rebuild/draft.json`。內容與 stdin 的 JSON 相同，UTF-8，可有 BOM。

| 狀態 | 轉換 |
|---|---|
| 不存在 | agent 寫出檔案 → 存在 |
| 存在 | `save --draft` 讀取 → 刪除（不論儲存是否成功）；`clear` → 刪除 |

- 它屬於 skill 自己的檔案，不會使資料夾被判為 `conflict`。必須是一般檔案；符號連結或資料夾仍是 `conflict`，不讀取。
- 沒有 `progress.json` 而只有草稿時，`check` 的 `progress` 是 `none`；草稿的內容不輸出。

## 執行中的測試 `test-run.json`

位置：`.specify/sdd-drive/test-run.json`，不入庫。

| 欄位 | 值 |
|---|---|
| `agent` | `claude` 或 `agy` |
| `spec` | `specs/` 下的資料夾名稱 |
| `started_at` | UTC，與其他紀錄同格式 |

- 取得鎖並通過所有檢查後、執行測試前寫入；結束時（包括失敗）在釋放鎖之前刪除。
- 只有鎖被其他行程持有時才有意義。沒有持有、無法讀取或格式不符時，`holder` 為 `null`，不算錯誤。
- 遺留的檔案由下一個取得鎖的指令刪除（包括下一次 `test` 與 `clear`）。取得鎖時不可能有測試在執行，先刪除才能讓 research R11 的「遺留的檔案不會誤報」成立：否則另一個指令持有鎖的期間，查詢的一方會看到舊的佔用者。

## 佔用者 `holder`

`status` 的新欄位，也附在 `reason: locked` 的輸出：`{"agent", "spec", "started_at"}` 或 `null`。

佔用的判定順序：`open_step`（未結束的步驟）→ `locked` 與 `holder`（正在執行測試）→ `locked` 而 `holder` 為 `null`（短暫的指令或舊版）。

## 各家的 Spec Kit 狀態（`check --agent`）

| 條件（依序） | `speckit` | `reason` | 請維護者做的事 |
|---|---|---|---|
| 沒有 `.specify/` | `missing` | `speckit-missing` | `/sdd-init` |
| 缺少共用的範本或腳本 | `incomplete` | `speckit-incomplete` | 依列出的路徑檢查（維持現狀） |
| 只缺少這一家的 `speckit-*` | `incomplete` | `agent-missing` | `/sdd-update` |
| 都有 | `ok` | 無 | 無 |

`missing` 列出缺少的路徑。結束碼都是 3。
