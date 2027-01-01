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

- [ ] T052 在 `supervise.py` 的 `documents` 讓文件 PR 的 `merge` 只涵蓋該 PR 實際帶入的文件：目前最近一次 `handover` 之後只要有 `spec` 為 `null` 的 `merge` 就輸出沒有文件。文件 PR 已在 GitHub 合併而 bot 還沒執行 `merge --docs` 時，維護者提交新的或修改過的 `spec.md` 並重新交付，之後登記的 `merge` 會讓這些文件不再併入，`docs` 輸出 `needed: false`，`status` 直接是 `start`，以舊的 `spec.md` 實作。已由該 PR 併入、之後在 `main` 又修改的文件維持不視為衝突；同步更新 research.md R14「重新交付後的文件」，並在 `tests/unit/test_supervise_git.py` 加新增與修改兩種情況的測試 per FR-003、US1/AC1 (partial)
- [ ] T053 讓合併前的 PR 說明包含交付之後才登記的介入與採用的推薦答案：目前只有 `deliver` 會更新說明，而 `SKILL.md` 只在維護者確認或 commit 不同時要求再次 `deliver`；CI 因專案以外的原因失敗，以不含 `--repair-task` 的 `intervene --stage ci` 登記並重跑後，門檻通過即合併，PR 說明沒有這次介入。由 `supervise.py` 的 `merge` 在合併前確認說明是最新的，不只依賴 `SKILL.md` 的步驟；在 `tests/unit/test_supervise_git.py` 加介入與採用的測試 per US1/AC3、contracts/cli.md「PR」 (partial)
