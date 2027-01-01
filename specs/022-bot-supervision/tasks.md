---

description: "022-bot-supervision 的任務清單"
---

# Tasks: bot 監督 SDD 並完成 PR 與合併

**Input**: `specs/022-bot-supervision/` 的設計文件

**Prerequisites**: [plan.md](./plan.md)、[spec.md](./spec.md)、[research.md](./research.md)、[data-model.md](./data-model.md)、[contracts/](./contracts/)、[quickstart.md](./quickstart.md)

**Tests**: 要做。FR-018、constitution 原則 II 與 plan 都要求在兩個平台通過的自動測試。每個階段先寫測試（此時預期失敗），再實作。

**Organization**: 依 user story 分階段。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可以和同一階段的其他 [P] 任務同時做（不同檔案、互不相依）
- **[Story]**: 對應 spec.md 的 user story（US1 到 US4）

下文的簡寫：

| 簡寫 | 路徑 |
|---|---|
| `supervise.py` | `orca/project-supervisor/skills/sdd-watch/scripts/supervise.py` |
| `check.py` | `orca/project-supervisor/skills/sdd-watch/scripts/check.py` |
| `SKILL.md` | `orca/project-supervisor/skills/sdd-watch/SKILL.md` |
| `SOUL.md` | `orca/project-supervisor/SOUL.md` |

---

## Phase 1: Setup

**Purpose**: bot 的紀錄不入庫、不部署，更新與移除都不更動。

- [X] T001 [P] 在 `.gitignore` 加入 `orca/project-supervisor/skills/sdd-watch/records/`（data-model.md §1）
- [X] T002 [P] 在 `tools/deploy.py` 的 `ORCA_UNMANAGED` 加入 `skills/sdd-watch/records/`（data-model.md §1）
- [X] T003 [P] 在 `tests/unit/test_deploy_orca.py` 加測試：安裝、更新與移除都不更動 bot 資料夾內的 `skills/sdd-watch/records/`；來源含該路徑的檔案時停止

---

## Phase 2: Foundational

**Purpose**: 所有 user story 共用的指令骨架、事件紀錄與專用工作目錄。

**CRITICAL**: 本階段完成前不開始任何 user story。

- [X] T004 在 `tests/conftest.py` 加共用 fixture（research R13）：暫存的 bare repo 作為 `origin`、維護者的專案目錄、放有本 repo `sdd-drive` 與 `sdd-grill` 的暫存 HOME、`gh` 與 `orca` 的替身、可調整的時鐘。替身在行程內取代 `supervise.py` 執行子程序與取得時間的單一函式，`git` 與 `uv` 照實執行
- [X] T005 [P] 在新檔 `tests/unit/test_supervise.py` 寫測試：stdout 是單一 JSON 與結束碼（contracts/cli.md「共通規定」）、專案鍵（data-model.md §1）、事件的寫入、鎖、不完整的最後一行與紀錄損壞、機密文字整筆拒絕（data-model.md §3）、`dependencies = []`
- [X] T006 [P] 在新檔 `tests/unit/test_supervise_git.py` 寫測試：`handover` 建立 clone 與設定（data-model.md §2）、重複執行不建第二個、同名資料夾沒有標記時 `workspace-conflict`、worktree 得到同一個 clone、`no-origin`、`default-branch`、維護者目錄含 `.git` 沒有任何變化、`stop` 後不再是監督中
- [X] T007 在新檔 `supervise.py` 建立骨架（contracts/cli.md「共通規定」與 `reason` 表）：inline metadata 且 `dependencies = []`、參數解析、JSON 輸出與結束碼、子程序與時鐘各由單一函式處理、以已部署的 `sdd-grill` 判斷機密、對外文字拒絕信箱與本機路徑、只附加的事件紀錄（data-model.md §1、§3 的 `event.v`、`event.id`、`event.at`、`event.type`）與推得狀態（§4）。原始碼本身不得含 `tests/unit/test_orca_bot.py` 的 `PRIVATE` 樣式或疑似機密的行
- [X] T008 在 `supervise.py` 實作 `handover` 與 `stop`：預設分支檢查、`<資料夾名稱>-bot` 的 clone 與本機 git 設定（data-model.md §2）、`refs/agent-settings/source`、`handover` 與 `stop` 事件（research R2、R5）

**Checkpoint**: 可以接手一個專案並停止追蹤。

---

## Phase 3: User Story 1 - 交給 bot 後自動做到合併 (Priority: P1) MVP

**Goal**: 文件先以 PR 進入 `main`，之後每份 spec 依序派工、驗收、開 PR、通過門檻後合併。

**Independent Test**: 以暫存 `origin` 與替身跑兩份 spec：先併入文件，再依序各一個以 `main` 為 base 的 PR 並合併，維護者目錄沒有變化。

### Tests for User Story 1

- [X] T009 [P] [US1] 在 `tests/unit/test_supervise_git.py` 加測試：`docs`（research R3，含 `needed: false`、`source-dirty`、`docs-conflict`）、`sync`、`deliver`（clone 內 `git push origin` 失敗而 `deliver` 成功、`remote-changed`、`diverged`、`pr-open`、不重複開 PR、已關閉的 PR、PR 說明的內容）、`merge`（squash、merge、rebase 三種，每一步中斷後重跑，分支清理完成且 `main` 最新）
- [X] T010 [P] [US1] 在 `tests/unit/test_supervise.py` 加測試：`status` 的各個 `action`（contracts/cli.md，提問、`wait`、`plan-input`、`checklists` 與 `final-report` 除外）、`dispatch`、`judge`、`confirm`，以及 `gate` 的每一項分別不通過、查不到、`pending`、`needed` 或 commit 已改變時都不合併（contracts/merge-gate.md，含文件 PR 的 `content`）
- [X] T011 [P] [US1] 在 `tests/unit/test_orca_bot.py` 更新與新增測試：受管理的檔案清單加入 `scripts/supervise.py`；有交付紀錄時執行者結束或等待輸入喚醒一次、超過 30 分鐘但有進展不喚醒、沒有進展喚醒一次、紀錄無法讀取第二次才喚醒、停止追蹤後不喚醒；沒有紀錄時維持原行為（contracts/cli.md「check.py 的喚醒條件」）；`SOUL.md` 與底稿的差異依 contracts/bot-content.md 更新（本階段只含 T019 的部分）；`SKILL.md` 含該契約「skills/sdd-watch」的第 1、2、3、6、7、9 項
- [X] T012 [P] [US1] 在 `tests/unit/test_claude_md.py` 加測試：Git 段第三條含 Project Supervisor 的例外與「執行步驟的 agent 一律不 push」，段落仍是三條（contracts/bot-content.md）

### Implementation for User Story 1

