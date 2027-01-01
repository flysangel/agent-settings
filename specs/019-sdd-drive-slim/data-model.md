# Data Model: sdd-drive 瘦身為判定與驗收

所有檔案都在 `.specify/sdd-drive/`，不入庫，只由 `sdd_drive.py` 寫入（同資料夾暫存檔再取代）。決定的理由見 [research.md](./research.md)。

| 檔案 | 用途 | 存在期間 |
|---|---|---|
| `.gitignore` | 固定內容，不變 | 長期 |
| `state.json` | 步驟紀錄、測試紀錄、既有基準 | 長期 |
| `plan-inputs.json` | 014 的格式，不變 | 長期 |
| `lock` | 單一指令執行期間的鎖 | 長期（內容無意義） |
| `open-step.json` | 未結束步驟的開始狀態 | `start` 到 `finish` 或 `abandon` |
| `brief.md` | 未結束步驟的工作說明 | 同上 |
| `cancel`、`batches.json`、`plan-handover.json` | 舊版的檔案，只認得、不讀取 | 第一次寫入 `schema: 2` 後刪除 |

資料夾內有其他檔案時為 `conflict`，不讀不寫。

## 1. state.json（`schema: 2`）

```json
{
  "tool": "sdd-drive",
  "schema": 2,
  "attempts": [],
  "baseline": ["001-deploy-tool"],
  "baseline_reset": false,
  "tests": []
}
```

### 步驟紀錄（`attempts[]`）

| 欄位 | 型別 | 說明 |
|---|---|---|
| `id` | 正整數，遞增 | 步驟編號 |
| `spec` | 字串 | `specs/` 下的資料夾名稱 |
| `phase` | `plan`、`tasks`、`implement`、`check` | 步驟 |
| `agent` | `claude`、`agy` | 執行的 agent |
| `model` | 字串，`[A-Za-z0-9._\[\]-]{1,64}` | 要求的模型 |
| `reason` | 1–300 字元的單行字串 | 選擇理由；符合機密樣式時拒絕 |
| `started_at`、`ended_at` | UTC 時間 | `outcome` 為 `null` 時 `ended_at` 為 `null` |
| `outcome` | 見下表，或 `null` | `null` 代表未結束 |
| `report` | 物件或 `null` | 執行者的說法（第 3 節） |
| `problems` | `[{"code", "paths"}]` | 驗收發現的問題，沒有時為 `[]` |
| `worktree` | 雜湊或 `null` | 放棄時工作區的指紋；其他結果為 `null` |
| `task_ids` | 任務編號清單或 `null` | tasks 成功、或對照檢查附加後的全部編號，用來發現被刪除的任務 |
| `convergence` | `converged`、`tasks-appended` 或 `null` | 依檔案判定的對照檢查結果 |
| `tasks_hash` | 雜湊或 `null` | 結束時的 `tasks.md` |
| `appended` | 任務編號清單或 `null` | 對照檢查附加的任務 |

規則：最多一筆 `outcome: null`，而且必須是最後一筆。

| `outcome` | 意義 | 計為失敗 |
|---|---|---|
| `succeeded` | 宣稱完成且通過驗收 | 否 |
| `failed` | 執行者回報失敗 | 是 |
| `verify-failed` | 宣稱完成但驗收不符 | 是 |
| `gaps-found` | 對照檢查附加了漏做的任務 | 是（008 FR-023） |
| `abandoned` | 明確放棄，或由舊版的中斷轉換而來 | 否 |

`problems[].code`：`plan-missing`、`tasks-missing`、`tasks-unfinished`、`tasks-removed`、`protected-changed`、`branch-changed`、
`pushed`、`uncommitted`、`check-no-tasks`、`check-rewrote-tasks`、`check-touched-files`、`report-mismatch`。
`report-mismatch` 只是提示，不會使結果變成失敗。

### 測試紀錄（`tests[]`）

欄位不變：`spec`、`tasks_hash`、`command`、`exit_code`、`head`、`at`。執行者固定是 `sdd-drive` 自己，沒有模型，所以不另設 agent、模型與理由。

### 狀態轉換

```text
（沒有未結束的步驟）── start ──▶ 未結束（outcome: null）
未結束 ── finish（completed）──▶ succeeded｜verify-failed｜gaps-found
未結束 ── finish（failed）────▶ failed
未結束 ── abandon ───────────▶ abandoned
```

沒有其他轉換，也沒有依時間的轉換。

### 由 `schema: 1` 轉換

