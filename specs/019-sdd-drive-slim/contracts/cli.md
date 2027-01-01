# Contract: sdd_drive.py 的指令介面

取代 [008](../../008-sdd-drive/contracts/cli.md) 與 [009](../../009-sdd-drive-parallel-tasks/contracts/cli.md) 的指令介面；
[014](../../014-tech-placement/contracts/cli.md) 與 [015](../../015-document-checks/contracts/cli.md) 的規定除下文提到之處外不變。
資料格式見 [data-model.md](../data-model.md)，理由見 [research.md](../research.md)。

```text
uv run <skill>/scripts/sdd_drive.py status
uv run <skill>/scripts/sdd_drive.py start     --spec <dir> --phase plan|tasks|implement|check --agent claude|agy
                                              --model <model> --reason <text> [--ignore-checklists]
uv run <skill>/scripts/sdd_drive.py finish    --id <n> --status completed|failed --summary <text>
                                              [--convergence converged|tasks-appended]
                                              [--kind <kind> --step <text> --failure-reason <text>] [--tasks <ids>]
uv run <skill>/scripts/sdd_drive.py abandon   --id <n>
uv run <skill>/scripts/sdd_drive.py test      --spec <dir>
uv run <skill>/scripts/sdd_drive.py keep-plan --spec <dir>
uv run <skill>/scripts/sdd_drive.py clear
```

`run`、`watch`、`cancel`、`finalize`、`brief`、`batch-start`、`batch-end`、`_drive` 與環境變數 `SDD_DRIVE_CLAUDE`、`SDD_DRIVE_TEST_TIMING`、
`SDD_DRIVE_SCRIPT` 移除；使用已移除的指令得到 `usage`。

## 共通

- 在目標專案的根目錄執行。stdout 只有一份 JSON（UTF-8、LF、縮排 2、鍵順序固定）；失敗時含 `error` 與 `reason`，`error` 也寫到 stderr。
- 任何指令都不啟動模型、不留下背景行程、不 commit、push、stash、reset、merge 或刪除分支。只有 `start` 會建立或切換分支。
- 呼叫者是協調者（主 session 或 bot）；執行者不呼叫任何指令。介面與判定不因執行者或呼叫者而異。
- 寫入的指令執行期間持有鎖；`status` 不取得鎖，也不寫入。
- 輸出不含符合機密樣式的值（008 的規則不變）。Windows 與 Linux 的行為與輸出相同。

## 結束碼與 `reason`

| 結束碼 | `reason` | 指令 | 意義 |
|---|---|---|---|
| 0 | | 全部 | 成功。步驟失敗或測試不通過仍是 0，結果在 `outcome` 或 `passed` |
| 1 | `usage` | 全部 | 用法錯誤，包含參數組合不符（見 `finish`） |
| 1 | `secret` | `start` | 理由符合機密樣式 |
| 1 | `locked` | 寫入的指令 | 另一個指令正在執行（通常是 `test`，或舊版的 driver） |
| 1 | `step-open` | `start`、`test`、`keep-plan`、`clear` | 有未結束的步驟；附 `open_step` |
| 1 | `no-open-step` | `finish`、`abandon` | 沒有未結束的步驟，或 `--id` 不是它；有未結束的步驟時附 `open_step` |
| 1 | `snapshot-unreadable` | `finish` | 開始狀態遺失、損壞或編號不符，無法驗收；只能 `abandon` |
| 1 | `not-next` | `start`、`test` | 指定的 spec 與步驟不是下一步 |
| 1 | `plan-input` | `start`、`test` | 有 `plan-input.md` 需要維護者處理；附 `plan_inputs` |
| 1 | `dirty` | `start`、`test` | 有未提交的變更；附 `dirty` |
| 1 | `checklists-open` | `start` | implement 前 checklist 未完成，且沒有 `--ignore-checklists`；附 `checklists` |
| 1 | `branch-diverged` | `start` | spec 的分支已存在且與目前的 HEAD 分岔 |
| 1 | `no-test-command`、`plan-input-invalid` | `test`、`keep-plan` | 不變 |
| 1 | `conflict`、`os-error` | 讀寫紀錄的指令 | 不變 |
| 3 | `dependency`、`speckit-missing`、`no-specs`、`state-unreadable` | 同 008 | 不變 |
| 3 | `speckit-incomplete` | `status`、`start` | `status`：兩家都不完整。`start`：`--agent` 那一家不完整。附 `agents` |

`start` 依下列順序檢查，第一個不成立的決定 `reason`：用法與 `secret` → 前置條件 → `locked` → `step-open` → `plan-input` → `not-next` → `dirty`
→ `checklists-open` → `branch-diverged`。任何拒絕都不寫入紀錄，也不切換分支。

## status

只讀，輸出：