- [X] T013 [US1] 在 `supervise.py` 實作 `sync` 與 `docs`（research R3；contracts/cli.md「指令」與「共通規定」）
- [X] T014 [US1] 在 `supervise.py` 實作 `status` 與 `dispatch`：由上而下的 `action` 表（contracts/cli.md；提問、`wait`、`plan-input`、`checklists` 與 `final-report` 的列由 T024、T031、T036 加入）、`sdd_drive.py status` 的原樣輸出、`orca agent list` 不可用時為 `worker-unknown`、`dispatch` 事件（data-model.md §3、§5）
- [X] T015 [US1] 在 `supervise.py` 實作 `gate`、`judge` 與 `confirm`（contracts/merge-gate.md；受保護的檔案清單見該文件）：`judge --item` 為 `platforms`、`leftovers`、`acceptance`（`--value pass|fail`）或 `risk`（`--value low|high`）；`confirm --condition` 只接受該文件標為可確認的條件；兩者都綁定 PR 目前的 commit（data-model.md §5 的 `judgement.head`、`confirmation.head`）
- [X] T016 [US1] 在 `supervise.py` 實作 `deliver`（`--spec` 與 `--docs`）：檢查 `done` 與分支名稱、以 `ls-remote` 比對、以 URL push 後 `fetch`、建立或更新以 `main` 為 base 的 PR、由紀錄產生標題與說明（contracts/cli.md「PR」）、`delivery` 事件（data-model.md §3，文件 PR 的 `delivery.spec` 為 `null`）
- [X] T017 [US1] 在 `supervise.py` 實作 `merge`：重新檢查門檻、依 `viewerDefaultMergeMethod` 與 `--match-head-commit` 合併、確認 `MERGED`、以 `--force-with-lease` 刪除遠端分支、刪除本地分支、fast-forward `main`、`merge` 事件；中斷後從實際狀態接續（research R12）
- [X] T018 [P] [US1] 在 `check.py` 讀取同一份紀錄（依檔案路徑載入同資料夾的 `supervise.py`），加入執行者結束或等待輸入、30 分鐘沒有進展（HEAD、未提交檔案與任務數都沒變）、紀錄無法讀取與停止追蹤的判斷；沒有交付紀錄時行為、輸出與 `state.json` 格式不變（research R8、contracts/cli.md）
- [X] T019 [P] [US1] 依 contracts/bot-content.md 的表調整 `SOUL.md` 中流程與合併的部分：直接使用 `sdd_drive.py`、文件先併入、一次一份、專用工作目錄、只有 bot push 與合併、合併門檻第 4 與第 5 項、切回主分支更新；表外文字逐字保留
- [X] T020 [P] [US1] 以英文改寫 `SKILL.md`：依 `supervise.py status` 的 `action` 說明每一步，涵蓋 contracts/bot-content.md「skills/sdd-watch」的第 1、2、3、6、7、9 項與 contracts/merge-gate.md「結果的處理」；保留「30 minutes」與對 `SOUL.md` 的引用（既有測試要求）
- [X] T021 [P] [US1] 依 contracts/bot-content.md 改寫 `claude/CLAUDE.md` 的 Git 段第三條與它的預期

**Checkpoint**: 沒有紅線時，可以從交付做到全部合併。

---

## Phase 4: User Story 2 - 該停的時候停下來 (Priority: P1)

**Goal**: 紅線一律等維護者，時間經過也不繼續。

**Independent Test**: 每一種紅線經過一天後 `adopt` 仍拒絕，`status` 是 `waiting`，沒有合併。

### Tests for User Story 2

- [X] T022 [P] [US2] 在 `tests/unit/test_supervise.py` 加測試：data-model.md §3 表中每一種紅線經過一天後 `adopt` 拒絕（`red-line`）、`question.options`、`question.recommended`、`question.scope` 與 `question.kind` 的驗證、重複提問傳回同一筆、`answer`、`status` 的 `waiting`、`plan-input` 與 `checklists`
- [X] T023 [P] [US2] 在 `tests/unit/test_orca_bot.py` 加測試：只等待紅線回覆時不喚醒；`SOUL.md` 的紅線調整與 `SKILL.md` 的第 5 項（contracts/bot-content.md；同時更新與底稿差異的行數斷言）

### Implementation for User Story 2

- [X] T024 [US2] 在 `supervise.py` 實作 `ask`、`answer` 與 `adopt`（紅線拒絕；`decision` 滿 180 秒才接受）與 `status` 的 `question-due`、`waiting`、`plan-input`、`checklists`：事件 `question`、`answer`、`adoption`，欄位依 data-model.md §3 的 `question.kind`、`question.options`、`question.recommended`、`question.scope`（research R9）
- [X] T025 [US2] 在 `check.py` 加入「只等待紅線的回覆時不喚醒」（contracts/cli.md）
- [X] T026 [US2] 依 contracts/bot-content.md 調整 `SOUL.md` 的紅線：加上 checklist 與 `plan-input.md`，管理者未提交的改動限定為會受影響的
- [X] T027 [US2] 在 `SKILL.md` 加入紅線與提問的步驟：先 `ask` 再以文字列出選項並結束回合、各 `reason` 對應的紅線（contracts/cli.md）、`--ignore-checklists` 與 `keep-plan` 只在維護者明確決定後使用（contracts/bot-content.md 第 5 項、research R9）

**Checkpoint**: US1 與 US2 合起來可以安全地交給 bot。

---

## Phase 5: User Story 3 - 一般問題由 bot 處理並留下紀錄 (Priority: P2)

**Goal**: bot 自行補做與採用推薦答案，次數有上限，全部留下紀錄。

**Independent Test**: 一個漏做與一個不回覆的提問：補做任務附加到 `tasks.md`、滿 180 秒採用推薦答案、兩者都在紀錄中；第三次介入被拒絕。

### Tests for User Story 3

- [X] T028 [US3] 在 `tests/unit/test_supervise.py` 加測試：179 秒拒絕（`too-early`）而 180 秒採用、`intervene` 第三次拒絕（`limit`）、維護者回覆後重新計算（data-model.md §4）、`intervention.stage` 與 `intervention.scope` 的值、`wait`、`scope: requirement` 的自行決定使 `decisions` 不通過而 `confirm` 後通過
- [X] T029 [US3] 在 `tests/unit/test_supervise_git.py` 加測試：`intervene --repair-task` 在 `tasks.md` 結尾附加一項未完成任務並 commit，`sdd-drive` 重新判定為 implement
- [X] T030 [US3] 在 `tests/unit/test_orca_bot.py` 加測試：提問到期與 `wait` 到期各喚醒一次，6 小時後仍未處理時再一次；`SKILL.md` 的第 4、8 項（contracts/bot-content.md）

### Implementation for User Story 3

- [X] T031 [US3] 在 `supervise.py` 實作 `intervene`（含 `--repair-task`）、`wait` 與 `status` 的卡點次數：`intervention.stage` 為 research R10 的值，`intervention.scope` 依 data-model.md §3，上限依 §4；`wait` 事件的 `until` 為 UTC
- [X] T032 [US3] 在 `check.py` 加入提問到期與 `wait` 到期的喚醒，每個期限一次、6 小時後再一次（contracts/cli.md）
- [X] T033 [US3] 在 `SKILL.md` 加入介入步驟：修補最多 2 次、`adopt` 前先看對話有沒有回覆與之後的不同意見如何處理、用量用完時 `wait`、執行者留下未提交變更的處理（contracts/bot-content.md 第 4、6、8 項、research R10）

**Checkpoint**: 一般問題不需要維護者。

---

## Phase 6: User Story 4 - 回報 (Priority: P2)

**Goal**: 每小時總回報與結案回報由紀錄產生。

**Independent Test**: 以時鐘經過一小時得到一次總回報；全部合併後結案回報含所有介入與其他選項，送出後停止追蹤。

### Tests for User Story 4

- [X] T034 [US4] 在 `tests/unit/test_supervise.py` 加測試：`report --hourly` 與 `--final` 的內容（各 spec 進度、PR 與 CI、全部介入、採用的推薦答案、其他選項、待決定事項）、未完成或有待回覆事項時拒絕結案、`--sent` 只記錄且結案時停止追蹤（`report.kind`，data-model.md §3）、回報不含 `source` 與 `workspace` 的路徑、含機密、信箱或本機路徑時拒絕且輸出不含該值、`status` 的 `final-report`
- [X] T035 [US4] 在 `tests/unit/test_orca_bot.py` 加測試：總回報到期喚醒一次；`SOUL.md` 的「追蹤節奏」調整與 `SKILL.md` 的第 10 項（contracts/bot-content.md）

