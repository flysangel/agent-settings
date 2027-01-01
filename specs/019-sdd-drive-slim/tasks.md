---

description: "sdd-drive 瘦身為判定與驗收的任務清單"
---

# Tasks: sdd-drive 瘦身為判定與驗收

**Input**: `specs/019-sdd-drive-slim/` 的 plan.md、spec.md、research.md、data-model.md、contracts/、quickstart.md

**Tests**: 包含。spec FR-021 要求兩個平台的 CI 上有通過的自動測試，quickstart.md 第 1 節列出涵蓋範圍。

**Organization**: 依 user story 分階段。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 改不同檔案、不依賴未完成的任務，可同時執行
- **[Story]**: 所屬的 user story

以下 `sdd_drive.py` 指 `claude/skills/sdd-drive/scripts/sdd_drive.py`。只用 Python 標準函式庫（constitution VII），測試不啟動任何模型。

---

## Phase 1: Setup（移除舊功能）

**Purpose**: 先移除 FR-020 的功能，之後的任務在較小的腳本上進行

- [ ] T001 [P] 刪除 `tests/unit/test_sdd_drive_batches.py`
- [ ] T002 [P] 刪除 `tests/unit/fixtures/sdd_drive/fake_claude.py`
- [X] T003 [P] 在 `claude/skills/sdd-drive/scripts/sdd_drive.py` 移除 driver、`run`、`watch`、`cancel`、`finalize`、`brief`、`batch-start`、`batch-end`、`_drive`、用量探測、自動接續、`batches.json` 與 `plan-handover.json` 的讀寫，以及環境變數 `SDD_DRIVE_CLAUDE`、`SDD_DRIVE_TEST_TIMING`、`SDD_DRIVE_SCRIPT`（contracts/cli.md 開頭）；保留之後沿用的驗收、判定與 plan-input 函式

---

## Phase 2: Foundational（紀錄格式與快照）

**Purpose**: 所有 user story 都依賴的資料格式與測試工具

**⚠️ CRITICAL**: 本階段完成前不開始任何 user story。在 Phase 3 完成前，整套測試不會全部通過。

- [ ] T004 在 `claude/skills/sdd-drive/scripts/sdd_drive.py` 把紀錄改為 `schema: 2` 並完整檢查：`data-model.md` 的 `State.baseline`、`State.baseline_reset`、`State.tests`、`Attempt.id`、`Attempt.spec`、`Attempt.phase`、`Attempt.agent`、`Attempt.model`、`Attempt.reason`、`Attempt.started_at`、`Attempt.ended_at`、`Attempt.outcome`、`Attempt.report`、`Attempt.problems`、`Attempt.worktree`、`Attempt.task_ids`、`Attempt.convergence`、`Attempt.tasks_hash`、`Attempt.appended`（`State` 與 `Attempt` 是第 1 節的 `state.json` 與 `attempts[]`），以及「最多一筆未結束且在最後」的規則與計為失敗的結果
- [ ] T005 在 `claude/skills/sdd-drive/scripts/sdd_drive.py` 加入 `schema: 1` 的記憶體轉換（data-model.md 第 1 節「由 `schema: 1` 轉換」、research R8），第一次寫入後刪除舊版的 `cancel`、`batches.json`、`plan-handover.json`；`open-step.json`、`brief.md` 與其暫存檔列為自己的檔案，其他檔案仍為 `conflict`
- [ ] T006 在 `claude/skills/sdd-drive/scripts/sdd_drive.py` 加入 `open-step.json` 的寫入、讀取與檢查：`data-model.md` 的 `OpenStep.tool`、`OpenStep.schema`、`OpenStep.attempt`、`OpenStep.branch`、`OpenStep.head`、`OpenStep.refs`、`OpenStep.protected`、`OpenStep.plan_items`、`OpenStep.tasks`、`OpenStep.tree`（`OpenStep` 是第 2 節），受保護檔案清單擴充為兩家且忽略 `__pycache__`，符合機密樣式的名稱以雜湊保存
- [ ] T007 改寫 `tests/unit/test_sdd_drive.py` 的共用部分：fixture 不再設定假的 claude；輔助函式改為 `schema: 2` 的紀錄、兩家 skill 的暫存專案、`start`、`finish`、直接改檔模擬執行者；保留並調整用法錯誤、輸出格式、依賴、自有資料夾與原子寫入的測試；移除 driver、等待、取消與用量上限的測試。保留其他測試檔匯入的名稱 `drive_env`、`drive_module`
- [ ] T008 新增 `tests/unit/test_sdd_drive_state.py`：`schema: 2` 的逐欄檢查、舊紀錄每種結果的轉換、本 repo 形式的基準、舊檔清理、`status` 不改寫舊紀錄、`open-step.json` 的檢查與雜湊名稱

