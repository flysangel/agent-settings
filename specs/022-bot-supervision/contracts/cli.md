# Contract: supervise.py 與 check.py

資料格式見 [data-model.md](../data-model.md)，門檻見 [merge-gate.md](./merge-gate.md)。

```text
uv run <skill>/scripts/supervise.py <command> --project <專案路徑> [選項]
uv run <skill>/scripts/check.py <專案路徑>
```

`<專案路徑>` 是維護者的專案目錄；除了 `handover` 從它讀取 commit 與狀態，其他指令只用它找到紀錄。

## 共通規定

- stdout 只有一份 JSON（UTF-8）；失敗時含 `error` 與 `reason`。結束碼：0 成功，1 拒絕或失敗，3 前置條件不足。
- 不啟動模型，不寫入維護者的目錄，不寫入 `.specify/sdd-drive/`，不 force push、不 reset、不捨棄變更。
- 以 UTF-8 處理子程序的輸出；指令以參數陣列執行，不經過 shell。Windows 與 Linux 的行為相同。
- `deliver`、`merge` 與 `sync` 在 clone 有未結束的步驟或未提交的變更時拒絕。中斷後重新執行會從 git 與 GitHub 的實際狀態接續，結果相同。
- 自由文字符合機密樣式時以 `secret` 拒絕，輸出不含該值。

| `reason` | 意義 | 處理 |
|---|---|---|
| `usage` | 用法錯誤 | 修正後重試 |
| `dependency` | 缺少 `git`、`gh`、已部署的 `sdd-drive` 或 `sdd-grill` | 告知維護者 |
| `not-handed-over` | 沒有監督中的工作 | 不處理該專案 |
| `no-origin`、`default-branch` | 沒有 `origin`，或預設分支不是 `main` | 告知維護者 |
| `workspace-conflict` | clone 的位置已有其他內容 | 告知維護者，不刪除 |
| `source-dirty` | 要帶入的文件在維護者目錄有未提交的變更 | 紅線 `maintainer-changes` |
| `docs-conflict`、`diverged`、`remote-changed` | `main`、本地與遠端的內容無法直接接續 | 紅線 `protected-or-diverged` |
| `secret`、`private` | 文字或差異含疑似機密；對外文字含信箱或本機路徑 | `private` 與自己寫的文字：改寫。差異：紅線 `protected-or-diverged` |
| `busy` | 有未結束的步驟、未提交的變更，或另一個指令正在執行 | 稍後重試 |
| `pr-open` | 前一個 PR 還沒有合併 | 先完成它 |
| `red-line`、`too-early` | 不能採用推薦答案 | 繼續等待 |
| `limit` | 同一卡點已修補 2 次 | 紅線 `usage-or-repeated-failure` |
| `gate` | 門檻沒有全部通過；附每項結果 | 依 merge-gate |
| `records-unreadable` | 紀錄損壞 | 告知維護者，不修改 |
| `not-ready` | 這個指令的前提還沒有達成（例如 spec 未完成、沒有 PR、還不能結案）；附原因 | 重新執行 `status` |
| `pr-closed` | PR 已關閉而沒有合併 | 告知維護者 |
| `command-failed` | `git`、`gh` 或網路失敗 | 稍後重試；持續失敗時告知維護者 |

## 指令