### Implementation for User Story 4

- [X] T036 [US4] 在 `supervise.py` 實作 `report`（`--hourly`、`--final`、`--sent`）與 `status` 的 `final-report`（contracts/cli.md、research R11；`report.kind` 依 data-model.md §3，到期依 §4）
- [X] T037 [US4] 在 `check.py` 加入總回報到期的喚醒（contracts/cli.md）
- [X] T038 [US4] 依 contracts/bot-content.md 調整 `SOUL.md` 的「追蹤節奏」：「毫無進展」的定義、以文字提問、紀錄與回報由 `supervise.py` 產生
- [X] T039 [US4] 在 `SKILL.md` 加入回報步驟：送出後才 `report --sent`，結案回報送出後移除 automation、保留 clone（contracts/bot-content.md 第 10 項）

**Checkpoint**: 四個 user story 都完成。

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T040 [P] 依完成的行為改寫 `orca/project-supervisor/skills/sdd-watch/README.md`（繁體中文，含 clone 與紀錄的位置；contracts/bot-content.md）
- [X] T041 [P] 在 `orca/README.md` 的部署檔案表加入 `scripts/supervise.py`，在不會更動的檔案加入 `records/`，並說明專用工作目錄
- [X] T042 [P] 在 `README.md` 說明如何把專案交給 Project Supervisor、bot 會做什麼與何時停下來
- [X] T043 依 `specs/022-bot-supervision/quickstart.md` 執行 `uv run --with pytest pytest`，對照其情境表補齊缺少的測試並修正失敗（`tests/unit/test_supervise.py`、`tests/unit/test_supervise_git.py`、`tests/unit/test_orca_bot.py`、`supervise.py`、`check.py`）

---

## Dependencies & Execution Order

### Phase Dependencies

- Phase 1 沒有相依。
- Phase 2 依賴 Phase 1，阻擋所有 user story。
- US1（Phase 3）依賴 Phase 2。
- US2、US3、US4 依序做：它們和 US1 改同一批檔案（`supervise.py`、`check.py`、`SKILL.md`、測試檔），不能同時進行。US3 另依賴 US2 的 `ask` 與 `adopt`。
- Phase 7 依賴全部 user story。

```text
Setup ─> Foundational ─> US1 ─> US2 ─> US3 ─> US4 ─> Polish
```

### Within Each User Story

- 先寫測試，再實作。
- `supervise.py` 的任務依編號進行。
- US1 的 `check.py`（T018）載入 `supervise.py` 讀取紀錄的函式，只依賴 T007。

### Parallel Opportunities

| 階段 | 可同時進行 |
|---|---|
| Setup | T001、T002、T003 |
| Foundational | T005、T006（T004 之後） |
| US1 | 測試 T009、T010、T011、T012；實作 T018、T019、T020、T021，可與依序進行的 T013 到 T017 並行 |
| US2 | 測試 T022、T023 |
| Polish | T040、T041、T042 |

US3 與 US4 每個檔案各有相依順序，依編號進行。

## Parallel Example: User Story 1

```text
同時：T009 tests/unit/test_supervise_git.py
      T010 tests/unit/test_supervise.py
      T011 tests/unit/test_orca_bot.py
      T012 tests/unit/test_claude_md.py
之後同時：T018 check.py、T019 SOUL.md、T020 SKILL.md、T021 claude/CLAUDE.md
依序：T013 → T014 → T015 → T016 → T017（supervise.py）
```

## Implementation Strategy

- **MVP**: Phase 1 到 Phase 3。可驗證交付到合併的流程。
- **可實際交付給 bot 的最小範圍**: 加上 Phase 4。US2 與 US1 同為 P1，在紅線完成前不部署使用。
- **之後**: US3 減少打斷，US4 提供回報，各自完成後執行一次全部測試。

## Notes

### 本階段的決定

- `judge --value`：contracts/merge-gate.md 只定義了 `risk` 的 `low` 與 `high`，其餘三項定為 `pass` 與 `fail`。理由：四項門檻的結果只有通過與否，固定值讓 `gate` 不必解讀自由文字；理由另記在 `--why`。
- `adopt` 的 180 秒期限與紅線拒絕放在同一個任務（T024）。理由：是同一個指令的同一段判斷，分兩次做會讓 US2 結束時留下可提早採用的指令。
- `check.py` 依檔案路徑載入 `supervise.py`。理由：plan 規定兩者讀取同一份紀錄，格式只實作一次；測試以檔案路徑載入 `check.py` 時也能運作。
- 測試替身在行程內取代單一的子程序函式，不放假的執行檔。理由：Windows 與 Linux 用同一種寫法（原則 II）。

### 需要維護者或 push 才能完成

以下不是任務，實作階段不執行。

- push 之後確認 CI 的 `test` job 在 `ubuntu-latest` 與 `windows-latest` 都通過（FR-018）。
- [quickstart.md](./quickstart.md)「人工驗收」第 1 到 6 步：部署後以測試專案實際監督，含紅線、關閉執行者、超過一小時的回報、automation 的 precheck 能取得執行者狀態，以及在 Windows 重複一次。會使用模型用量並在 GitHub 建立 PR。

## Phase 8: Convergence

- [X] T044 在 `supervise.py` 的 `deliver` 與門檻的 `secrets` 檢查要交付的每一個 commit 所新增的行，不只比對分岔點與分支頂端：目前在一個 commit 加入、後一個 commit 刪除的疑似機密仍會被 push，且 `secrets` 通過。`findings` 仍只輸出檔案與行號，維護者確認的方式不變；在 `tests/unit/test_supervise_git.py` 加測試 per FR-013、FR-009 (partial)
- [X] T045 在 `supervise.py` 的 `report` 納入 `stop` 之前與目前交付範圍內的 spec 及仍未合併的 PR 有關的 `delivery`、`intervention` 與 `adoption`：目前 `this_period` 只取最近一次 `stop` 之後的事件，有進行中的 PR 時 `stop` 再 `handover`，結案回報會漏掉該 PR 與先前的介入；在 `tests/unit/test_supervise.py` 加測試 per US4/AC2、SC-006 (partial)
- [X] T046 在 `check.py` 的 `pull_requests` 讓受監督的 PR 由 `mergeable` 為 `UNKNOWN` 變成 `MERGEABLE` 時也算變化：目前兩者的比對值相同，門檻的 `pull-request` 因 GitHub 尚未算出而 `pending` 時，算出後不會喚醒 bot。沒有交付紀錄的專案維持原行為；在 `tests/unit/test_orca_bot.py` 加測試 per FR-014、contracts/merge-gate.md「結果的處理」 (partial)

## Phase 9: Convergence

- [X] T047 在 `supervise.py` 的 `own_decisions` 與 `reported_events` 只以 spec 的 `merge` 作為未指明 spec 的決定的分界，不含文件 PR 的 `merge`（`spec` 為 `null`）：目前在文件 PR 合併前採用的未指明 spec、`scope: requirement` 的推薦答案，在該 PR 合併後不再計入，下一份 spec 的 `decisions` 通過並自動合併；在 `tests/unit/test_supervise.py` 加測試 per FR-009、SC-002 (partial)
- [X] T048 在 `supervise.py` 的門檻讓 `decisions` 的 `confirmation` 只涵蓋它之前的自行決定：目前只比對 commit，維護者確認後 bot 在同一個 commit 再採用或介入 `scope: requirement` 的事項，`decisions` 仍通過並自動合併；之後有新的決定時必須重新確認，再次以相同文字 `confirm` 也要寫入新的事件；在 `tests/unit/test_supervise.py` 加測試 per FR-009、SC-002 (partial)
- [X] T049 在 `supervise.py` 的 `describe_spec` 納入未指明 spec 而屬於目前這份 spec 的 `adoption`，範圍與 `own_decisions` 相同：目前門檻的 `decisions` 會因它不通過，PR 說明的「採用的推薦答案」卻沒有列出；在 `tests/unit/test_supervise.py` 加測試 per US1/AC3、contracts/cli.md「PR」 (partial)