**Checkpoint**: 紀錄與快照可讀寫，`tests/unit/test_sdd_drive_state.py` 通過

---

## Phase 3: User Story 1 - 同一套判定與驗收，換誰執行都一樣 (Priority: P1) 🎯 MVP

**Goal**: `status`、`start`、`finish`、`test` 讓任何執行者以同一套介面完成步驟

**Independent Test**: 以 `--agent claude` 與 `agy` 模擬同樣的執行結果（含謊報），得到相同的判定

- [ ] T009 [US1] 在 `claude/skills/sdd-drive/scripts/sdd_drive.py` 依 contracts/cli.md「status」、data-model.md 第 4 節、research R7 與 R10 改寫 `status` 與下一步判定：`agents`、`open_step`、`next.action`、`next.retry`、`last_attempt`、`speckit-incomplete`、舊版仍持有鎖時的 `locked`
- [ ] T010 [US1] 在 `claude/skills/sdd-drive/scripts/sdd_drive.py` 依 contracts/cli.md「工作說明」第 1–5、7、8 項與 research R3 改寫工作說明（英文）：依 `--agent` 的 skill 位置、受保護檔案、目前分支且優先於 `CLAUDE.md` 與 `AGENTS.md`、`continues`、`SDD-REPORT` 格式
- [ ] T011 [US1] 在 `claude/skills/sdd-drive/scripts/sdd_drive.py` 加入 `start`（contracts/cli.md「start」與「結束碼與 `reason`」）：檢查順序、`step-open`、`secret`、切換分支、改寫 `feature.json`、依序寫入 `brief.md`、`open-step.json`、`state.json`，輸出 `prompt`；`--agent`、`--model`、`--reason` 的限制依 `data-model.md` 的 `Attempt.agent`、`Attempt.model`、`Attempt.reason`
- [ ] T012 [US1] 在 `claude/skills/sdd-drive/scripts/sdd_drive.py` 加入 `finish`（contracts/cli.md「finish」、research R5）：參數組合、`no-open-step`、`snapshot-unreadable`、全部驗收代碼與一次列出的 `problems`（`data-model.md` 的 `Attempt.problems`）、結果判定、plan 成功時記錄已套用項目、刪除 `open-step.json` 與 `brief.md`；回報欄位依 `data-model.md` 第 3 節的 `Report.status`、`Report.convergence`、`Report.kind`、`Report.step`、`Report.reason`、`Report.tasks`、`Report.summary`
- [ ] T013 [US1] 在 `claude/skills/sdd-drive/scripts/sdd_drive.py` 調整 `test`、`keep-plan`、`clear`（contracts/cli.md「test、keep-plan、clear」）：執行期間持有鎖、`locked` 與 `step-open`、`clear` 另外刪除 `open-step.json`、`brief.md` 與舊版檔案；測試紀錄欄位依 `data-model.md` 的 `State.tests`
- [ ] T014 [US1] 在 `tests/unit/test_sdd_drive.py` 加入 `status` 與 `start` 的測試：各步驟的下一步、沒通過驗收時重做同一步驟與 R7 的例外、分支與紀錄、每一種拒絕且不寫入
- [ ] T015 [US1] 在 `tests/unit/test_sdd_drive.py` 加入 `finish` 與 `test` 的測試：每一種謊報與違規分別以 `claude` 與 `agy` 執行並得到相同結果、`--id` 錯誤、參數組合、快照遺失、plan 到 check 到完成的流程、原始碼沒有啟動 `claude` 或 `agy`、移除的指令為 `usage`
- [ ] T016 [P] [US1] 新增 `tests/unit/test_sdd_drive_brief.py`：contracts/cli.md「工作說明」第 1–5、7、8 項，以及兩家之間只有 skill 路徑等允許的差異
- [ ] T017 [P] [US1] 改寫 `tests/unit/test_sdd_drive_plan_input.py` 改用 `start`、`finish`，014 的規則不變；移除 `plan-handover.json` 與自動接續的情況
- [ ] T018 [P] [US1] 改寫 `tests/unit/test_sdd_drive_checklists.py` 改用 `start`、`finish`，移除自動接續的情況