| 指令 | 作用 |
|---|---|
| `handover` | 驗證專案，建立或沿用 clone，記錄維護者目前的 commit 與未完成的 spec。重複執行不會建立第二個 clone |
| `status` | 只讀。輸出下一個動作與依據（見下表） |
| `docs` | 依 research R3 建立文件分支並 commit；沒有差異時輸出 `needed: false` |
| `sync` | 取得遠端，切換到 `main` 並 fast-forward，再移除已在 `main` 完成且沒有自己 commit 的 spec 分支。有進行中的 PR 時拒絕 |
| `dispatch --step <id> --session <id>` | 記錄執行者；步驟的其他欄位取自 `open_step` |
| `deliver (--spec <dir> \| --docs)` | 檢查後 push，建立或更新以 `main` 為 base 的 PR |
| `judge --spec <dir>\|--docs --item <item> --value <value> --why <text>` | 記錄 bot 對門檻項目的判斷 |
| `confirm --spec <dir>\|--docs --condition <condition> --question <id> --text <text>` | 記錄維護者對門檻條件的確認；`--question` 是維護者已回覆的提問 |
| `redo --spec <dir> --question <id>` | 實作中的 spec 被修改而維護者選擇重做時，把最新的文件提交到該 spec 的分支，並移除 `plan.md` 與 `tasks.md` |
| `gate (--spec <dir> \| --docs)` | 只讀。輸出每項條件的結果 |
| `drop --spec <dir> --question <id>` | 進行中的 spec 已不再需要而維護者選擇放下時，保留 commit 並回到 `main` |
| `merge (--spec <dir> \| --docs)` | 重新檢查門檻，更新 spec 的 PR 說明，合併、確認、清理分支並更新 `main` |
| `ask --kind <kind> [--spec <dir>] [--stage <stage>] --background <text> --option <text>… --recommended <n> --scope technical\|requirement` | 登記提問，輸出要發給維護者的文字 |
| `answer --question <id> --text <text>` | 記錄維護者的回覆 |
| `adopt --question <id> --why <text>` | 滿 180 秒後採用推薦答案；紅線一律拒絕 |
| `intervene --spec <dir> --stage <stage> --problem <text> --option <text>… --action <text> --why <text> --scope technical\|requirement [--repair-task <text>]` | 登記介入；超過 2 次時拒絕。`--repair-task` 在 `tasks.md` 結尾附加一項未完成的任務並 commit |
| `wait --until <UTC> --reason <text>` | 登記等待的期限 |
| `report --hourly\|--final` | 產生回報文字。加上 `--sent` 時只記錄已送出 |
| `stop --reason <text>` | 停止追蹤；有進行中的 PR 仍可停止，會列在輸出 |

- `ask` 在已有相同 `kind`、`spec`、`stage` 與背景的待回覆提問時傳回該筆，不重複登記。
- `ask` 的 `kind` 是 `decision` 或 `usage-or-repeated-failure` 時必須帶交付範圍內的 `--spec`，或維護者已確認繼續的進行中 spec；`--stage` 只能用於後者。不符合時以 `usage` 拒絕。
  `text` 在 `merge-confirmation` 附上該 spec 的自行決定，在 `spec-change` 附上實作中被修改的文件路徑；涵蓋的內容記在 `question.covers`。
- `confirm` 的提問不存在、`spec` 不同（`--docs` 為沒有 `spec`）或種類不符時以 `usage` 拒絕；還沒有回覆，或提問之後 commit 已改變時以 `not-ready` 拒絕，要重新提問。`pushed` 不是門檻條件，只供 `deliver` 使用，提問種類是 `protected-or-diverged`。
- `redo` 要求提問是該 spec 已回覆的 `spec-change`，且 `covers.files` 等於目前被修改的文件；不同時以 `not-ready` 拒絕，要重新提問。clone 必須在該 spec 的分支，
  有未結束的步驟或未提交的變更時以 `busy` 拒絕。一次 commit 完成，中斷時不留下部分變更；文件已是最新版本時重複執行不產生 commit。
  最新版本刪除了 `spec.md` 時以 `not-ready` 拒絕，因為沒有可重做的規格。不 push，PR 保留，之後由 `deliver` 更新。
- `drop` 要求提問是該 spec 已回覆的 `spec-change`，`covers` 等於目前的情況且 `wanted` 是 `false`，否則以 `not-ready` 拒絕；PR 還沒有關閉時以 `pr-open` 拒絕，由維護者先關閉。
  commit 保留在 `refs/agent-settings/put-aside/<分支>/<短 sha>`，遠端分支只在等於交付的 commit 時刪除；寫入 `closed`。中斷後重新執行會接續；只差事件沒有寫入時，`handover` 也會補上。
- `docs` 可以離開還沒有交付的文件分支。維護者關閉文件 PR 後，目前要併入的文件（含沒有）與該 PR 交付的不同時，寫入 `closed` 並繼續；相同時以 `pr-closed` 拒絕。
  文件分支落後 `origin/main` 而需要新的 commit 時，同時以兩者為上層；`main` 改過同一份文件時，即使要併入的內容相同也需要。已記錄 `closed` 的 PR 不再影響之後的交付。