## Phase 10: Convergence

- [X] T050 在 `supervise.py` 的 `documents` 讓重新交付後仍未開始的 spec 的文件照常先併入 `main`：目前最近一次 `handover` 之後只要有任何 `dispatch` 就視為文件已處理完，維護者在 001 進行中提交 002 的新文件或修改並重新交付，001 再派工並合併後，`docs` 仍輸出 `needed: false`；002 不在 `main` 時 `status` 停在 `blocked`，已在 `main` 時直接以舊的 `spec.md` 開始，以相同 commit 再次 `handover` 也無法恢復。已開始的 spec 與已合併的文件 PR 維持不再視為衝突；在 `tests/unit/test_supervise_git.py` 加這兩種情況的測試 per FR-003、US1/AC1 (partial)
- [X] T051 在 `SKILL.md` 的「Ending a step」讓 `gaps-found` 先以 `supervise intervene --stage check` 登記再繼續（不加 `--repair-task`，任務已由對照檢查附加），並適用同一卡點 2 次的上限：目前只寫「Go on」，漏做的補做不會出現在紀錄、PR 說明與回報，也沒有次數限制。先看 `finish` 的 `findings`，不是單純漏做（多做或有需求爭議）的依 `SOUL.md` 提問或列為紅線；在 `tests/unit/test_orca_bot.py` 加測試 per US3/AC1、FR-011、FR-016、SC-006 (partial)

## Phase 11: Convergence

- [X] T052 在 `supervise.py` 的 `documents` 讓文件 PR 的 `merge` 只涵蓋該 PR 實際帶入的文件：目前最近一次 `handover` 之後只要有 `spec` 為 `null` 的 `merge` 就輸出沒有文件。文件 PR 已在 GitHub 合併而 bot 還沒執行 `merge --docs` 時，維護者提交新的或修改過的 `spec.md` 並重新交付，之後登記的 `merge` 會讓這些文件不再併入，`docs` 輸出 `needed: false`，`status` 直接是 `start`，以舊的 `spec.md` 實作。已由該 PR 併入、之後在 `main` 又修改的文件維持不視為衝突；同步更新 research.md R14「重新交付後的文件」，並在 `tests/unit/test_supervise_git.py` 加新增與修改兩種情況的測試 per FR-003、US1/AC1 (partial)
- [X] T053 讓合併前的 PR 說明包含交付之後才登記的介入與採用的推薦答案：目前只有 `deliver` 會更新說明，而 `SKILL.md` 只在維護者確認或 commit 不同時要求再次 `deliver`；CI 因專案以外的原因失敗，以不含 `--repair-task` 的 `intervene --stage ci` 登記並重跑後，門檻通過即合併，PR 說明沒有這次介入。由 `supervise.py` 的 `merge` 在合併前確認說明是最新的，不只依賴 `SKILL.md` 的步驟；在 `tests/unit/test_supervise_git.py` 加介入與採用的測試 per US1/AC3、contracts/cli.md「PR」 (partial)

## Phase 12: 事實在寫入時記錄（research R15）

**Purpose**: 維護者於 2027-01-02 決定以小型重整取代逐項修補。原則、12 個缺口的編號、各項決定與沒有選擇的做法見 [research.md](./research.md) R15；欄位見 [data-model.md](./data-model.md) §3、§4；指令與門檻見 [contracts/](./contracts/)。不修改 `spec.md` 與 constitution。

**與 T052、T053 的關係**: 先做本階段，不要另外為 T052、T053 寫一次修補。T054 與 T055 完成後，T052 的內容也完成；T063 完成後，T053 的內容也完成。確認該項要求的測試都存在並通過後，才分別勾選。

**進行方式**: 依編號逐項進行，不平行，因為多數任務修改 `supervise.py` 的同一區域。每項先寫測試並看到它失敗，再實作；完成時全部測試通過。新的事件欄位與寫入、使用它的程式在同一項加入，`EVENT_FIELDS`、`tests/unit/test_orca_bot.py` 直接寫入的事件與比對完整欄位的測試同時更新。

**既有測試**: 只有任務中指明「行為改變」的測試可以改變預期，並改為檢查新的行為；其他測試只能補上新欄位或新參數，不得刪除斷言或放寬條件。沒有列出的測試失敗時，先查明原因。