| 舊 | 新 |
|---|---|
| `outcome` 為 `succeeded`、`failed`、`verify-failed`、`gaps-found` | 不變 |
| `outcome` 為 `usage-limit`、`api-error`、`interrupted`、`launch-failed`、`null` | `abandoned`；`ended_at` 為 `null` 時填 `started_at` |
| `detail.code`、`detail.paths` | `code` 在新的清單內時轉為一筆 `problems`；否則 `[]` |
| `worktree` | 只在轉為 `abandoned` 時保留 |
| `report`、`reason`、`model`、`spec`、`phase`、`id`、時間、`task_ids`、`convergence`、`tasks_hash`、`appended` | 不變 |
| （沒有） | `agent: "claude"` |
| `session_id`、`resume`、`model_used`、`auto`、`limit`、`auto_resume`、`permission_denials`、`launch`、`driver` | 捨棄 |

`baseline`、`baseline_reset`、`tests` 不變。轉換後依 `schema: 2` 的規則檢查。只在記憶體進行，由下一個會寫入的指令存檔。

## 2. open-step.json（`schema: 1`）

| 欄位 | 說明 |
|---|---|
| `tool`、`schema` | `sdd-drive`、`1` |
| `attempt` | 步驟編號，必須等於未結束的那一筆 |
| `branch`、`head` | 開始時的分支與 HEAD；非 git 專案為 `null` |
| `refs` | `refs/remotes` 的名稱與 commit |
| `protected` | 受保護檔案的路徑與雜湊（不存在為 `null`） |
| `plan_items` | 步驟是 plan 時，交給它的項目 `[{"constraint", "text"}]`；其他為 `[]` |
| `tasks` | 步驟是 check 時 `{"length", "hash", "ids"}`（換行正規化後的文字）；其他為 `null` |
| `tree` | 步驟是 check 時，所有未被忽略檔案的路徑與雜湊；其他為 `null` |

名稱符合機密樣式的路徑與 ref，以 `(not shown) <名稱的 SHA-256>` 為鍵；比對時以相同方式轉換目前的名稱。輸出一律顯示 `(not shown)`。

**受保護檔案**：

- `.specify/memory/constitution.md`
- 每份 spec 的 `spec.md`、`plan-input.md` 與 `checklists/` 內所有檔案
- `.specify/templates/`、`.specify/scripts/`、`.specify/integrations/`、`.specify/workflows/`
- `.specify/integration.json`、`.specify/init-options.json`
- `.claude/skills/speckit-*/` 與 `.agents/skills/speckit-*/`

不含任何 `__pycache__` 資料夾。

## 3. 執行者的回報

工作說明要求執行者的最後一段是下列純文字；不適用的行省略：

```text
SDD-REPORT
status: completed | failed
convergence: converged | tasks-appended
kind: requirements | blocked-task | tests | tooling | other
step: <在哪裡失敗>
reason: <為什麼>
tasks: T001,T002
summary: <做了什麼、有哪些 commit>
```

- `convergence` 只用於完成的 check。`kind`、`step`、`reason` 只用於失敗，且失敗時必填。`tasks` 只用於失敗。
- 協調者把各行轉為 `finish` 的參數，不增減內容。
- 長度上限：`step` 200、`reason` 與 `summary` 各 1000 字元，都是單行。符合機密樣式的內容以 `(not shown: looks like a secret)` 取代後才保存。

保存在 `attempts[].report` 的格式與舊版相同：`{"status", "summary", "convergence"?, "failure"?: {"kind", "step", "reason"}, "tasks"?}`。

## 4. 下一步的判定

對每份 spec 依編號由小到大，取第一份未完成的。單一 spec 的步驟由上而下取第一個成立的：

| 條件 | 下一步 |
|---|---|
| 依下方規則已完成 | 無 |
| 最近一次嘗試是 `failed`、`verify-failed` 或 `abandoned`，且不屬於 [research.md](./research.md) R7 的例外 | 同一個步驟 |
| `plan.md` 不存在或仍是範本 | plan |
| `tasks.md` 不存在、仍是範本或沒有任務 | tasks |
| 有未勾選的任務 | implement |
| 既有基準：目前的 `tasks.md` 沒有通過的測試 | test |
| 非基準：目前的 `tasks.md` 與 HEAD 沒有通過的測試 | test |
| 其他 | check |

**完成**：任務全部勾選，且目前的 `tasks_hash` 有 `converged` 的成功檢查（非基準），或有通過的測試（既有基準）。基準的認定不變（008 FR-025）。

整個專案的 `next.action` 由上而下：舊版流程仍持有鎖且有沒有結果的嘗試時為 `locked`；有未結束的步驟為 `step-open`；`plan-input.md` 有問題或未套用的項目為 `plan-input`（014，下一步本來就是 plan 的 spec 不列未套用的項目）；
都完成為 `none`；下一步是測試為 `test`；其他為 `start`。