- `deliver` 在 push 之前記錄 commit。遠端分支不是上次交付的 commit，也不是之後記錄的 commit 時以 `remote-changed` 拒絕，等於本地的 commit 時也一樣；後者可由維護者以 `confirm --condition pushed` 接受。
- `judge --item platforms` 在 CI 通過之前，或 GitHub 顯示的不是目前的 commit 時，以 `not-ready` 拒絕。
- `merge` 對已合併的目標重複執行時傳回原結果；`--spec` 的該 spec 又有未完成的任務，或 `--docs` 還有文件要併入時以 `not-ready` 拒絕，不沿用先前的合併。
- `handover` 的 commit 與上次相同時，仍會加入 `main` 新增的未完成 spec，並移除維護者的 commit 與 `main` 都已沒有的 spec；範圍有變化就寫入新的事件。
- `deliver --spec` 要求 `sdd-drive` 的該 spec 是 `done`、在交付範圍內或維護者已確認繼續，且目前分支與 spec 同名。
- `report --final` 在仍有交付範圍內的 spec 未合併、有進行中的 spec，或有待回覆事項時拒絕。加上 `--sent` 後同時停止追蹤。

### 輸出欄位

失敗時是 `error`、`reason` 與各原因的附加欄位。成功時：

| 指令 | 欄位 |
|---|---|
| `handover` | `project`（專案鍵）、`source`、`workspace`、`commit`、`specs`、`created`（這次建立了 clone）、`recorded`（這次寫入了事件） |
| `status` | `action`、`specs`、`pr`、`gate`、`questions`、`interventions`、`workspace`、`sdd_drive`、`worker`、`answer`、`changed_documents`、`unwanted` |
| `docs` | `needed`、`branch`、`files` |
| `sync` | `branch`、`head` |
| `dispatch`、`judge`、`confirm`、`answer`、`adopt`、`wait` | `event`：寫入的事件；內容相同而已存在時傳回既有的 |
| `drop` | `branch`、`head`、`kept`（保留 commit 的 ref） |
| `redo` | `head`（分支目前的 commit）、`files`（帶入或刪除的文件）、`changed`（這次產生了 commit） |
| `deliver` | `pr`、`url`、`branch`、`head`、`created`（這次建立了 PR） |
| `gate` | `passed`、`pr`、`head`、`conditions`：每項為 `name`、`result`、`detail`、`confirmable` |
| `merge` | `merged`、`pr`、`head`、`main`（合併後 `main` 的 commit） |
| `ask` | `event`、`text`（要發給維護者的文字） |
| `intervene` | `event`、`count`（這個卡點目前的次數）、`task`（附加的任務編號，沒有時為 `null`） |
| `report` | `text`；加上 `--sent` 時是 `event` |
| `stop` | `event`、`open_pr` |

- `gate` 沒有通過時 `merge` 以 `gate` 拒絕並附相同的 `conditions`。
- `status.pr` 是 `number`、`branch`、`spec`、`head`、`state`、`url`；`status.specs` 是 `sdd-drive` 的清單，另加 `handed_over` 與 `merged`（依 data-model.md §4「已合併的 spec」）；
  `status.interventions` 是 `spec`、`stage`、`count` 的清單；`status.questions` 是待回覆的 `question` 事件，另加 `due`；
  `status.worker` 是 `session` 與 `state`；`status.answer` 只在 `action` 是 `checklists`、`plan-input` 或 `spec-changed` 時有值：維護者對該 spec 同種類提問（`checklist`、`plan-input`、`spec-change`）最近的回覆；
  提問的 `covers` 必須等於目前的情況，且提問必須屬於這次實作：在該 spec 最近一次 `merge` 或 `closed` 之後（data-model.md §5）。`status.changed_documents` 是實作中被修改的文件路徑，沒有時是空清單。`status.unwanted` 是進行中而不再需要的 spec，沒有時是空清單。
- 結束碼 3：`dependency`、`not-handed-over`、`no-origin`、`default-branch`、`workspace-conflict`、`records-unreadable`。其他拒絕是 1。
- `deliver` 在 push 之前檢查要交付的每一個 commit，含疑似機密時以 `secret` 拒絕並附 `findings`（檔案與行號）；維護者以 `confirm --condition secrets` 確認後才 push。

## status 的 `action`