- [X] T054 在 `supervise.py` 的 `EVENT_FIELDS`、`command_deliver` 與 `command_merge` 加入 `delivery.files`（文件 PR 帶入的 `{路徑: [mode, 物件編號]}`，spec 的 PR 為 `null`）與 `merge.commit`（`main` 上的合併 commit，取自已驗證的 `mergeCommit`）。本項不改變其他行為；在 `tests/unit/test_supervise_git.py` 加測試：三種合併方式與中斷後重跑都記錄正確的值；同步更新 `tests/unit/test_supervise_git.py` 的 `test_a_secret_that_a_later_commit_removes_is_still_found` 與 `tests/unit/test_orca_bot.py` 直接寫入的 `delivery`（只補欄位） per FR-003、data-model.md §3
- [X] T055 在 `supervise.py` 改寫 `documents`，依 research R15「文件是否已在 `main`」逐檔做三方比較，完成 T052 並解決缺口 1、2、4（文件部分）：刪除「有文件 PR 的 `merge` 就輸出沒有文件」與 `started` 的判斷；共同版本取分岔點，或較新的已合併文件 PR 所帶入的內容（以 `merge.pr`、`merge.head` 找到 `delivery.files`，並以 `is_ancestor` 判斷 `merge.commit` 是否已在分岔點的歷史中）；`main_had` 保留，但起點改為帶入該檔案的合併 commit。只比較在 `origin/main` 未完成（`specs_at`）且不在進行中的 spec，以及不屬於 spec 的文件；新增 `in_progress` 函式判斷進行中的 spec（clone 有分支，或有未合併的 PR）。在 `tests/unit/test_supervise_git.py` 加測試：T052 的新增與修改兩種情況；文件 PR 登記合併後再修改同一檔案、改回舊版，都再以文件 PR 併入且內容逐位元組相同；帶入後只有 `main` 修改時不需要併入；兩邊都修改時 `docs-conflict`；維護者把 `main` 併入自己的分支後再修改時可以併入；已合併的 spec 在 `main` 重新有未完成的任務時，修改過的 `spec.md` 會併入。`test_documents_that_are_settled_are_no_conflict_later` 與 `test_documents_handed_over_during_a_spec_come_in_after_it` 的預期不變 per FR-003、US1/AC1
- [X] T056 在 `supervise.py` 處理撤回的文件與 spec（缺口 3）：已由文件 PR 帶入的文件在維護者的新 commit 中刪除時，`documents` 以 `docs-conflict` 列出；`command_handover` 在 commit 與上次相同時，也把維護者的 commit 與 `origin/main` 都已沒有的 spec 移出範圍並寫入新的 `handover`，仍在其中一邊的已完成 spec 照舊保留。在 `tests/unit/test_supervise_git.py` 加測試：刪除後 `status` 是 `docs`、`docs` 拒絕且沒有開始該 spec；維護者在 `main` 也刪除並以相同 commit 重新交付後，該 spec 不在範圍，其餘完成時可以結案；範圍沒有變化時仍不寫入事件 per FR-003、contracts/cli.md
- [X] T057 在 `supervise.py` 新增 `is_merged` 函式，依 data-model.md §4「已合併的 spec」判斷，`unmerged`、`command_status` 的 `merged` 與 `progress_line` 共用，不再看是否曾有 `merge` 事件（缺口 4 的其餘部分）；`command_merge` 對已合併的目標重複執行時，`--spec` 的該 spec 又未完成，或 `--docs` 還有文件要併入，就以 `not-ready` 拒絕，不傳回先前的合併。在 `tests/unit/test_supervise.py` 加測試：已合併的 spec 重新有未完成的任務並交付後，`merged` 是 `false`、總回報顯示目前的狀態、`report --final` 拒絕，完成第二個 PR 後才可以結案；維護者自行合併的 spec 仍算已合併；在 `tests/unit/test_supervise_git.py` 加兩種目標的 `merge` 不沿用先前結果的測試 per FR-002、FR-003、FR-015
- [X] T058 在 `supervise.py` 的 `dispatch` 事件加入 `started_at`（取自 `open_step`），`worker_state` 與 `command_dispatch` 的重複判斷以 `step` 與 `started_at` 識別步驟（缺口 11）；`check.py` 沿用 `worker_state`，不另寫規則。在 `tests/unit/test_supervise.py` 加測試：clone 刪除並重新交付後，編號相同的新步驟是 `worker-unknown`，登記新的執行者後是 `worker-running`；在 `tests/unit/test_orca_bot.py` 加測試：舊的派工不會使新步驟以 `worker-ended` 喚醒。`test_dispatch_and_status_of_an_open_step_leftovers_dirty_and_testing` 與 `test_orca_bot.py` 的 `dispatch` 事件只補欄位，`open_step` 的 `started_at` 要相同 per Edge Case「執行者消失而步驟未結束」、FR-001
- [X] T059 在 `supervise.py` 讓每個決定都指明 spec：`command_ask` 在 `kind` 是 `decision` 時要求交付範圍內的 `--spec`，否則以 `usage` 拒絕；`decisions_about` 只比對 `spec`，刪除 `last_spec_merge`；門檻、`describe_spec` 與回報共用它。`reported_events` 在 T064 之前只移除未指明 spec 的規則。在 `tests/unit/test_supervise.py` 加測試：沒有 `--spec` 或 spec 不在範圍時拒絕且不寫入；文件 PR 合併前為 001 採用的需求決定，在 001 的門檻、PR 說明與回報出現，不影響 002。行為改變（未指明 spec 的 `decision` 不再存在）：`test_a_decision_about_no_spec_counts_until_a_spec_is_merged`、`test_the_pull_request_lists_the_adoptions_about_no_spec`、`test_the_reports_include_a_decision_from_before_the_documents_were_merged_and_a_stop` 改為指明 001，保留「文件 PR 的合併不清除決定、決定不屬於另一份 spec」的斷言；`test_a_confirmation_of_the_decisions_covers_only_earlier_ones` 的 `adoption-without-spec`、`test_asking_again_while_pending_returns_the_same_question`、`test_the_reports_include_what_happened_before_a_stop` 與 `test_the_reports_leave_out_specs_that_were_settled_before_a_stop` 中沒有 spec 的提問改為拒絕的檢查，或改為指明 spec per FR-009、FR-012、SC-002
- [X] T060 在 `supervise.py` 的 `question` 加入 `stage`，`command_ask` 加入 `--stage`（值同 `STAGES`，只能用於 `usage-or-repeated-failure`），並要求該種類帶交付範圍內的 `--spec`；同一待回覆提問的比對包含 `stage`。`intervention_counts` 只在這種提問得到回覆時，重新計算 `spec` 與 `stage` 都相同的卡點（缺口 6）。在 `tests/unit/test_supervise.py` 加兩個方向的測試：回覆同一 spec 的一般提問、其他紅線、其他 `stage` 或沒有 `--stage` 的用量提問後，第三次介入仍是 `limit`；沒有 `--spec` 的這種提問在登記時就拒絕，帶正確 `--spec` 與 `--stage` 的提問得到回覆後可以再介入，其他卡點的次數不變。行為改變：`test_the_third_intervention_is_refused_until_the_maintainer_answers` 的 `about_nothing` 改為檢查拒絕，`about_it` 加上 `--stage test`；`question` 事件的其他測試只補欄位 per FR-011、US3/AC3
- [X] T061 在 `supervise.py` 讓確認只涵蓋維護者看過的內容（缺口 7）：`question` 加入 `covers`，`merge-confirmation` 帶 `spec` 時由 `command_ask` 填入 `{"decisions": [...]}`，`spec-change` 帶 `spec` 時先填入 `{"files": {}}`（T065 填入內容），其他為 `null`；`question_text` 在 `merge-confirmation` 附上這些決定的說明，供提問與回報使用。`confirmation` 加入 `question`，`command_confirm` 要求 `--question` 並依 contracts/cli.md 與 contracts/merge-gate.md 檢查 `spec`、種類與是否已回覆；`still_confirms` 改為目前的 `own_decisions` 都在該提問的 `covers.decisions` 內，不比較事件先後，`command_confirm` 為此重複寫入的特例刪除。`command_deliver` 的 `secrets` 確認沿用相同檢查。在 `tests/conftest.py` 加共用的確認輔助函式（登記提問、回覆、`confirm`），在 `tests/unit/test_supervise.py` 加測試：提問之後、回覆之前才採用或介入的需求決定使 `decisions` 仍不通過，重新提問後才通過；提問文字列出各項決定；提問不存在、未回覆、種類或 spec 不符時拒絕且不寫入。行為改變（確認必須有已回覆的提問）：兩個測試檔中所有使用 `confirm` 的測試改用輔助函式，原本對 commit、可確認條件與確認前後結果的斷言都保留；`test_a_confirmation_of_the_decisions_covers_only_earlier_ones` 改為以新的提問產生新的確認 per FR-009、FR-010、SC-002
- [X] T062 在 `supervise.py` 的門檻與回覆加入兩項檢查。缺口 12：`evaluate_gate` 對 spec 與文件的 PR 都加入不可確認的 `questions`，有任何待回覆的提問時是 `pending` 並列出編號，`merge` 因此以 `gate` 拒絕；PR 已在 GitHub 合併時仍可完成清理。缺口 8：`latest_decision` 依目前的 `action` 只取相同種類的提問，`checklists` 與 `plan-input` 以外是 `null`。在 `tests/unit/test_supervise.py` 加測試：門檻其餘條件都通過時，每一種紅線與一般提問待回覆都不能合併，回覆或採用後可以；已合併的 PR 有待回覆的提問時 `merge` 仍完成清理；對 `plan-input` 的回覆不出現在 `checklists`，反向也相同。比對條件名稱集合的測試（例如 `test_docs_pull_request_brings_the_documents_to_main`）只加入新條件 per FR-013、SC-002、SC-003
- [X] T063 在 `supervise.py` 抽出更新 PR 標題與說明的函式，`command_deliver` 與 `command_merge` 共用，完成 T053：`command_merge` 對 spec 的 PR 在門檻通過後、合併之前以 `describe_spec` 重新產生說明，不同就更新，更新失敗時以 `command-failed` 結束且不合併；PR 已在 GitHub 合併時也先更新再清理。`describe_spec` 從指定的 commit 讀取 `spec.md` 的標題，不讀取工作目錄，所以分支已刪除的中斷重跑也相同；說明仍經過 `work.check`。在 `tests/unit/test_supervise_git.py` 加測試：交付後登記的介入與採用、交付後的確認都在合併時的說明中；說明相同時不呼叫更新；更新失敗時沒有合併，重跑後完成；維護者手動合併與清理中斷後重跑的說明也正確 per US1/AC3、FR-016、contracts/cli.md「PR」
- [X] T064 在 `supervise.py` 改寫 `reported_events` 與 `deadlines`（缺口 9、10）：回報取最近一次 `kind: final` 的 `report` 之後的所有事件，刪除 `stop` 前後的拼接；總回報從這次監督最近一次 `report` 起算，沒有時從這次監督的第一個 `handover` 起算，`this_period` 只供此處使用。在 `tests/unit/test_supervise.py` 加測試：001 合併後停止再交付，結案回報含 001 的 PR、介入與採用；結案回報送出後的下一次監督不含先前的事件；停止前未完成而不再交付的 spec 的介入也列出。在 `tests/unit/test_orca_bot.py` 加測試：50 分鐘時重新交付，滿 60 分鐘仍喚醒一次；停止後再交付時從新的 `handover` 起算。行為改變：`test_the_reports_leave_out_specs_that_were_settled_before_a_stop` 改為停止前已合併但沒有結案回報過的 spec 也列出，並另外檢查已結案的才不列出 per FR-015、FR-016、SC-006
- [X] T065 在 `supervise.py` 新增 `changed_documents` 函式，依 research R15「實作中的 spec 被修改」比較進行中 spec 的文件，與 `documents` 共用三方比較（缺口 5）：`decide` 在 `waiting` 之後、`pr` 之前輸出 `spec-changed`，不中斷執行中的步驟；`command_status` 輸出 `changed_documents`，`latest_decision` 依 contracts/cli.md 支援 `spec-changed`；`command_ask` 在 `spec-change` 把最新版本填入 `covers.files`，`question_text` 附上路徑；`evaluate_gate` 對 spec 的 PR 加入可確認的 `spec-version`，由 `spec-change` 的提問確認，`covers.files` 與目前被修改的文件完全相同才有效，不比對 `head`，有效時列入 PR 說明。在 `tests/unit/test_supervise_git.py` 加測試：PR 開啟前後、步驟之間，維護者修改或刪除進行中 spec 的 `spec.md`、`checklists/` 或 `plan-input.md` 並重新交付，以及只在 `main` 修改而沒有重新交付，都不合併；改動其他 spec 或 constitution 時不是 `spec-changed`；執行中的步驟仍是 `worker-*`；超過 3 分鐘仍等待且 `adopt` 拒絕；確認以舊版合併後繼續並可合併，再次修改就重新詢問。在 `tests/unit/test_supervise.py` 比對條件名稱集合的測試加入新條件 per FR-013、FR-010、SC-003
- [X] T066 在 `supervise.py` 新增 `redo` 指令（contracts/cli.md），處理維護者選擇重做（缺口 5）：以暫存的 index 建立一個 commit，逐位元組帶入最新版本的文件、套用刪除，並移除該 spec 的 `plan.md` 與 `tasks.md`，再以 fast-forward 更新分支；與 `commit_documents` 共用建立 commit 的程式，提交者沿用 clone 的設定。門檻的 `protected` 不計入該 spec 中與最新版本相同的文件。在 `tests/unit/test_supervise_git.py` 加測試：重做後 `status` 是 `start`、`sdd-drive` 的下一步是 plan，PR 沒有關閉也沒有第二個，完成後 `deliver` 更新同一個 PR，`protected` 與 `spec-version` 通過並可合併；檔案內容與維護者的 commit 相同；提問未回覆、`covers.files` 已過時、不在該分支、最新版本刪除了 `spec.md`、有未提交的變更或未結束的步驟時拒絕且沒有變化；中斷後重跑只有一個 commit；執行者自行修改 `spec.md` 時 `protected` 仍是 `fail` per FR-013、FR-009、US2/AC1
- [X] T067 在 `supervise.py` 的 `merge` 事件加入 `unapplied`：`command_merge` 在清理之前，以合併的 `head` 比較最新版本，記下維護者修改過而沒有實作的文件；文件 PR 與沒有這種文件時是空清單。`report_text` 列出這些文件與所屬的 spec，說明新版沒有實作也沒有由 bot 併入；`documents` 不因此把已完成 spec 的新版併入 `main`。在 `tests/unit/test_supervise_git.py` 加測試：選擇以舊版合併、以及維護者在 `spec-changed` 時手動合併 PR，合併後 `docs` 不需要這些文件、總回報與結案回報列出它們；重做後合併時是空清單；中斷後重跑的結果相同 per FR-013、FR-016、US4/AC2
- [X] T068 更新 `SKILL.md`、`SOUL.md` 與 `orca/project-supervisor/skills/sdd-watch/README.md`（contracts/bot-content.md）：`SKILL.md` 加入 `spec-changed` 一列與處理方式（以 `spec-change` 提問，只在維護者明確選擇後執行 `redo` 或 `confirm --condition spec-version`，先看 `answer`）；「Asking」加入 `--spec` 與 `--stage` 的規則；「Repairing」與「Gaps」的 `limit` 提問帶 `--spec` 與 `--stage`，並改寫「Only the maintainer's answer about this spec allows more」；「The gate」加入 `questions` 與 `spec-version`；「Confirming」加入 `--question`、只涵蓋提問時的決定，且不再要求為了更新說明而重新 `deliver`；`secrets` 的確認也帶 `--question`；「Starting a step」之前「What they commit」的說明配合 `redo` 調整。`SOUL.md` 的紅線加入實作中的 spec 被管理者修改。在 `tests/unit/test_orca_bot.py` 加測試：`SKILL.md` 說明每個新的動作、條件、參數與指令，`redo` 與 `spec-version` 只在維護者選擇後使用；`SOUL.md` 的紅線含新的一項；原有的規則文字測試維持通過 per FR-011、FR-013、contracts/bot-content.md
- [X] T069 收尾檢查：以 `uv run --with pytest pytest` 執行全部測試；在 `tests/unit/test_supervise_git.py` 擴充 `test_the_actions_lead_from_the_handover_to_the_final_report` 或另加一項，只依 `status` 的 `action` 走完含重新交付、`spec-changed` 後重做與結案的流程；逐項確認 research R15 的缺口 1 到 12 各有測試，T052 與 T053 要求的測試都存在；確認 `supervise.py` 已沒有 `last_spec_merge`、`started` 與以 `stop` 拼接回報的程式；實作與 research.md、data-model.md、contracts/ 或 quickstart.md 不同時更新文件，repo 根目錄 `README.md` 的監督說明補上實作中修改 spec 的行為 per FR-018、quickstart.md「自動測試」