**Checkpoint**: 以 CLI 可以完成任一步驟並得到一致的驗收

---

## Phase 4: User Story 2 - 不用 Orca 也能做完 (Priority: P1)

**Goal**: `/sdd-drive` 由主 session 依序派自己的 subagent 做完所有 spec

**Independent Test**: 依指令順序模擬兩份 spec 一次做完；中途重新開始不重做。實機驗收見 Notes

- [ ] T019 [P] [US2] 依 contracts/skill.md「SKILL.md」改寫 `claude/skills/sdd-drive/SKILL.md`（英文，含 12 條規則、流程、情況表與結案回報）
- [ ] T020 [P] [US2] 依 contracts/skill.md「README.md」改寫 `claude/skills/sdd-drive/README.md`（繁體中文），保留 014、015 的章節
- [ ] T021 [P] [US2] 更新 repo 根目錄的 `README.md` 中 sdd-drive 一節與比較表：不再提到子 session、`claude -p`、自動接續與依用量調整
- [ ] T022 [US2] 改寫 `tests/unit/test_sdd_drive_skill.py`，依 contracts/skill.md 檢查 `claude/skills/sdd-drive/SKILL.md` 與 `claude/skills/sdd-drive/README.md` 的內容（依賴 T019、T020）
- [ ] T023 [US2] 在 `tests/unit/test_sdd_drive.py` 加入兩份 spec 依編號做完的指令順序、中途重新開始不重做已完成步驟、失敗後下一步停在同一步驟的測試

**Checkpoint**: 沒有 Orca 也能依 SKILL.md 做完全部 spec

---

## Phase 5: User Story 3 - 未結束的步驟不會被重複執行 (Priority: P2)

**Goal**: 未結束的步驟佔用專案，直到 `finish` 或 `abandon`

**Independent Test**: 登記後不回報，無法開始新步驟；放棄後可重新開始，失敗次數不變、變更仍在

- [ ] T024 [US3] 在 `claude/skills/sdd-drive/scripts/sdd_drive.py` 加入 `abandon`（contracts/cli.md「abandon」）：記為 `abandoned`、存 `data-model.md` 的 `Attempt.worktree`、刪除 `open-step.json` 與 `brief.md`、不動其他檔案、快照可讀時列出 `problems`
- [ ] T025 [US3] 在 `claude/skills/sdd-drive/scripts/sdd_drive.py` 完成放棄後接續（research R6、R7）：`leftovers` 的判定、`start` 只在此時接受未提交的變更、`step-open` 附上 `open_step`
- [ ] T026 [US3] 在 `tests/unit/test_sdd_drive.py` 加入未結束時的各指令拒絕、錯誤的 `--id`、放棄、留下的變更與之後又改動、兩個 `start` 同時執行只有一個成功的測試

**Checkpoint**: 任何時候最多一個未結束的步驟

---

## Phase 6: User Story 4 - 平行執行任務 (Priority: P3)

**Goal**: implement 的工作說明讓執行者自行分派，最多 5 個

**Independent Test**: 工作說明包含平行規則；實際同時執行的數量見 Notes