由上而下，第一個符合的決定。輸出另含 `specs`、`pr`、`questions`、`interventions`（各卡點次數）、`workspace` 與 `sdd_drive`（原始的 `next`、`open_step`、`dirty`）。

| `action` | 條件 |
|---|---|
| `question-due` | 有到期的提問 |
| `worker-running`、`worker-ended`、`worker-unknown` | 有未結束的步驟；依執行者的狀態區分。`blocked`、`waiting` 與 `done` 都是 `worker-ended` |
| `testing` | `sdd-drive` 正在執行測試 |
| `waiting` | 有待回覆的提問，或未到期的 `wait` |
| `spec-changed` | 進行中的 spec 的文件被維護者修改、它離開交付範圍，或已在 `origin/main` 完成，且沒有涵蓋目前情況的 `spec-version` 確認；PR 已在 GitHub 合併時不適用。紅線 `spec-change` |
| `docs` | 維護者關閉了文件 PR，而目前要併入的文件與它交付的不同，或有 `docs-conflict` |
| `pr` | 有進行中的 PR，而且它的內容已交付完：spec 沒有待做的步驟，clone 也沒有未交付的 commit 或未提交的變更；附門檻結果 |
| `docs` | 交付的文件還沒有進入 `main`，且沒有做到一半的 spec；在 spec 進行中重新交付的其他文件，於該 spec 合併後處理 |
| `dirty` | clone 有未提交的變更，且 `sdd-drive` 不接受它作為被放棄步驟的延續 |
| `deliver` | 目前分支的 spec 已完成而沒有合併 |
| `sync` | 下一份 spec 還沒有分支，而 clone 不在最新的 `main` |
| `plan-input`、`checklists` | `sdd-drive` 因此停止；都是紅線 |
| `not-handed-over-spec` | 下一份 spec 不在交付範圍，沒有在 `origin/main` 完成，也沒有確認繼續，以紅線 `spec-change` 問維護者；同意後重新執行 `handover` |
| `start`、`test` | 執行 `sdd_drive.next` |
| `final-report` | 交付的 spec 全部完成且已合併，沒有進行中的 spec；或交付範圍是空的且 `sdd-drive` 回報 `no-specs` |

`start`、`test` 以外的動作都不執行 `sdd-drive` 的步驟。`sdd-drive` 的其他拒絕原因原樣放在 `sdd_drive.reason`，`action` 為 `blocked`。

## PR

- 標題是 spec 的標題；說明含 spec 的位置、測試指令與結果、介入、採用的推薦答案與由維護者確認的項目。文件 PR 列出帶入的檔案。
- spec 的 PR 在合併之前由 `merge` 重新產生說明，所以交付之後才登記的介入、採用與確認也會列入；更新失敗時不合併。`spec.md` 的標題取自交付的 commit。
- 回報列出 `merge.unapplied` 的文件：維護者修改過而合併的版本沒有實作。
- 先以分支查詢既有的 PR；已存在時只更新說明，不建立第二個。已關閉而未合併時拒絕並告知維護者。

## check.py 的喚醒條件

結束碼 0 喚醒，1 不喚醒。對專案與 clone 只讀取。有交付紀錄時依序判斷：

| 情況 | 喚醒 |
|---|---|
| 提問到期、`wait` 到期、總回報到期 | 每個期限一次；6 小時後仍未處理時再一次 |
| 步驟的執行者已結束或在等待輸入 | 一次 |
| 步驟 30 分鐘沒有進展 | 一次 |
| 步驟進行中、測試執行中 | 否 |
| 只等待提問的回覆（含紅線），或 `wait` 還沒到期 | 否 |
| `sdd-drive` 狀態、PR（含 GitHub 算出能否合併）或 CI 有變化 | 第二次看到相同變化時一次（021 的規則） |
| 紀錄或狀態無法讀取 | 第二次看到時一次 |

CI 的比對區分沒有檢查、執行中、失敗、全部略過與通過。同時檢查多個專案時，寫入 `state.json` 持有檔案鎖；取得不到，或在 Windows 重試 2 秒後仍不能讀取時，不寫入也不喚醒，下次再檢查。
沒有交付紀錄的專案維持 021 的行為；參數、輸出與 `state.json` 的格式相容。已停止追蹤時一律不喚醒。