## Phase 13: 另一家審查後的修正（research R16）

**Purpose**: 修正另一家模型審查確認的 8 項問題（A1 到 A8）與同類的缺口（B1 到 B7）。編號、決定與沒有選擇的做法見 [research.md](./research.md) R16；欄位見 [data-model.md](./data-model.md) §3 到 §5；指令與門檻見 [contracts/](./contracts/)。不修改 `spec.md` 與 constitution。

**進行方式**: 依編號逐項進行，不平行。每項先寫測試並看到它失敗，再實作；完成時全部測試通過。新的事件欄位與寫入、使用它的程式在同一項加入，直接寫入事件的測試同時補上欄位。

**既有測試**: 只有任務中指明「行為改變」的測試可以改變預期，並改為檢查新的行為；其他測試只能補上新欄位或新參數，不得刪除斷言或放寬條件。沒有列出的測試失敗時，先查明原因。

- [X] T070 在 `supervise.py` 改寫 `content_condition`，以 `documents` 對目前的 `origin/main` 重新計算（A1）：PR 的每一項差異必須等於目前要併入的版本或 `main` 已有的內容；`docs-conflict` 時是 `fail` 並列出路徑，其他錯誤照常拋出。`is_settled` 的規則不變。在 `tests/unit/test_supervise_git.py` 加測試：文件 PR 開啟後 `main` 修改同一檔案不重疊的行、該 spec 在 `main` 完成、`main` 收到後又還原，三種情況 `content` 都不通過且 `merge --docs` 不合併；`main` 已有相同內容或只改其他檔案時仍可合併 per FR-003、FR-009、SC-002
- [X] T071 在 `supervise.py` 讓重新交付後的文件分支可以繼續（A2、B1）：新增共用函式判斷 clone 能否離開目前的分支，還沒有交付的 `docs/sdd-*` 分支可以離開且保留，`command_docs` 與 `command_sync` 共用；`commit_files` 接受多個上層，文件分支需要新的 commit 而不含 `origin/main` 時，以 `origin/main` 的內容加上文件、並以原分支與 `origin/main` 為上層，`command_redo` 的行為不變。在 `tests/unit/test_supervise_git.py` 加測試：文件分支因疑似機密不能交付，修正並重新交付後以新分支交付，push 的歷史不含該內容；未交付時撤回全部文件，`sync` 可以執行；文件 PR 與 `main` 衝突，維護者合併並重新交付後更新同一個 PR，與 `origin/main` 合併沒有衝突、沒有 force push，`secrets` 不把 `main` 的內容當成新增；離開有 commit 的 spec 分支仍是 `busy` per FR-003、SC-001
- [X] T072 在 `supervise.py` 加入 `closed` 事件，讓維護者關閉的文件 PR 不再擋住後續工作（B2）：`open_delivery` 也以 `closed` 結束；新增 `put_aside` 函式，依 contracts/cli.md 保留 commit 的 ref、刪除自己交付的遠端分支並回到 `main`，最後寫入事件，中斷後可接續；`decide` 與 `command_docs` 在 PR 是 `CLOSED` 且目前的文件與 `delivery.files` 不同時處理它，相同時維持 `pr-closed`；`find_pull` 忽略已記錄 `closed` 的 PR；`pull_line` 顯示「已關閉」而不是「已合併」。bot 不關閉 PR。在 `tests/unit/test_supervise_git.py` 加測試：撤回全部文件並關閉 PR 後可以繼續到結案；改交新的文件時開新的 PR；文件相同時仍拒絕；遠端分支有其他 commit 時保留並拒絕；每一步中斷後重跑只有一個 `closed`。在 `tests/unit/test_supervise.py` 加回報的測試 per FR-003、FR-010、FR-015
- [X] T073 在 `supervise.py` 讓不再需要的進行中 spec 觸發 `spec-changed`（A5、B3、B4）：`in_progress` 依 data-model.md §4 改以分支與 PR 判斷；新增 `is_wanted` 函式（在交付範圍內且未在 `origin/main` 完成）；`facts_of` 在 `spec-change` 加入 `wanted`，`question_text` 說明原因；`to_decide`、`confirmation_of`、`spec-version` 條件與 `command_status` 的 `unwanted` 共用它。維護者確認繼續的 spec 視同在範圍內，用於 `decide`、`command_deliver` 與 `command_ask`。`command_report --final` 在有進行中的 spec 時拒絕；已在 `origin/main` 完成的 spec 不輸出 `not-handed-over-spec`；範圍是空的且 `no-specs` 時是 `final-report`。在 `tests/unit/test_supervise_git.py` 加測試：剛開始、做到一半、已完成未交付、PR 開啟、修補中各狀態，撤回、改名、維護者在自己的分支完成或在 `main` 完成後重新交付，都是 `spec-changed`；確認繼續後可以交付，超過 3 分鐘仍等待；PR 已在 GitHub 合併時直接清理。在 `tests/unit/test_supervise.py` 加撤回唯一 spec 後可以結案的測試。行為改變：`covers.files` 的比對改為比對整個 `covers`，相關測試只補上 `wanted` per FR-013、FR-015、SC-003
- [X] T074 在 `supervise.py` 新增 `drop` 指令（contracts/cli.md），處理維護者選擇放下（A5、B3），沿用 T072 的 `put_aside`；`redo` 在 spec 不再需要時以 `not-ready` 拒絕。在 `tests/unit/test_supervise_git.py` 加測試：沒有 PR 與 PR 已關閉時放下，commit 仍可由保留的 ref 取得，遠端分支已刪除，下一份 spec 從最新的 `main` 開始；PR 開啟時以 `pr-open` 拒絕且沒有變化；提問未回覆、情況已改變、spec 仍需要、有未提交的變更或未結束的步驟時拒絕；每一步中斷後重跑的結果相同；放下後重新交付同一份 spec 可以再次開始並開新的 PR；維護者把自己完成的版本合併到 `main` 後可以走到結案 per FR-006、FR-010、FR-013
- [X] T075 在 `supervise.py` 讓提問與確認只對應當時的內容（A6、B6、B7）：`facts_of` 在 `merge-confirmation`（包括沒有 `spec` 的）與 `protected-or-diverged` 加入 `head`，在 `checklist` 與 `plan-input` 加入 `files`；`command_confirm` 要求提問的 `head` 等於目前的分支頂端。新增共用函式取得該 spec 最近一次 `merge` 或 `closed`，`confirmation_of`、`answered_question` 與 `latest_decision` 不使用之前的 `spec-change` 提問；`latest_decision` 要求 `covers` 等於目前的情況。在 `tests/unit/test_supervise.py` 加測試：對舊 commit 的同意不能確認新 commit，包括文件 PR；checklist 增加項目、`plan-input.md` 改變後 `answer` 是 `null`，內容不變時跨階段仍有效；在 `tests/unit/test_supervise_git.py` 加測試：以舊版合併後重新開啟 spec，再次改成相同版本仍要詢問，`redo` 與 `confirm` 都不接受前一次的提問。行為改變：`test_a_confirmation_covers_what_the_maintainer_was_told` 比對 `covers` 時補上 `head` per FR-009、FR-013、SC-002、SC-003
- [X] T076 在 `supervise.py` 的 `judgement` 加入 `checks`，讓 `platforms` 只在 CI 通過後判斷（A3、B5）：`evaluate_gate` 在 `ci` 不是 `pass`，或 PR 的 `headRefOid` 不是目前的 commit 時輸出 `pending`；`command_judge` 在相同情況以 `not-ready` 拒絕，否則記錄排序後的檢查與結果；目前的檢查不同時是 `needed`。其他項目的判斷時機不變。在 `tests/unit/test_supervise.py` 加測試：CI 沒有出現、執行中、失敗與 GitHub 仍顯示舊 commit 時不能判斷；判斷後新增略過的檢查就不能合併；以相同結果重跑 CI 不必重新判斷；文件 PR 也相同。行為改變：`test_judge_and_confirm_record_events_bound_to_the_commit` 與其他在 CI 之前判斷 `platforms` 的測試，先加上通過的檢查再判斷，並保留原有斷言 per FR-009、FR-018、SC-002
- [X] T077 在 `supervise.py` 加入 `push` 事件，讓 `deliver` 認出不是自己 push 的 commit（A4）：事件在 push 之前寫入；遠端分支只接受上次交付或上次記錄的 commit，第一次交付時也接受不存在；等於本地 commit 而沒有紀錄時以 `remote-changed` 拒絕，維護者以 `confirm --condition pushed` 確認後才繼續；`find_pull` 找到的 PR 不改變這項檢查。在 `tests/unit/test_supervise_git.py` 加測試：執行者以 URL push 同一個 commit，在第一次交付前與修補後都拒絕，沒有建立或更新 PR；確認後可以交付，確認後再有新 commit 就失效；push 之前、之後與建立 PR 時中斷，重跑仍可完成；push 後中斷又有新的 commit 時也可以交付 per FR-007、FR-013
- [X] T078 在 `check.py` 修正啟動方式、寫入與 CI 的比對（A7、A8）：`run` 改用 `supervise.run`，逾時 45 秒並以 UTF-8 解讀輸出；`main` 在讀取到寫入 `state.json` 的期間持有 `supervise.Lock`，執行 `observe` 時不持有，取得不到時輸出 `quiet` 並以 1 結束；`pull_requests` 對受監督的 PR 區分沒有檢查、全部略過與通過，沒有交付紀錄的專案不變。在 `tests/unit/test_orca_bot.py` 加測試：只有 `.cmd` 的指令（以 `shutil.which` 的替身模擬）以完整路徑啟動，且在 Windows 使用不顯示視窗的旗標；另一個程序在讀取與寫入之間更新其他專案時兩者都保留；鎖被占用時不寫入也不失敗；沒有檢查到通過、沒有檢查到全部略過都在第二次看到時喚醒。在 Windows 的 CI 以真正的 `.cmd` 執行一次。鎖檔放在 `records/` 內，該資料夾本來就不入庫也不部署 per FR-014、FR-018
- [X] T079 在 `tests/unit/test_supervise_git.py` 加一項依 `status` 走完的參數化測試，防止沒有出路的動作（A2、A5、B1 到 B4）。狀態：`main`、文件分支未交付、文件 PR 開啟、文件 PR 已在 GitHub 合併、spec 剛開始、做到一半、完成未交付、PR 開啟、PR 已在 GitHub 合併、修補中、全部完成。變更：沒有變化、只改程式、新 spec（編號較大與較小）、修改文件、修改該 spec、修改 constitution、只在自己的分支撤回、兩邊都撤回、改名、在自己的分支完成、在 `main` 完成、`main` 已有相同文件、與 `main` 衝突、停止再交付；不適用的組合略過。共用的走訪函式只執行 `status` 的動作，維護者的選擇由參數決定（繼續、放下、重做、關閉 PR）；必須走到 `final-report`，或停在測試明列的紅線，並再檢查維護者處理後可以走到結案。同一動作被拒絕而狀態不變、`docs` 不需要文件卻仍輸出 `docs`，或超過步數都算失敗，訊息列出走過的動作。另以 `contracts/cli.md` 的動作表核對每個動作都有測試走到。`tests/conftest.py` 的 `gh` 替身在合併有衝突時把 `mergeable` 設為 `CONFLICTING`，不拋出例外 per FR-002、FR-003、FR-013、SC-001
- [X] T080 更新 `SKILL.md`、`SOUL.md` 與 `orca/project-supervisor/skills/sdd-watch/README.md`（contracts/bot-content.md）：`SKILL.md` 的「A changed spec」依 `unwanted` 區分兩組選項，加入 `drop` 與先關閉 PR 的步驟；「The gate」的 `content` 說明重新交付或由維護者關閉 PR，`platforms` 只在 CI 通過後判斷，移除先做全部 `needed` 再等 `pending` 的矛盾；`CLOSED` 的處理區分文件與 spec；`not-handed-over-spec` 區分沒有交付與維護者已完成；`remote-changed` 說明 `confirm --condition pushed`；「Confirming」說明 commit 改變後要重新提問。`SOUL.md` 的紅線加入進行中的 spec 被撤回或已由管理者完成。在 `tests/unit/test_orca_bot.py` 加測試：新的指令、選項與條件都有說明，`drop` 與 `pushed` 只在維護者選擇後使用，`platforms` 的順序沒有矛盾；原有的規則文字測試維持通過 per FR-009、FR-013、contracts/bot-content.md
- [X] T081 收尾檢查：以 `uv run --with pytest pytest` 執行全部測試；逐項確認 research R16 的 A1 到 A8 與 B1 到 B7 各有測試；實作與 research.md、data-model.md、contracts/ 或 quickstart.md 不同時更新文件，repo 根目錄 `README.md` 的監督說明補上撤回進行中 spec 的行為 per FR-018、quickstart.md「自動測試」