```json
{
  "speckit": "ok",
  "agents": {"claude": {"missing": []}, "agy": {"missing": ["speckit-plan", "speckit-tasks", "speckit-implement", "speckit-converge"]}},
  "git": true,
  "branch": "018-speckit-dual-agents",
  "own_dir": "ours",
  "locked": false,
  "open_step": null,
  "last_attempt": {"id": 52, "spec": "018-speckit-dual-agents", "phase": "check", "agent": "claude", "model": "opus", "outcome": "succeeded", "ended_at": "2027-01-01T06:40:00Z"},
  "dirty": [],
  "leftovers": false,
  "specs": [
    {"spec": "019-sdd-drive-slim", "state": "not-started", "next_phase": "plan", "baseline": false, "tasks_total": 0, "tasks_open": 0, "failures": {}}
  ],
  "plan_inputs": [],
  "next": {
    "action": "start",
    "spec": "019-sdd-drive-slim",
    "phase": "plan",
    "branch": "019-sdd-drive-slim",
    "retry": null,
    "failures": {},
    "test_command": null,
    "covers": null,
    "hints": {"requirements": 21, "user_stories": 4, "plan_bytes": 0, "contracts": 0, "tasks_total": 0, "tasks_open": 0, "phase_failures": 0, "models_used": ["opus", "sonnet"]},
    "checklists": null
  }
}
```

- `open_step`：`{"id", "spec", "phase", "agent", "model", "reason", "started_at"}` 或 `null`。有值時 `next.action` 為 `step-open`，`next` 其餘欄位只有 `spec` 與 `phase` 有值。
- `next.action`：`locked`（只在舊版流程仍在執行時）、`step-open`、`plan-input`、`start`、`test`、`none`（判定見 data-model 第 4 節）。
- `next.retry`：下一步因最近一次嘗試沒有通過而重做時，為該次的 `outcome`；否則 `null`。
- `leftovers: true`：`dirty` 全是被放棄的步驟留下的，內容與放棄時相同，而且下一步是同一份 spec 的 plan、tasks 或 implement。只有這時 `start` 接受未提交的變更。
- `locked: true` 時其他欄位照常輸出；舊版紀錄中沒有結果的嘗試此時不轉換，以 `next.action: "locked"` 表示（`spec`、`phase` 為該嘗試的值）。
- `specs[].state` 的值不變：`not-started`、`planned`、`tasked`、`implementing`、`failed`、`done`。最近一次沒有通過驗收時為 `failed`；被放棄不算。
- `covers`、`test_command`、`hints`、`checklists` 的意義不變（`hints.models_used` 取代 `models_used_this_run`）。

## start

1. 依上述順序檢查。
2. git 專案：切換到與 spec 同名的分支，不存在時從 HEAD 建立（008 的規則不變）。
3. 把 `.specify/feature.json` 指向該 spec。
4. plan：移除該 spec 先前「已套用」的紀錄（014）。
5. 依序寫入 `brief.md`、`open-step.json`、`state.json`（新增一筆 `outcome: null`）。寫入 `state.json` 之前失敗，等於沒有開始。

```json
{
  "id": 53,
  "spec": "019-sdd-drive-slim",
  "phase": "plan",
  "branch": "019-sdd-drive-slim",
  "agent": "claude",
  "model": "opus",
  "reason": "New interface design.",
  "started_at": "2027-01-01T08:00:00Z",
  "continues": false,
  "brief": ".specify/sdd-drive/brief.md",
  "prompt": "Read .specify/sdd-drive/brief.md in the project root and do exactly what it says. It must be for step 53; otherwise stop and say so.",
  "plan_input": []
}
```

- `continues`：最近一次嘗試是同一份 spec 的同一步驟且沒有通過。工作說明此時要求先檢查檔案現況，從未完成處接著做。
- `plan_input`：交給 plan 的項目；其他步驟為 `null`。

## finish

參數組合（不符為 `usage`，步驟維持未結束）：

- `--status completed`：不得有 `--kind`、`--step`、`--failure-reason`、`--tasks`；步驟是 check 時必須有 `--convergence`，其他步驟不得有。
- `--status failed`：必須有 `--kind`、`--step`、`--failure-reason`；不得有 `--convergence`。
- 文字必須是單行且不超過 data-model 第 3 節的長度；`--tasks` 是逗號分隔的任務編號。

驗收一律執行下表中適用的全部檢查：

