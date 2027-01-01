# Data Model: bot 監督 SDD 並完成 PR 與合併

理由見 [research.md](./research.md)，指令見 [contracts/cli.md](./contracts/cli.md)。

## 1. 儲存位置

| 內容 | 位置 | 擁有者 |
|---|---|---|
| 事件紀錄 | bot 資料夾的 `skills/sdd-watch/records/<專案鍵>.jsonl` | `supervise.py` |
| precheck 的狀態 | `skills/sdd-watch/state.json` | `check.py` |
| 專用工作目錄 | 專案主要工作目錄旁的 `<資料夾名稱>-bot` | bot |
| 步驟、測試與完成的紀錄 | clone 的 `.specify/sdd-drive/` | `sdd-drive`；這裡只讀取 |

- 專案鍵：資料夾名稱加上主要工作目錄絕對路徑的 SHA-256 前 8 碼。
- `records/` 與 `state.json` 不入庫、不部署，更新與移除都不更動；加入 `deploy.py` 的 `ORCA_UNMANAGED` 與 `.gitignore`。

## 2. 專用工作目錄（clone 的本機 git 設定）

| 設定 | 值 |
|---|---|
| `agentsettings.source` | 主要工作目錄的絕對路徑；辨識這個目錄屬於誰 |
| `remote.origin.pushurl` | 無效位址 |
| `user.name`、`user.email` | 來源的本機設定有值時沿用；不輸出 |

維護者的 commit 存為 `refs/agent-settings/source`，不在 `refs/remotes` 內，不影響 `sdd-drive` 的 push 檢查。

## 3. 事件

每行一個 JSON 物件，共同欄位為 `v`（目前是 1）、`id`（遞增整數）、`at`（UTC，秒）與 `type`。

| `type` | 其他欄位 | 說明 |
|---|---|---|
| `handover` | `source`、`workspace`、`commit`、`specs` | 監督工作。`specs` 是當時未完成的 spec |
| `dispatch` | `spec`、`phase`、`step`、`agent`、`model`、`session`、`reason` | 步驟的執行者 |
| `delivery` | `branch`、`spec`（文件 PR 為 `null`）、`pr`、`head` | 每次 push 後一筆 |
| `question` | `kind`、`spec`、`background`、`options`、`recommended`、`scope` | 待決定事項 |
| `answer` | `question`、`text` | 維護者的回覆 |
| `adoption` | `question`、`option`、`why` | 逾時後採用推薦答案 |
| `intervention` | `spec`、`stage`、`problem`、`options`、`action`、`why`、`scope`、`repair_task` | bot 自行處理 |
| `judgement` | `spec`、`item`、`value`、`why`、`head` | 門檻中由 bot 判斷的項目 |
| `confirmation` | `spec`、`condition`、`text`、`head` | 維護者確認某個門檻條件 |
| `wait` | `until`、`reason` | 等待用量重置或 CI 出現 |
| `merge` | `pr`、`spec`、`head` | 已確認合併並完成清理 |
| `report` | `kind`（`hourly`、`final`） | 已送出的回報 |
| `stop` | `reason` | 停止追蹤 |

驗證規則：

- `options` 至少兩個，`recommended` 是其中一個。`scope` 是 `technical` 或 `requirement`；需求取捨與規格邊界 MUST 用 `requirement`。
- `question.kind` 是 `decision`，或下列紅線之一。

| 紅線 | FR-013 |
|---|---|
| `maintainer-changes` | 1 |
| `protected-or-diverged`（含 PR 衝突與疑似機密） | 2 |
| `spec-change` | 3 |
| `checklist` | 4 |
| `plan-input` | 5 |
| `usage-or-repeated-failure` | 6 |
| `merge-confirmation` | FR-010：門檻沒有通過，PR 等維護者 |

- 文字欄位符合機密樣式時整筆拒絕。`source` 與 `workspace` 是紀錄中唯一的本機路徑，不出現在回報與 PR。
- 最後一行不完整（沒有換行）時忽略，下次寫入前先截去。其他無法解讀的內容視為紀錄損壞：所有指令停止，不自行修復。
- 寫入期間持有檔案鎖；不修改既有的行。

## 4. 推得的狀態

- **監督中**：最近一次 `handover` 之後沒有 `stop`。重新交付時沿用同一個 clone，先前的事件仍保留。
- **待回覆**：沒有對應 `answer` 或 `adoption` 的 `question`。
- **到期**：待回覆、`kind` 是 `decision`，且已滿 180 秒。紅線永遠不會到期。
- **卡點次數**：同一 `spec` 與 `stage` 的 `intervention` 數，從最近一次與該 spec 有關的 `answer` 之後計算。上限為 2。
- **進行中的 PR**：最近一次 `delivery` 沒有對應的 `merge`。最多一個。
- **總回報到期**：監督中，距離最近一次 `report` 或 `handover` 滿一小時。

## 5. 一份 spec 的流程

```text
最新的 main ─ start ─> 步驟進行中 ─ finish ─> 下一步 … ─ done ─> 已交付 ─ 門檻通過 ─> 已合併 ─> 最新的 main
                          │                    ↑                    │
                          └ 失敗 ─ intervene ──┘<── repair-task ─────┤ 測試或 CI 失敗
                                   │ 第 3 次                        │ 其他條件不符
                                   └──────> 等維護者 <──────────────┘
```

- 已交付而未合併時 MUST NOT 開始下一份 spec。
- `judgement` 與 `confirmation` 只在 `head` 等於 PR 目前的 commit 時有效；`decisions` 的 `confirmation` 之後若有新的自行決定也失效。