## Phase 14: 另一家複審後的補做

**Purpose**: 另一家模型複審 T070 到 T081 後，確認先前的 8 項都已修正，另外找到 3 項。都是既有需求的漏做，不修改 `spec.md` 與 constitution。每項先寫測試並看到它失敗，再實作；既有測試不得刪除斷言或放寬條件。

- [X] T082 在 `supervise.py` 的 `latest_decision` 讓所有種類的提問都只取 `last_end` 之後的，不只 `spec-change`（research R16 的 B7）：目前 spec 合併或放下後重新開啟，而 checklist 或 `plan-input.md` 的內容沒有變時，`status.answer` 仍是前一次實作的回覆，bot 會不提問就略過未完成的 checklist。同一次實作中內容不變時，回覆跨階段仍有效。在 `tests/unit/test_supervise.py` 或 `tests/unit/test_supervise_git.py` 加測試：合併後重新開啟與 `drop` 後重新交付，`checklists` 與 `plan-input` 的 `answer` 都是 `null`，重新提問並得到回覆後才有值；T075 的既有測試維持通過 per FR-013、SC-003
- [X] T083 在 `supervise.py` 的 `content_condition` 也檢查合併後的結果：PR 改動的檔案在分岔點與目前的 `origin/main` 內容不同，且 `main` 還沒有 PR 的內容時是 `fail` 並列出路徑，與 `holds_documents` 使用相同的規則並共用程式。目前維護者在自己的分支併入 `main`、捨棄其中不重疊的改動並重新交付後，`status` 是 `docs`，但直接執行 `gate --docs` 會通過，`merge --docs` 會由 GitHub 三方合併而保留已捨棄的改動。在 `tests/unit/test_supervise_git.py` 加測試：這個情境的 `gate --docs` 不通過且 `merge --docs` 不合併；依 `status` 再執行 `docs` 與 `deliver --docs` 後可以合併，`main` 的內容與維護者的 commit 逐位元組相同；T070 中仍可合併的情況維持通過 per FR-003、FR-009、SC-002
- [X] T084 在 `check.py` 讓 `state.json` 的讀取與取代在 Windows 遇到短暫的 `PermissionError` 時重試：`observe` 讀取時沒有持有鎖，另一個專案的檢查可能同時執行 `os.replace`。重試有期限，其他系統的 `PermissionError` 照舊立即處理；讀取逾時不得當成沒有紀錄而覆寫其他專案的內容。在 `tests/unit/test_orca_bot.py` 以替身模擬讀取與取代各被拒絕兩次後成功，其他專案的紀錄都保留，且在非 Windows 不重試 per FR-018、constitution 原則 II
- [X] T085 收尾：實作與 research.md R16、data-model.md、contracts/cli.md 或 contracts/merge-gate.md 的說明不同時更新文件；以 `uv run --with pytest --with pytest-xdist pytest -n 4` 執行全部測試；確認 T082 到 T084 要求的測試都存在 per FR-018

## Phase 15: Convergence

- [ ] T086 確認並記錄 `.github/workflows/ci.yml` 的 `test` job 改以 `pytest-xdist` 平行執行（`--with pytest-xdist`、`-n auto`）：目前 `plan.md` 仍寫 CI 的 `test` job 執行 `uv run --with pytest pytest` 同一指令，且「CI 設定不需要修改」，只有 commit 45b3410 的訊息說明原因（Windows 逐項執行超過一小時）。保留時更新 `plan.md` 的 Testing、Project Structure 與 Structure Decision，並在 `research.md` R13 記下決定、理由與沒有選擇的做法；不保留時還原該行。測試內容與兩個平台的範圍不變 per plan: Testing 與 Structure Decision (unrequested)