| `code` | 適用 | 條件 |
|---|---|---|
| `plan-missing` | plan，宣稱完成 | `plan.md` 不存在或仍是範本 |
| `tasks-missing` | tasks，宣稱完成 | `tasks.md` 不存在、仍是範本或沒有任務 |
| `tasks-unfinished` | implement，宣稱完成 | 有未勾選的任務，或沒有任務 |
| `tasks-removed` | implement，宣稱完成 | 先前記錄的任務編號不見了 |
| `check-rewrote-tasks` | check，宣稱完成 | `tasks.md` 有變，但不是只在結尾附加對照檢查的任務（008 的格式） |
| `check-touched-files` | check，宣稱完成 | 改了 `tasks.md` 與受保護檔案以外的檔案，或沒有漏做卻多了 commit |
| `check-no-tasks` | check，宣稱完成 | 說附加了任務，但 `tasks.md` 沒變 |
| `protected-changed` | 全部 | 受保護檔案新增、修改或刪除 |
| `branch-changed` | 全部，git | 目前分支不是開始時的分支 |
| `pushed` | 全部，git | 008 D11 的規則（忽略其他 worktree 的 push 與 fetch） |
| `uncommitted` | 宣稱完成，git | 有未提交的變更 |
| `report-mismatch` | check | 說沒有漏做但附加了任務；只提示 |

結果：宣稱失敗為 `failed`；宣稱完成而有 `report-mismatch` 以外的問題為 `verify-failed`；check 有附加任務為 `gaps-found`；其他為 `succeeded`。

plan 成功時把交給它的項目記為已套用（014），在 `state.json` 之前寫入；最後刪除 `open-step.json` 與 `brief.md`。

```json
{
  "id": 53, "spec": "019-sdd-drive-slim", "phase": "plan", "agent": "claude", "model": "opus", "reason": "New interface design.",
  "outcome": "succeeded", "counts_as_failure": false, "duration_seconds": 840,
  "summary": "Wrote the plan documents.", "failure": null, "problems": [],
  "convergence": null, "findings": null, "findings_total": null,
  "plan_input": [], "dirty": [],
  "state_after": {"state": "planned", "next_phase": "tasks", "tasks_total": 0, "tasks_open": 0}
}
```

`failure` 在 `failed` 時為 `{"kind", "step", "reason", "tasks"}`。`findings` 的格式不變（008）。

## abandon

記為 `abandoned` 並存下工作區指紋，刪除 `open-step.json` 與 `brief.md`；不動任何其他檔案。輸出與 `finish` 相同，其中：

- `counts_as_failure` 為 `false`，`summary` 為 `null`，`dirty` 列出保留下來的變更。
- 快照可讀取時，`problems` 列出 `protected-changed`、`branch-changed`、`pushed`；不可讀取時為 `[]`，不影響放棄。

呼叫者必須先確認執行者已停止；腳本無法確認。

## test、keep-plan、clear

- `test`：規則與輸出不變；`running`、`pending-finalize` 由 `locked`、`step-open` 取代。不接受任何未提交的變更。執行期間持有鎖，其他寫入的指令得到 `locked`。
- `keep-plan`：不變，同樣以 `locked`、`step-open` 取代。
- `clear`：有未結束的步驟時拒絕，須先 `abandon`；紀錄無法讀取時照常清除。另外刪除 `open-step.json`、`brief.md` 與舊版的檔案。`plan-inputs.json` 的處理不變。

## 工作說明（`brief.md`）

英文純文字，第一行是 `Step <id>: <phase> of specs/<dir>`。必須包含：

1. 這是維護者啟動的工作，直接開始；不提問、不等核可；技術決定依 constitution、spec 與現有設計並寫下理由；需求矛盾時以 `requirements` 回報失敗。
2. 唯一的作法是使用 `<skills>/<speckit skill>/SKILL.md`：有 skill 工具就用它，沒有就讀取該檔並完整照做；不得手寫產物。`<skills>` 依 `--agent` 是 `.claude/skills` 或 `.agents/skills`。
3. 不得改動：受保護檔案（data-model 第 2 節，列出兩家）、其他 spec 的資料夾、`.specify/sdd-drive/`；不得勾選 checklist。
4. git：目前分支的名稱；可以 commit，不得 push、建立或切換分支、amend、rebase、reset、merge、stash、clean；這條優先於任何 `CLAUDE.md` 或 `AGENTS.md`；結束時沒有未提交的變更。
   非 git 專案寫明不 commit。check 只允許一個只含 `tasks.md` 的 commit。
5. 各步驟的規定：沿用 008、009、014、015 的內容（測試指令的寫法、任務格式與 `[P]`、勾選規則、checklist 的處理、`plan-input.md` 的逐項處理）。
6. implement 的平行規則（research R9）：條件、任何時刻最多 5 個、指派給 subagent 的文字、失敗時的處理、不能分派時改為依序執行。
7. `continues` 為 `true` 時：先檢查現況，從未完成處接著做，不重做已完成的部分。
8. 不寫入機密值；以 `SDD-REPORT` 結尾（data-model 第 3 節）。

除了第 2 項的路徑，以及步驟編號、spec、分支與測試指令，內容不因 agent 而異。