- [ ] T027 [US4] 在 `claude/skills/sdd-drive/scripts/sdd_drive.py` 的 implement 工作說明加入 research R9 的平行規則與指派給 subagent 的文字（最多 5 個、不改同一檔案、不能分派時依序、subagent 模型不得比執行者強）
- [ ] T028 [US4] 在 `tests/unit/test_sdd_drive_brief.py` 加入平行規則的測試：只出現在 implement、兩家相同、非 git 專案不要求 commit

---

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T029 清理 `claude/skills/sdd-drive/scripts/sdd_drive.py` 中不再使用的常數、函式、訊息與匯入，更新用法文字與開頭說明
- [ ] T030 執行 `uv run --with pytest pytest`，修正 `claude/skills/sdd-drive/scripts/sdd_drive.py` 與 `tests/unit/` 中的失敗直到全部通過，並確認路徑、換行與鎖的寫法在 Windows 與 Linux 一致（FR-021）
- [ ] T031 依 `specs/019-sdd-drive-slim/quickstart.md` 第 2 節在暫存的 git 專案走過 CLI，不符合預期時修正 `claude/skills/sdd-drive/scripts/sdd_drive.py`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup（T001–T003）**: 無相依。
- **Foundational（T004–T008）**: 在 Setup 之後，依序執行；阻擋所有 user story。
- **US1（T009–T018）**: 在 Foundational 之後。T009–T013 依序（同一檔案）；T014 → T015；T016–T018 在 T013 之後可同時執行。
- **US2（T019–T023）**: T019–T021 只依 contracts；T022 依賴 T019、T020；T023 依賴 US1。
- **US3（T024–T026）**: 在 US1 之後，依序。
- **US4（T027–T028）**: 在 US1 之後；T027 改 `sdd_drive.py`，排在 US3 之後避免衝突。
- **Polish（T029–T031）**: 在全部 story 之後，依序。

## Parallel Example: User Story 1

```text
T016  tests/unit/test_sdd_drive_brief.py
T017  tests/unit/test_sdd_drive_plan_input.py
T018  tests/unit/test_sdd_drive_checklists.py
```

## Parallel Example: User Story 2

```text
T019  claude/skills/sdd-drive/SKILL.md
T020  claude/skills/sdd-drive/README.md
T021  README.md
```

US3 與 US4 的任務改 `sdd_drive.py` 或同一測試檔且前後相依，沒有可同時執行的任務。

## Implementation Strategy

- **MVP**: Setup、Foundational、US1：以 CLI 就能判定與驗收（bot 的 worker 可用）。
- **之後**: US2 讓 `/sdd-drive` 可用，US3 補上放棄與接續，US4 加入平行執行，最後整套測試。
- MVP 不能單獨部署：舊的 `SKILL.md` 呼叫已移除的指令，US2 完成後才能合併。

---

## Notes

### 任務切分的理由

- `sdd_drive.py` 是多數任務共同修改的檔案（plan.md「Structure Decision」），所以這些任務依序執行，只有測試與文件能平行。
- `tests/unit/test_sdd_drive.py` 的共用輔助函式被其他測試檔匯入，所以 T007 排在各測試任務之前，不另外新增 plan.md 沒有列出的模組。
- 移除舊功能排在最前面：避免新舊介面並存，也讓後面的任務讀較少的程式。

### 實作期間

- MUST NOT 重新部署（research R12）：本 repo 正由已部署的舊版 sdd-drive 執行。

### 需要維護者或 push 的事項（不是任務）

- quickstart.md 第 3 節：在沒有 Orca 的環境以 `/sdd-drive` 做完兩份小型 spec（US2、SC-006）；implement 中關閉終端機後接續（US3、SC-004、SC-005）；6 個 `[P]` 任務的平行上限（US4、FR-018）。
- quickstart.md 第 4 節：agy 的 subagent 作為執行者（FR-003）。
- research R1 未測的情況：5 個同時、互動模式的權限確認、Windows 上的巢狀 subagent。
- push 後確認 `ubuntu-latest` 與 `windows-latest` 的 CI 通過（constitution II）。
- 合併後部署新版，第一次寫入會轉換本 repo 的舊紀錄（research R8）。
