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
| `dispatch` | `spec`、`phase`、`step`、`started_at`、`agent`、`model`、`session`、`reason` | 步驟的執行者；`step` 與 `started_at` 一起識別步驟 |
| `delivery` | `branch`、`spec`（文件 PR 為 `null`）、`pr`、`head`、`files` | 每次 push 後一筆。`files` 是文件 PR 帶入的檔案，spec 的 PR 為 `null` |
| `push` | `branch`、`head` | 準備 push 的 commit，在 push 之前寫入 |
| `question` | `kind`、`spec`、`stage`、`background`、`options`、`recommended`、`scope`、`covers` | 待決定事項。`stage` 只用於卡點達上限的提問，其他為 `null` |
| `answer` | `question`、`text` | 維護者的回覆 |
| `adoption` | `question`、`option`、`why` | 逾時後採用推薦答案 |
| `intervention` | `spec`、`stage`、`problem`、`options`、`action`、`why`、`scope`、`repair_task` | bot 自行處理 |
| `judgement` | `spec`、`item`、`value`、`why`、`head`、`checks` | 門檻中由 bot 判斷的項目。`checks` 是判斷 `platforms` 時的 `[名稱, 結果]` 清單（排序），其他項目為 `null` |
| `confirmation` | `spec`、`condition`、`question`、`text`、`head` | 維護者確認某個門檻條件；`question` 是已回覆的提問 |
| `wait` | `until`、`reason` | 等待用量重置或 CI 出現 |
| `merge` | `pr`、`spec`、`head`、`commit`、`unapplied` | 已確認合併並完成清理。`commit` 是 `main` 上的合併 commit；`unapplied` 是維護者修改過而這次沒有實作的文件路徑，沒有時是空清單 |
| `closed` | `pr`、`branch`、`spec`、`head` | 不再合併的工作：維護者關閉的文件 PR，或 `drop` 的 spec。文件 PR 的 `spec` 是 `null`；沒有 PR 時 `pr` 是 `null` |
| `report` | `kind`（`hourly`、`final`） | 已送出的回報 |
| `stop` | `reason` | 停止追蹤 |

`files` 是 `{路徑: [mode, 物件編號]}`。`question.covers` 是提問當時的事實（research R15），由 `ask` 填入：

| `question.kind` | `covers` |
|---|---|
| `merge-confirmation` | `{"head": commit, "decisions": [事件 id]}`：分支頂端，以及該 spec 所有 `scope: requirement` 的 `adoption` 與 `intervention`；沒有 `spec` 時是文件分支與空清單 |
| `protected-or-diverged` | `{"head": commit}`：該 spec 或文件分支的頂端，沒有分支時是 `null` |
| `checklist`、`plan-input`，有 `spec` | `{"files": {路徑: [mode, 物件編號]}}`：clone 的 `HEAD` 中該 spec 的 `checklists/` 或 `plan-input.md` |
| `spec-change`，有 `spec` | `{"files": {路徑: [mode, 物件編號] 或 null}, "wanted": 布林值}`：`wanted` 是這份 spec 仍在交付範圍且還沒有在 `origin/main` 完成；`files` 是實作中被修改的文件與最新版本，`null` 是已刪除；沒有時是空物件 |
| 其他 | `null` |

驗證規則：

- `options` 至少兩個，`recommended` 是其中一個。`scope` 是 `technical` 或 `requirement`；需求取捨與規格邊界 MUST 用 `requirement`。
- `kind` 是 `decision` 或 `usage-or-repeated-failure` 時，`spec` MUST 在交付範圍內。
- `confirmation.question` MUST 是已有 `answer`、`spec` 相同且種類符合條件的提問（對應見 [merge-gate.md](./contracts/merge-gate.md)）。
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
- **卡點次數**：同一 `spec` 與 `stage` 的 `intervention` 數，從最近一次回覆同一 `spec` 與 `stage` 的 `usage-or-repeated-failure` 提問之後計算。上限為 2。
- **進行中的 PR**：最近一次 `delivery` 沒有對應的 `merge` 或 `closed`。最多一個。
- **總回報到期**：監督中，距離這次監督最近一次 `report` 滿一小時；還沒有 `report` 時從這次監督的第一個 `handover` 計算。這次監督從最近一次 `stop` 之後開始。
- **回報範圍**：最近一次 `kind: final` 的 `report` 之後的所有事件；沒有時是全部。
- **自行決定**：`scope: requirement` 的 `adoption`（取其提問的 `spec` 與 `scope`）與 `intervention`，只以 `spec` 判斷屬於哪一份。

下列狀態不由事件推得，直接讀取 git 與 `sdd-drive`（research R15）：

- **已合併的 spec**：`sdd-drive` 是 `done`、clone 沒有它的分支，也沒有它的未合併 PR。`origin/main` 上它又有未完成的任務時不算，
  因為 clone 在 `sync` 之前仍是舊的檔案。
- **進行中的 spec**：clone 有它的分支或有它的未合併 PR，不限於交付範圍。已在 `origin/main` 完成，且沒有 PR、分支也沒有 `origin/main` 以外的 commit 時不算。
- **待併入的文件**：三方比較的結果；只用事件取得已合併的文件 PR 帶入了什麼。
- **實作中被修改的文件**：進行中 spec 的文件，其最新版本不同於分支頂端與分支的分岔點。

## 5. 一份 spec 的流程

```text
最新的 main ─ start ─> 步驟進行中 ─ finish ─> 下一步 … ─ done ─> 已交付 ─ 門檻通過 ─> 已合併 ─> 最新的 main
                          │                    ↑                    │
                          └ 失敗 ─ intervene ──┘<── repair-task ─────┤ 測試或 CI 失敗
                                   │ 第 3 次                        │ 其他條件不符
                                   └──────> 等維護者 <──────────────┘
```

- 已交付而未合併時 MUST NOT 開始下一份 spec。
- 實作中的 spec 被維護者修改、離開交付範圍或已由他人在 `main` 完成時 MUST NOT 合併：`redo` 之後回到 plan、由維護者確認照原版完成，或以 `drop` 放下。`redo` 只用於仍需要的 spec，`drop` 只用於不再需要的。
- `judgement` 與 `confirmation` 只在 `head` 等於 PR 目前的 commit 時有效，`spec-version` 除外。`decisions` 的確認還要求目前的自行決定都在 `covers.decisions` 內；
  `spec-version` 的確認要求目前的情況與 `covers` 完全相同，且提問在該 spec 最近一次 `merge` 或 `closed` 之後，不比對 `head`。
  `checklist` 與 `plan-input` 的回覆同樣要求 `covers` 等於目前的情況，且提問在該 spec 最近一次 `merge` 或 `closed` 之後。
  `platforms` 的 `judgement` 還要求 `checks` 等於目前的檢查結果；提問的 `covers.head` MUST 等於確認時的分支頂端。
